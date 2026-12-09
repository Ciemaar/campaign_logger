import asyncio
import json
import logging
import os
import stat
import sys

import pytest

from campaign_logger.api import GeneratorClient
from campaign_logger.api import LoggerClient
from campaign_logger.mcp_server import EDIT_LOG
from campaign_logger.mcp_server import EMAIL_MASK
from campaign_logger.mcp_server import create_mcp_server
from campaign_logger.models import CampaignEntry
from campaign_logger.models import LogEntry
from campaign_logger.tags import NOTE_TAG_SYMBOL
from campaign_logger.tags import TAG_NAMES
from campaign_logger.tags import TAG_TYPES
from campaign_logger.tags import render_legend


@pytest.fixture
def mock_logger_client(mocker):
    client = mocker.MagicMock(spec=LoggerClient)
    mocker.patch("campaign_logger.mcp_server.LoggerClient", return_value=client)
    return client


@pytest.fixture
def mock_generator_client(mocker):
    client = mocker.MagicMock(spec=GeneratorClient)
    mocker.patch("campaign_logger.mcp_server.GeneratorClient", return_value=client)
    return client


@pytest.fixture
def auth_env(mocker):
    mocker.patch.dict(
        os.environ,
        {"CL_GENERATOR_TOKEN": "test-token", "CL_LOGGER_CLIENT_ID": "test-id", "CL_LOGGER_CLIENT_SECRET": "test-secret"},
        clear=True,
    )
    mocker.patch("campaign_logger.mcp_server.load_config")


@pytest.fixture(autouse=True)
def edit_log_dir(tmp_path, mocker):
    """Send the edit log to a temporary directory, never the real home, and close it afterwards."""
    log_dir = tmp_path / "edit-log"
    mocker.patch("campaign_logger.mcp_server.edit_log_dir", return_value=log_dir)
    yield log_dir
    for handler in list(EDIT_LOG.handlers):
        EDIT_LOG.removeHandler(handler)
        handler.close()


def logged_edits(log_dir):
    """Return every record in the edit log as parsed JSON, flushing the handler first."""
    for handler in EDIT_LOG.handlers:
        handler.flush()
    return [json.loads(line) for line in (log_dir / "mcp_edits.log").read_text(encoding="utf-8").splitlines()]


def test_list_campaigns(mock_logger_client, auth_env, mocker):
    server = create_mcp_server(read_only=True)

    # Mock return value
    mock_campaign = mocker.MagicMock()
    mock_campaign.id = "c1"
    mock_campaign.title = "Campaign 1"
    mock_campaign.description = "Desc 1"
    mock_logger_client.get_campaigns.return_value = [mock_campaign]

    server._tool_manager._tools.get("list_campaigns")
    result = asyncio.run(server.call_tool("list_campaigns", {}))
    assert "c1: Campaign 1" in str(result)


def test_get_campaign(mock_logger_client, auth_env, mocker):
    server = create_mcp_server(read_only=True)

    mock_campaign = mocker.MagicMock()
    mock_campaign.id = "c1"
    mock_campaign.model_dump.return_value = {"id": "c1"}
    mock_campaign.model_dump_json.return_value = '{"id": "c1"}'
    mock_logger_client.get_campaign.return_value = mock_campaign

    result = asyncio.run(server.call_tool("get_campaign", {"campaign_id": "c1"}))
    assert "c1" in str(result)


def test_list_logs(mock_logger_client, auth_env, mocker):
    server = create_mcp_server(read_only=True)

    mock_log = mocker.MagicMock()
    mock_log.id = "l1"
    mock_log.title = "Log 1"
    mock_log.description = "Desc 1"
    mock_logger_client.get_logs.return_value = [mock_log]

    result = asyncio.run(server.call_tool("list_logs", {}))
    assert "l1: Log 1" in str(result)


def test_get_log(mock_logger_client, auth_env, mocker):
    server = create_mcp_server(read_only=True)

    mock_log = mocker.MagicMock()
    mock_log.id = "l1"
    mock_log.model_dump.return_value = {"id": "l1"}
    mock_log.model_dump_json.return_value = '{"id": "l1"}'
    mock_logger_client.get_log.return_value = mock_log

    result = asyncio.run(server.call_tool("get_log", {"log_id": "l1"}))
    assert "l1" in str(result)


def test_list_log_entries(mock_logger_client, auth_env, mocker):
    server = create_mcp_server(read_only=True)

    # A real model, so listing_label is the one the MCP server actually calls.
    mock_logger_client.get_log_entries.return_value = [LogEntry(id="e1", type="log-entries", title="Entry 1", raw_text="text")]

    result = asyncio.run(server.call_tool("list_log_entries", {}))
    assert "e1: Entry 1" in str(result)


def test_get_log_entry(mock_logger_client, auth_env, mocker):
    server = create_mcp_server(read_only=True)

    mock_entry = mocker.MagicMock()
    mock_entry.id = "e1"
    mock_entry.model_dump.return_value = {"id": "e1"}
    mock_entry.model_dump_json.return_value = '{"id": "e1"}'
    mock_logger_client.get_log_entry.return_value = mock_entry

    result = asyncio.run(server.call_tool("get_log_entry", {"entry_id": "e1"}))
    assert "e1" in str(result)


def test_list_campaign_entries(mock_logger_client, auth_env, mocker):
    server = create_mcp_server(read_only=True)

    mock_logger_client.get_campaign_entries.return_value = [
        CampaignEntry(id="ce1", type="campaign-entries", tag_value="Camp Entry 1", raw_text="text")
    ]

    result = asyncio.run(server.call_tool("list_campaign_entries", {}))
    assert "ce1: Camp Entry 1" in str(result)


def test_get_campaign_entry(mock_logger_client, auth_env, mocker):
    server = create_mcp_server(read_only=True)

    mock_entry = mocker.MagicMock()
    mock_entry.id = "ce1"
    mock_entry.model_dump.return_value = {"id": "ce1"}
    mock_entry.model_dump_json.return_value = '{"id": "ce1"}'
    mock_logger_client.get_campaign_entry.return_value = mock_entry

    result = asyncio.run(server.call_tool("get_campaign_entry", {"entry_id": "ce1"}))
    assert "ce1" in str(result)


def test_list_generators(mock_generator_client, auth_env, mocker):
    server = create_mcp_server(read_only=True)

    mock_gen = mocker.MagicMock()
    mock_gen.id = "g1"
    mock_gen.name = "Gen 1"
    mock_generator_client.list_generators.return_value = [mock_gen]

    result = asyncio.run(server.call_tool("list_generators", {}))
    assert "g1: Gen 1" in str(result)


def test_get_generator(mock_generator_client, auth_env, mocker):
    server = create_mcp_server(read_only=True)

    mock_gen = mocker.MagicMock()
    mock_gen.model_dump_json.return_value = '{"id": "g1"}'
    mock_generator_client.get_generator.return_value = mock_gen

    result = asyncio.run(server.call_tool("get_generator", {"generator_id": "g1"}))
    assert "g1" in str(result)


def test_get_generator_by_name_fallback(mock_generator_client, auth_env, mocker):
    server = create_mcp_server(read_only=True)

    mock_generator_client.get_generator.side_effect = Exception("Not found")
    mock_gen = mocker.MagicMock()
    mock_gen.model_dump_json.return_value = '{"id": "g1"}'
    mock_generator_client.get_generator_by_name.return_value = mock_gen

    result = asyncio.run(server.call_tool("get_generator", {"generator_id": "g1"}))
    assert "g1" in str(result)


def test_get_generator_not_found(mock_generator_client, auth_env, mocker):
    server = create_mcp_server(read_only=True)

    mock_generator_client.get_generator.side_effect = Exception("Not found")
    mock_generator_client.get_generator_by_name.return_value = None

    with pytest.raises(Exception, match="Generator not found"):
        asyncio.run(server.call_tool("get_generator", {"generator_id": "g1"}))


def test_generate_result(mock_generator_client, auth_env, mocker):
    server = create_mcp_server(read_only=True)

    mock_generator_client.execute_operation.return_value = {"result": "success"}

    result = asyncio.run(server.call_tool("generate_result", {"target": "g1"}))
    assert "success" in str(result)


def test_generate_result_fallback(mock_generator_client, auth_env, mocker):
    server = create_mcp_server(read_only=True)

    mock_generator_client.execute_operation.side_effect = [Exception("Not found"), {"result": "success"}]
    mock_gen = mocker.MagicMock()
    mock_gen.id = "g1"
    mock_generator_client.get_generator_by_name.return_value = mock_gen

    result = asyncio.run(server.call_tool("generate_result", {"target": "g1"}))
    assert "success" in str(result)


def test_generate_result_not_found(mock_generator_client, auth_env, mocker):
    server = create_mcp_server(read_only=True)

    mock_generator_client.execute_operation.side_effect = Exception("Not found")
    mock_generator_client.get_generator_by_name.return_value = None

    with pytest.raises(Exception, match="Generator not found"):
        asyncio.run(server.call_tool("generate_result", {"target": "g1"}))


# Write tools
def test_create_campaign(mock_logger_client, auth_env, mocker):
    server = create_mcp_server(read_only=False)

    mock_campaign = mocker.MagicMock()
    mock_campaign.id = "c1"
    mock_campaign.model_dump.return_value = {"id": "c1"}
    mock_campaign.model_dump_json.return_value = '{"id": "c1"}'
    mock_logger_client.create_campaign.return_value = mock_campaign

    result = asyncio.run(server.call_tool("create_campaign", {"title": "C1"}))
    assert "c1" in str(result)


def test_update_campaign(mock_logger_client, auth_env, mocker):
    server = create_mcp_server(read_only=False)

    mock_campaign = mocker.MagicMock()
    mock_campaign.id = "c1"
    mock_campaign.model_dump.return_value = {"id": "c1"}
    mock_campaign.model_dump_json.return_value = '{"id": "c1"}'
    mock_logger_client.update_campaign.return_value = mock_campaign
    mock_logger_client.get_campaign.return_value = mock_campaign

    result = asyncio.run(server.call_tool("update_campaign", {"campaign_id": "c1"}))
    assert "c1" in str(result)


def test_delete_campaign(mock_logger_client, auth_env, mocker):
    server = create_mcp_server(read_only=False)

    mock_campaign = mocker.MagicMock()
    mock_campaign.id = "c1"
    mock_campaign.model_dump.return_value = {"id": "c1"}
    mock_logger_client.get_campaign.return_value = mock_campaign

    result = asyncio.run(server.call_tool("delete_campaign", {"campaign_id": "c1"}))
    assert "deleted" in str(result).lower()


def test_create_log(mock_logger_client, auth_env, mocker):
    server = create_mcp_server(read_only=False)

    mock_log = mocker.MagicMock()
    mock_log.id = "l1"
    mock_log.model_dump.return_value = {"id": "l1"}
    mock_log.model_dump_json.return_value = '{"id": "l1"}'
    mock_logger_client.create_log.return_value = mock_log

    result = asyncio.run(server.call_tool("create_log", {"campaign_id": "c1", "title": "L1"}))
    assert "l1" in str(result)


def test_update_log(mock_logger_client, auth_env, mocker):
    server = create_mcp_server(read_only=False)

    mock_log = mocker.MagicMock()
    mock_log.id = "l1"
    mock_log.model_dump.return_value = {"id": "l1"}
    mock_log.model_dump_json.return_value = '{"id": "l1"}'
    mock_logger_client.update_log.return_value = mock_log
    mock_logger_client.get_log.return_value = mock_log

    result = asyncio.run(server.call_tool("update_log", {"log_id": "l1"}))
    assert "l1" in str(result)


def test_delete_log(mock_logger_client, auth_env, mocker):
    server = create_mcp_server(read_only=False)

    mock_log = mocker.MagicMock()
    mock_log.id = "l1"
    mock_log.model_dump.return_value = {"id": "l1"}
    mock_logger_client.get_log.return_value = mock_log

    result = asyncio.run(server.call_tool("delete_log", {"log_id": "l1"}))
    assert "deleted" in str(result).lower()


def test_create_log_entry(mock_logger_client, auth_env, mocker):
    server = create_mcp_server(read_only=False)

    mock_entry = mocker.MagicMock()
    mock_entry.id = "e1"
    mock_entry.model_dump.return_value = {"id": "e1"}
    mock_entry.model_dump_json.return_value = '{"id": "e1"}'
    mock_logger_client.create_log_entry.return_value = mock_entry

    result = asyncio.run(server.call_tool("create_log_entry", {"log_id": "l1", "text": "T1"}))
    assert "e1" in str(result)


def test_update_log_entry(mock_logger_client, auth_env, mocker):
    server = create_mcp_server(read_only=False)

    mock_entry = mocker.MagicMock()
    mock_entry.id = "e1"
    mock_entry.model_dump.return_value = {"id": "e1"}
    mock_entry.model_dump_json.return_value = '{"id": "e1"}'
    mock_logger_client.update_log_entry.return_value = mock_entry
    mock_logger_client.get_log_entry.return_value = mock_entry

    result = asyncio.run(server.call_tool("update_log_entry", {"entry_id": "e1", "text": "T2"}))
    assert "e1" in str(result)


def test_delete_log_entry(mock_logger_client, auth_env, mocker):
    server = create_mcp_server(read_only=False)

    mock_entry = mocker.MagicMock()
    mock_entry.id = "e1"
    mock_entry.model_dump.return_value = {"id": "e1"}
    mock_logger_client.get_log_entry.return_value = mock_entry

    result = asyncio.run(server.call_tool("delete_log_entry", {"entry_id": "e1"}))
    assert "deleted" in str(result).lower()


def test_create_campaign_entry(mock_logger_client, auth_env, mocker):
    server = create_mcp_server(read_only=False)

    mock_entry = mocker.MagicMock()
    mock_entry.id = "ce1"
    mock_entry.model_dump.return_value = {"id": "ce1"}
    mock_entry.model_dump_json.return_value = '{"id": "ce1"}'
    mock_logger_client.create_campaign_entry.return_value = mock_entry

    result = asyncio.run(server.call_tool("create_campaign_entry", {"campaign_id": "c1", "text": "T1"}))
    assert "ce1" in str(result)


def test_update_campaign_entry(mock_logger_client, auth_env, mocker):
    server = create_mcp_server(read_only=False)

    mock_entry = mocker.MagicMock()
    mock_entry.id = "ce1"
    mock_entry.model_dump.return_value = {"id": "ce1"}
    mock_entry.model_dump_json.return_value = '{"id": "ce1"}'
    mock_logger_client.update_campaign_entry.return_value = mock_entry
    mock_logger_client.get_campaign_entry.return_value = mock_entry

    result = asyncio.run(server.call_tool("update_campaign_entry", {"entry_id": "ce1", "text": "T2"}))
    assert "ce1" in str(result)


def test_delete_campaign_entry(mock_logger_client, auth_env, mocker):
    server = create_mcp_server(read_only=False)

    mock_entry = mocker.MagicMock()
    mock_entry.id = "ce1"
    mock_entry.model_dump.return_value = {"id": "ce1"}
    mock_logger_client.get_campaign_entry.return_value = mock_entry

    result = asyncio.run(server.call_tool("delete_campaign_entry", {"entry_id": "ce1"}))
    assert "deleted" in str(result).lower()


# --- get_tag_types: the one tool that needs no credentials (#87, #97) ---------


@pytest.fixture
def no_auth_env(mocker):
    """No credentials at all, and no config file to supply any."""
    mocker.patch.dict(os.environ, {}, clear=True)
    mocker.patch("campaign_logger.mcp_server.load_config")


def call_tag_types(server, arguments=None):
    """Invoke ``get_tag_types`` and parse its JSON payload."""
    result = asyncio.run(server.call_tool("get_tag_types", arguments or {}))
    return json.loads(result.content[0].text)


def test_get_tag_types_needs_no_credentials(no_auth_env):
    """The table is static, so this must answer where every other tool raises.

    Asserted against a server built with an empty environment: if the tool ever
    acquires a ``require_logger``/``require_generator`` wrapper, this fails.
    """
    payload = call_tag_types(create_mcp_server(read_only=True))
    assert payload["tag-types"]


@pytest.mark.parametrize("read_only", [True, False])
def test_get_tag_types_registered_in_both_modes(no_auth_env, read_only):
    """Reading the type system is not a write, so --write must not be required."""
    server = create_mcp_server(read_only=read_only)
    assert "get_tag_types" in server._tool_manager._tools


def test_get_tag_types_covers_every_symbol(no_auth_env):
    """Every symbol in TAG_TYPES is reported, with its label and short name."""
    payload = call_tag_types(create_mcp_server(read_only=True))

    reported = {entry["symbol"]: entry for entry in payload["tag-types"]}
    assert reported.keys() == TAG_TYPES.keys()
    for symbol, label in TAG_TYPES.items():
        assert reported[symbol]["label"] == label
        assert reported[symbol]["name"] == TAG_NAMES[symbol]


def test_get_tag_types_reports_the_legend_and_note_symbol(no_auth_env):
    """The rendered legend is served as-is rather than re-derived by the caller."""
    payload = call_tag_types(create_mcp_server(read_only=True))
    assert payload["legend"] == render_legend()
    assert payload["note-symbol"] == NOTE_TAG_SYMBOL


def test_get_tag_types_accepts_a_campaign_and_says_it_did_not_apply_it(no_auth_env):
    """The campaign argument is recorded, never silently treated as honoured.

    This is the contract that keeps #97 visible: a caller passing a campaign must
    be able to tell from the response that the answer is not campaign-scoped,
    rather than having to know. When #97 lands, this assertion is what should
    change -- deliberately, not by accident.
    """
    payload = call_tag_types(create_mcp_server(read_only=True), {"campaign": "Steel and Chaos"})

    assert payload["campaign-requested"] == "Steel and Chaos"
    assert payload["campaign-applied"] is None
    assert payload["scope"] == "campaign-logger-defaults"
    assert "#97" in payload["campaign-scoping"]


def test_get_tag_types_campaign_is_optional(no_auth_env):
    """Omitting the campaign is valid and reports no campaign requested."""
    payload = call_tag_types(create_mcp_server(read_only=True))
    assert payload["campaign-requested"] is None


def test_update_campaign_fails_when_prefetch_fails(mock_logger_client, auth_env, mocker):
    server = create_mcp_server(read_only=False)

    mock_logger_client.get_campaign.side_effect = Exception("Not found")

    with pytest.raises(Exception, match="Error executing tool update_campaign"):
        asyncio.run(server.call_tool("update_campaign", {"campaign_id": "c1"}))


# Edit log
def test_read_only_server_writes_no_edit_log(mock_logger_client, auth_env, edit_log_dir):
    create_mcp_server(read_only=True)
    assert not edit_log_dir.exists()
    assert not [h for h in EDIT_LOG.handlers if isinstance(h, logging.FileHandler)]


def test_create_is_logged_with_after_only(mock_logger_client, auth_env, mocker, edit_log_dir):
    server = create_mcp_server(read_only=False)
    campaign = mocker.MagicMock(id="c1", **{"model_dump.return_value": {"id": "c1", "title": "T"}, "model_dump_json.return_value": "{}"})
    mock_logger_client.create_campaign.return_value = campaign

    asyncio.run(server.call_tool("create_campaign", {"title": "T"}))

    (record,) = logged_edits(edit_log_dir)
    assert record["action"] == "create"
    assert record["resource_type"] == "campaign"
    assert record["resource_id"] == "c1"
    assert record["before"] is None
    assert record["after"] == {"id": "c1", "title": "T"}
    assert record["timestamp"].endswith("+00:00")


def test_update_is_logged_with_before_and_after(mock_logger_client, auth_env, mocker, edit_log_dir):
    server = create_mcp_server(read_only=False)
    old = mocker.MagicMock(id="e1", **{"model_dump.return_value": {"id": "e1", "text": "old"}})
    new = mocker.MagicMock(id="e1", **{"model_dump.return_value": {"id": "e1", "text": "new"}, "model_dump_json.return_value": "{}"})
    mock_logger_client.get_log_entry.return_value = old
    mock_logger_client.update_log_entry.return_value = new

    asyncio.run(server.call_tool("update_log_entry", {"entry_id": "e1", "text": "new"}))

    (record,) = logged_edits(edit_log_dir)
    assert (record["action"], record["resource_type"], record["resource_id"]) == ("update", "log_entry", "e1")
    assert record["before"] == {"id": "e1", "text": "old"}
    assert record["after"] == {"id": "e1", "text": "new"}


def test_delete_is_logged_with_before_only(mock_logger_client, auth_env, mocker, edit_log_dir):
    server = create_mcp_server(read_only=False)
    page = mocker.MagicMock(id="ce1", **{"model_dump.return_value": {"id": "ce1", "text": "gone"}})
    mock_logger_client.get_campaign_entry.return_value = page

    asyncio.run(server.call_tool("delete_campaign_entry", {"entry_id": "ce1"}))

    (record,) = logged_edits(edit_log_dir)
    assert (record["action"], record["resource_type"], record["resource_id"]) == ("delete", "campaign_entry", "ce1")
    assert record["before"] == {"id": "ce1", "text": "gone"}
    assert record["after"] is None


def test_email_addresses_are_masked_in_the_edit_log(mock_logger_client, auth_env, mocker, edit_log_dir):
    server = create_mcp_server(read_only=False)
    dump = {"id": "c1", "joined_players": [{"email_address": "player.one+cl@example.co.uk"}], "description": "ask gm@example.com"}
    campaign = mocker.MagicMock(id="c1", **{"model_dump.return_value": dump, "model_dump_json.return_value": "{}"})
    mock_logger_client.create_campaign.return_value = campaign

    asyncio.run(server.call_tool("create_campaign", {"title": "T"}))

    text = (edit_log_dir / "mcp_edits.log").read_text(encoding="utf-8")
    assert "example" not in text
    (record,) = logged_edits(edit_log_dir)
    assert record["after"]["joined_players"] == [{"email_address": EMAIL_MASK}]
    assert record["after"]["description"] == f"ask {EMAIL_MASK}"


def test_edit_log_does_not_propagate_or_duplicate(mock_logger_client, auth_env, mocker, edit_log_dir, caplog):
    create_mcp_server(read_only=False)
    server = create_mcp_server(read_only=False)
    campaign = mocker.MagicMock(id="c1", **{"model_dump.return_value": {"id": "c1"}, "model_dump_json.return_value": "{}"})
    mock_logger_client.create_campaign.return_value = campaign

    with caplog.at_level("INFO"):
        asyncio.run(server.call_tool("create_campaign", {"title": "T"}))

    assert EDIT_LOG.propagate is False
    assert [r for r in caplog.records if r.name == EDIT_LOG.name] == []
    assert len([h for h in EDIT_LOG.handlers if isinstance(h, logging.FileHandler)]) == 1
    assert len(logged_edits(edit_log_dir)) == 1


def create_page_and_read_log(mock_logger_client, mocker, log_dir, text):
    """Create a page holding ``text`` through the MCP tool and return the one record it logged."""
    server = create_mcp_server(read_only=False)
    mock_logger_client.create_campaign_entry.return_value = CampaignEntry(id="ce1", type="campaign-entries", raw_text=text)
    asyncio.run(server.call_tool("create_campaign_entry", {"campaign_id": "c1", "text": text}))
    (record,) = logged_edits(log_dir)
    return record


# Masking once ran over the serialised JSON, where a match could start inside an escape such as \n or \u00e9.
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param("Contact:\ngm@example.com", f"Contact:\n{EMAIL_MASK}", id="email-after-newline"),
        pytest.param("Contact:\tgm@example.com", f"Contact:\t{EMAIL_MASK}", id="email-after-tab"),
        pytest.param("C:\\gm@example.com", f"C:\\{EMAIL_MASK}", id="email-after-backslash"),
        pytest.param('"gm@example.com"', f'"{EMAIL_MASK}"', id="quoted-email"),
        pytest.param("mail josé@example.com", f"mail {EMAIL_MASK}", id="accented-local-part"),
        pytest.param("mail gm@exämple.com", f"mail {EMAIL_MASK}", id="accented-domain"),
        pytest.param("🎲gm@example.com", f"🎲{EMAIL_MASK}", id="email-after-emoji"),
        pytest.param("Seen:\n@Dr.Jones left", "Seen:\n@Dr.Jones left", id="tag-after-newline"),
        pytest.param("Seen:\t@St.Ives", "Seen:\t@St.Ives", id="tag-after-tab"),
        pytest.param("é @Dr.Jones", "é @Dr.Jones", id="tag-after-accent"),
    ],
)
def test_masking_keeps_the_log_line_readable(mock_logger_client, auth_env, mocker, edit_log_dir, text, expected):
    record = create_page_and_read_log(mock_logger_client, mocker, edit_log_dir, text)
    assert record["after"]["raw_text"] == expected


@pytest.mark.parametrize("separator", [chr(code) for code in range(32)] + ["\\", '"', "\x7f", "\u2028", "→", "🎲"], ids=ascii)
def test_a_tag_survives_directly_after_any_character_json_escapes(mock_logger_client, auth_env, mocker, edit_log_dir, separator):
    """No character JSON writes as an escape may join the following tag into an "email address"."""
    # No separator here is a letter or digit: one of those directly before "@" really would be part of an address.
    text = f"before{separator}@Dr.Jones"
    record = create_page_and_read_log(mock_logger_client, mocker, edit_log_dir, text)
    assert record["after"]["raw_text"] == text


def test_email_addresses_are_masked_in_keys_and_non_json_values(mock_logger_client, auth_env, mocker, edit_log_dir):
    class Contact:
        def __str__(self):
            return "owner:\nowner@example.com"

    server = create_mcp_server(read_only=False)
    dump = {"id": "c1", "players": {"key@example.com": ("a@example.com",)}, "contact": Contact()}
    campaign = mocker.MagicMock(id="c1", **{"model_dump.return_value": dump, "model_dump_json.return_value": "{}"})
    mock_logger_client.create_campaign.return_value = campaign

    asyncio.run(server.call_tool("create_campaign", {"title": "T"}))

    (record,) = logged_edits(edit_log_dir)
    assert record["after"] == {"id": "c1", "players": {EMAIL_MASK: [EMAIL_MASK]}, "contact": f"owner:\n{EMAIL_MASK}"}


def test_failed_log_write_does_not_print_the_record(mock_logger_client, auth_env, mocker, edit_log_dir, capsys):
    """``logging``'s default error report prints the record's arguments, unmasked."""
    server = create_mcp_server(read_only=False)
    text = "SECRET plot, ask gm@example.com"
    mock_logger_client.create_campaign_entry.return_value = CampaignEntry(id="ce1", type="campaign-entries", raw_text=text)
    (handler,) = EDIT_LOG.handlers
    mocker.patch.object(handler, "stream", **{"write.side_effect": OSError(28, "No space left on device")})

    result = asyncio.run(server.call_tool("create_campaign_entry", {"campaign_id": "c1", "text": text}))

    assert "created successfully" in str(result)
    err = capsys.readouterr().err
    assert "could not write the edit log" in err
    assert "create campaign_entry ce1" in err
    assert "No space left on device" in err
    assert "SECRET" not in err
    assert "gm@example.com" not in err


@pytest.mark.skipif(sys.platform == "win32", reason="Windows has no POSIX file modes")
def test_edit_log_is_readable_only_by_its_owner(mock_logger_client, auth_env, mocker, edit_log_dir):
    previous = os.umask(0o002)
    try:
        edit_log_dir.mkdir(mode=0o755)  # a directory that already exists keeps its mode, so the file must protect itself
        create_page_and_read_log(mock_logger_client, mocker, edit_log_dir, "x")
    finally:
        os.umask(previous)
    assert stat.S_IMODE((edit_log_dir / "mcp_edits.log").stat().st_mode) == 0o600
