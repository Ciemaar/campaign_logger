"""MCP server integration for Campaign Logger."""

import datetime
import functools
import json
import logging
import logging.handlers
import os
import re
import sys
import typing
from collections.abc import Mapping
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from .api import GeneratorClient
from .api import LoggerClient
from .cli import load_config
from .tags import NOTE_TAG_SYMBOL
from .tags import TAG_NAMES
from .tags import TAG_TYPES
from .tags import render_legend

#: The audit logger for MCP edit tools. Each record is logged with one dict argument, which
#: :class:`JsonEditFormatter` writes out as a JSON line.
EDIT_LOG = logging.getLogger("campaign_logger.mcp.edits")
#: The human-readable message for an edit record. ``logging`` fills it from the record's dict.
EDIT_MESSAGE = "%(action)s %(resource_type)s %(resource_id)s"
#: What every email address in an edit record is replaced with before it reaches the file.
EMAIL_MASK = "***@***.***"
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def mask_emails(value: typing.Any) -> typing.Any:
    """Return JSON data with every email address in its strings, keys included, replaced by :data:`EMAIL_MASK`."""
    if isinstance(value, str):
        return _EMAIL.sub(EMAIL_MASK, value)
    if isinstance(value, list):
        return [mask_emails(item) for item in value]
    if isinstance(value, dict):
        return {mask_emails(key): mask_emails(item) for key, item in value.items()}
    return value


class JsonEditFormatter(logging.Formatter):
    """Write an edit record as one JSON line, with email addresses masked.

    The record's dict argument becomes the JSON object, and the timestamp is the
    record's own creation time, in UTC. A record logged without a dict is
    written with its formatted message under ``message``.
    """

    def format(self, record: logging.LogRecord) -> str:
        """Serialise ``record`` as JSON and mask every email address in it."""
        fields = record.args if isinstance(record.args, Mapping) else {"message": record.getMessage()}
        payload = {"timestamp": datetime.datetime.fromtimestamp(record.created, datetime.UTC).isoformat(), **fields}
        # Mask the values, never the serialised text: there a match can start inside an escape such as ``\\n``
        # and leave a line that is not JSON. The round trip first turns every other type into JSON's own.
        data = json.loads(json.dumps(payload, default=str))
        return json.dumps(mask_emails(data), sort_keys=True)


class EditLogHandler(logging.handlers.TimedRotatingFileHandler):
    """A rotating file handler for campaign content: owner-only files, and failures reported without the record."""

    def _open(self):
        """Open the log file, creating it with mode ``0600``."""
        return open(
            self.baseFilename,
            self.mode,
            encoding=self.encoding,
            errors=self.errors,
            opener=lambda path, flags: os.open(path, flags, 0o600),
        )

    def handleError(self, record: logging.LogRecord) -> None:
        """Report a failed write on stderr without the record's content.

        ``logging``'s own report prints the record's arguments, which here are
        the unmasked page text before and after the edit.
        """
        error = sys.exc_info()[1]
        reason = (error.strerror if isinstance(error, OSError) else None) or type(error).__name__
        edit = EDIT_MESSAGE % record.args if isinstance(record.args, Mapping) else "a record"
        print(f"campaign-logger: could not write the edit log ({reason}); not recorded: {edit}", file=sys.stderr)


def edit_log_dir() -> Path:
    """Return the directory that holds ``mcp_edits.log``."""
    return Path.home() / ".campaign_logger"


def setup_edit_logger() -> logging.Logger:
    """Point :data:`EDIT_LOG` at a fresh daily-rotating file that keeps 30 days.

    Any handler from an earlier call is closed first, so calling this twice does
    not write each record twice. Records do not propagate to the root logger,
    so campaign content never reaches the console or another handler.
    """
    log_dir = edit_log_dir()
    log_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    for old in list(EDIT_LOG.handlers):
        EDIT_LOG.removeHandler(old)
        old.close()
    handler = EditLogHandler(
        log_dir / "mcp_edits.log", when="D", interval=1, backupCount=30, encoding="utf-8", utc=True
    )
    handler.setFormatter(JsonEditFormatter())
    EDIT_LOG.addHandler(handler)
    EDIT_LOG.setLevel(logging.INFO)
    EDIT_LOG.propagate = False
    return EDIT_LOG


def create_mcp_server(read_only: bool = True) -> MCPServer:
    """Create and configure the Campaign Logger MCP server."""
    if not read_only:
        setup_edit_logger()
    server = MCPServer("campaign-logger")

    load_config()

    generator_token = os.environ.get("CL_GENERATOR_TOKEN")
    logger_client_id = os.environ.get("CL_LOGGER_CLIENT_ID")
    logger_client_secret = os.environ.get("CL_LOGGER_CLIENT_SECRET")

    generator_client = None
    if generator_token:
        generator_client = GeneratorClient(token=generator_token)

    logger_client = None
    if logger_client_id and logger_client_secret:
        logger_client = LoggerClient(client_id=logger_client_id, client_secret=logger_client_secret)

    def require_logger(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            if not logger_client:
                raise ToolError("Logger client not authenticated. Set CL_LOGGER_CLIENT_ID and CL_LOGGER_CLIENT_SECRET.")
            kwargs["client"] = logger_client
            return func(*args, **kwargs)

        return wrapper

    def require_generator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            if not generator_client:
                raise ToolError("Generator client not authenticated. Set CL_GENERATOR_TOKEN.")
            kwargs["client"] = generator_client
            return func(*args, **kwargs)

        return wrapper

    # --- Read Tools ---

    @server.tool()
    def get_tag_types(
        campaign: str | None = Field(
            None,
            description=(
                "Campaign id or title to scope the tag types to. Accepted but NOT yet honoured: "
                "the table returned is the same for every campaign. See issue #97."
            ),
        ),
    ) -> str:
        """List the tag symbols Campaign Logger uses to type campaign entries.

        A campaign entry (a "page") carries a ``tag-symbol`` and a ``tag-value``,
        and the symbol is what says which kind of thing the page describes -- ``@``
        for a person, ``#`` for a place. There is no NPC or location model in the
        API, so this table is effectively the type system for campaign content:
        "all the NPCs" means the campaign entries whose ``tag-symbol`` is ``@``.

        Needs no credentials, unlike every other tool here, because the table is
        static. It is therefore the one tool that answers on a fresh install.

        ``campaign`` is accepted and echoed back but does not change the answer.
        Tag meanings may in fact vary per campaign (#97); until that is settled the
        response says so in ``campaign-applied`` and ``scope`` rather than leaving a
        caller to assume the table was scoped to what they asked for.

        Args:
            campaign: A campaign id or title. Recorded, not applied.

        Returns:
            str: A JSON object with the symbol table, the note symbol, the rendered
            legend, and the scope the answer actually has.
        """
        return json.dumps(
            {
                "scope": "campaign-logger-defaults",
                "campaign-requested": campaign,
                "campaign-applied": None,
                "campaign-scoping": "not implemented -- see issue #97; this table is identical for every campaign",
                "note-symbol": NOTE_TAG_SYMBOL,
                "tag-types": [{"symbol": symbol, "label": label, "name": TAG_NAMES.get(symbol)} for symbol, label in TAG_TYPES.items()],
                "legend": render_legend(),
            },
            indent=2,
        )

    @server.tool()
    @require_logger
    def list_campaigns(client: typing.Any = Field(default=None, exclude=True)) -> str:
        """Retrieve a list of all campaigns available to the user."""
        campaigns = client.get_campaigns()
        return "\n".join(f"{c.id}: {c.title}" for c in campaigns) if campaigns else "No campaigns found."

    @server.tool()
    @require_logger
    def get_campaign(
        campaign_id: str = Field(..., description="The ID of the campaign to retrieve"),
        client: typing.Any = Field(default=None, exclude=True),
    ) -> str:
        """Fetch the full details of a specific campaign by its ID."""
        campaign = client.get_campaign(campaign_id)
        return campaign.model_dump_json(indent=2)

    @server.tool()
    @require_logger
    def list_logs(client: typing.Any = Field(default=None, exclude=True)) -> str:
        """Retrieve a list of all logs available across the user's campaigns."""
        logs = client.get_logs()
        return "\n".join(f"{log.id}: {log.title}" for log in logs) if logs else "No logs found."

    @server.tool()
    @require_logger
    def get_log(
        log_id: str = Field(..., description="The ID of the log to retrieve"),
        client: typing.Any = Field(default=None, exclude=True),
    ) -> str:
        """Fetch the full details of a specific log by its ID."""
        log = client.get_log(log_id)
        return log.model_dump_json(indent=2)

    @server.tool()
    @require_logger
    def list_log_entries(
        log_id: str | None = Field(None, description="Optional log ID to filter the entries"),
        client: typing.Any = Field(default=None, exclude=True),
    ) -> str:
        """Retrieve all individual log entries, optionally filtering by a specific log ID."""
        entries = client.get_log_entries(log_id=log_id)
        result = [f"{e.id}: {e.listing_label}" for e in entries]
        return "\n".join(result) if result else "No log entries found."

    @server.tool()
    @require_logger
    def get_log_entry(
        entry_id: str = Field(..., description="The ID of the log entry to retrieve"),
        client: typing.Any = Field(default=None, exclude=True),
    ) -> str:
        """Fetch the full details of a specific log entry by its ID."""
        entry = client.get_log_entry(entry_id)
        return entry.model_dump_json(indent=2)

    @server.tool()
    @require_logger
    def list_campaign_entries(
        campaign_id: str | None = Field(None, description="Optional campaign ID to filter the pages"),
        client: typing.Any = Field(default=None, exclude=True),
    ) -> str:
        """Retrieve all top-level campaign pages, optionally filtering by campaign ID."""
        entries = client.get_campaign_entries(campaign_id=campaign_id)
        result = [f"{p.id}: {p.listing_label}" for p in entries]
        return "\n".join(result) if result else "No campaign entries (pages) found."

    @server.tool()
    @require_logger
    def get_campaign_entry(
        entry_id: str = Field(..., description="The ID of the campaign entry (page) to retrieve"),
        client: typing.Any = Field(default=None, exclude=True),
    ) -> str:
        """Fetch the full details of a specific campaign entry (page) by its ID."""
        entry = client.get_campaign_entry(entry_id)
        return entry.model_dump_json(indent=2)

    @server.tool()
    @require_generator
    def list_generators(client: typing.Any = Field(default=None, exclude=True)) -> str:
        """Retrieve a list of all generators available to the user."""
        generators = client.list_generators()
        return "\n".join(f"{g.id}: {g.name}" for g in generators) if generators else "No generators found."

    @server.tool()
    @require_generator
    def get_generator(
        generator_id: str = Field(..., description="The ID or Name of the generator to retrieve"),
        client: typing.Any = Field(default=None, exclude=True),
    ) -> str:
        """Fetch the configuration of a specific generator by its ID or Name."""
        try:
            generator = client.get_generator(generator_id)
        except Exception as exc:
            generator = client.get_generator_by_name(generator_id)
            if not generator:
                raise ToolError("Generator not found by ID or Name") from exc
        return generator.model_dump_json(indent=2)

    @server.tool()
    @require_generator
    def generate_result(
        target: str = Field(..., description="The generator ID or Name to generate a result from"),
        client: typing.Any = Field(default=None, exclude=True),
    ) -> str:
        """Generate a random outcome from a generator."""
        try:
            result = client.execute_operation(target, "generate")
        except Exception as exc:
            gen = client.get_generator_by_name(target)
            if gen and gen.id:
                result = client.execute_operation(gen.id, "generate")
            else:
                raise ToolError("Generator not found by ID or Name") from exc

        return json.dumps(result, indent=2, sort_keys=True)

    # --- Write Tools (Conditional) ---
    if not read_only:

        @server.tool()
        @require_logger
        def create_campaign(
            title: str = Field(..., description="The title of the new campaign"),
            description: str = Field("", description="The description of the new campaign"),
            client: typing.Any = Field(default=None, exclude=True),
        ) -> str:
            """Create a new top-level campaign."""
            campaign = client.create_campaign(title, description)
            EDIT_LOG.info(
                EDIT_MESSAGE,
                {
                    "action": "create",
                    "resource_type": "campaign",
                    "resource_id": campaign.id,
                    "before": None,
                    "after": campaign.model_dump(),
                },
            )
            return f"Campaign created successfully:\n{campaign.model_dump_json(indent=2)}"

        @server.tool()
        @require_logger
        def update_campaign(
            campaign_id: str = Field(..., description="The ID of the campaign to update"),
            title: str | None = Field(None, description="New title for the campaign"),
            description: str | None = Field(None, description="New description for the campaign"),
            client: typing.Any = Field(default=None, exclude=True),
        ) -> str:
            """Modify the metadata attributes (title/description) of a campaign."""
            before = client.get_campaign(campaign_id)
            campaign = client.update_campaign(campaign_id, title=title, description=description)
            EDIT_LOG.info(
                EDIT_MESSAGE,
                {
                    "action": "update",
                    "resource_type": "campaign",
                    "resource_id": campaign.id,
                    "before": before.model_dump(),
                    "after": campaign.model_dump(),
                },
            )
            return f"Campaign updated successfully:\n{campaign.model_dump_json(indent=2)}"

        @server.tool()
        @require_logger
        def delete_campaign(
            campaign_id: str = Field(..., description="The ID of the campaign to delete"),
            client: typing.Any = Field(default=None, exclude=True),
        ) -> str:
            """Permanently delete a campaign and its associated contents."""
            before = client.get_campaign(campaign_id)
            client.delete_campaign(campaign_id)
            EDIT_LOG.info(
                EDIT_MESSAGE,
                {"action": "delete", "resource_type": "campaign", "resource_id": campaign_id, "before": before.model_dump(), "after": None},
            )
            return f"Campaign {campaign_id} deleted successfully."

        @server.tool()
        @require_logger
        def create_log(
            campaign_id: str = Field(..., description="The ID of the campaign to attach the log to"),
            title: str = Field(..., description="The title of the new log"),
            description: str = Field("", description="The description of the new log"),
            client: typing.Any = Field(default=None, exclude=True),
        ) -> str:
            """Create a new child log attached to a specific campaign."""
            log = client.create_log(campaign_id, title, description)
            EDIT_LOG.info(
                EDIT_MESSAGE, {"action": "create", "resource_type": "log", "resource_id": log.id, "before": None, "after": log.model_dump()}
            )
            return f"Log created successfully:\n{log.model_dump_json(indent=2)}"

        @server.tool()
        @require_logger
        def update_log(
            log_id: str = Field(..., description="The ID of the log to update"),
            title: str | None = Field(None, description="New title for the log"),
            description: str | None = Field(None, description="New description for the log"),
            client: typing.Any = Field(default=None, exclude=True),
        ) -> str:
            """Modify the metadata attributes (title/description) of a log."""
            before = client.get_log(log_id)
            log = client.update_log(log_id, title=title, description=description)
            EDIT_LOG.info(
                EDIT_MESSAGE,
                {
                    "action": "update",
                    "resource_type": "log",
                    "resource_id": log.id,
                    "before": before.model_dump(),
                    "after": log.model_dump(),
                },
            )
            return f"Log updated successfully:\n{log.model_dump_json(indent=2)}"

        @server.tool()
        @require_logger
        def delete_log(
            log_id: str = Field(..., description="The ID of the log to delete"),
            client: typing.Any = Field(default=None, exclude=True),
        ) -> str:
            """Permanently delete a log and its associated entries."""
            before = client.get_log(log_id)
            client.delete_log(log_id)
            EDIT_LOG.info(
                EDIT_MESSAGE,
                {"action": "delete", "resource_type": "log", "resource_id": log_id, "before": before.model_dump(), "after": None},
            )
            return f"Log {log_id} deleted successfully."

        @server.tool()
        @require_logger
        def create_log_entry(
            log_id: str = Field(..., description="The ID of the log to attach the entry to"),
            text: str = Field(..., description="The text content of the new log entry"),
            client: typing.Any = Field(default=None, exclude=True),
        ) -> str:
            """Append a new text entry to a specific log."""
            entry = client.create_log_entry(log_id, text)
            EDIT_LOG.info(
                EDIT_MESSAGE,
                {"action": "create", "resource_type": "log_entry", "resource_id": entry.id, "before": None, "after": entry.model_dump()},
            )
            return f"Log entry created successfully:\n{entry.model_dump_json(indent=2)}"

        @server.tool()
        @require_logger
        def update_log_entry(
            entry_id: str = Field(..., description="The ID of the log entry to update"),
            text: str = Field(..., description="The new text content of the log entry"),
            client: typing.Any = Field(default=None, exclude=True),
        ) -> str:
            """Modify the text content of a specific log entry."""
            before = client.get_log_entry(entry_id)
            entry = client.update_log_entry(entry_id, text)
            EDIT_LOG.info(
                EDIT_MESSAGE,
                {
                    "action": "update",
                    "resource_type": "log_entry",
                    "resource_id": entry.id,
                    "before": before.model_dump(),
                    "after": entry.model_dump(),
                },
            )
            return f"Log entry updated successfully:\n{entry.model_dump_json(indent=2)}"

        @server.tool()
        @require_logger
        def delete_log_entry(
            entry_id: str = Field(..., description="The ID of the log entry to delete"),
            client: typing.Any = Field(default=None, exclude=True),
        ) -> str:
            """Permanently delete a log entry."""
            before = client.get_log_entry(entry_id)
            client.delete_log_entry(entry_id)
            EDIT_LOG.info(
                EDIT_MESSAGE,
                {"action": "delete", "resource_type": "log_entry", "resource_id": entry_id, "before": before.model_dump(), "after": None},
            )
            return f"Log entry {entry_id} deleted successfully."

        @server.tool()
        @require_logger
        def create_campaign_entry(
            campaign_id: str = Field(..., description="The ID of the campaign to attach the page to"),
            text: str = Field(..., description="The text content of the new campaign page"),
            client: typing.Any = Field(default=None, exclude=True),
        ) -> str:
            """Create a new top-level page (Campaign Entry) attached to a specific campaign."""
            entry = client.create_campaign_entry(campaign_id, text)
            EDIT_LOG.info(
                EDIT_MESSAGE,
                {
                    "action": "create",
                    "resource_type": "campaign_entry",
                    "resource_id": entry.id,
                    "before": None,
                    "after": entry.model_dump(),
                },
            )
            return f"Campaign entry (page) created successfully:\n{entry.model_dump_json(indent=2)}"

        @server.tool()
        @require_logger
        def update_campaign_entry(
            entry_id: str = Field(..., description="The ID of the campaign entry (page) to update"),
            text: str = Field(..., description="The new text content of the campaign page"),
            client: typing.Any = Field(default=None, exclude=True),
        ) -> str:
            """Modify the text content of a specific campaign page."""
            before = client.get_campaign_entry(entry_id)
            entry = client.update_campaign_entry(entry_id, text)
            EDIT_LOG.info(
                EDIT_MESSAGE,
                {
                    "action": "update",
                    "resource_type": "campaign_entry",
                    "resource_id": entry.id,
                    "before": before.model_dump(),
                    "after": entry.model_dump(),
                },
            )
            return f"Campaign entry (page) updated successfully:\n{entry.model_dump_json(indent=2)}"

        @server.tool()
        @require_logger
        def delete_campaign_entry(
            entry_id: str = Field(..., description="The ID of the campaign entry (page) to delete"),
            client: typing.Any = Field(default=None, exclude=True),
        ) -> str:
            """Permanently delete a campaign page."""
            before = client.get_campaign_entry(entry_id)
            client.delete_campaign_entry(entry_id)
            EDIT_LOG.info(
                EDIT_MESSAGE,
                {
                    "action": "delete",
                    "resource_type": "campaign_entry",
                    "resource_id": entry_id,
                    "before": before.model_dump(),
                    "after": None,
                },
            )
            return f"Campaign entry (page) {entry_id} deleted successfully."

    return server


def run_mcp_server(read_only: bool = True) -> None:
    """Run the Campaign Logger MCP server."""
    server = create_mcp_server(read_only=read_only)
    server.run()
