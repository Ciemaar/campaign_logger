###########
 Changelog
###########

********************
 0.0.0 (2022-02-08)
********************

-  First release on PyPI.

-  Added an audit log for edit operations through the MCP server's write
   tools. Kept in ``~/.campaign_logger/mcp_edits.log``, one JSON object
   per line with the ``before`` and ``after`` of each edit and email
   addresses masked; rotated daily and kept for 30 days. A read-only
   server writes no log.
