"""The read-only log tools behind the v2 MCP server (CONTRACT_V2 sections 2-3). STUB: not implemented yet."""
MAX_READ = MAX_MATCHES = MAX_CALLS = None


class ToolError(ValueError):
    """A tool call the policy refuses."""


class LogTools:
    def __init__(self, incidents_dir, incident_id, max_calls=None):
        raise NotImplementedError("tools_v2 not implemented yet")
