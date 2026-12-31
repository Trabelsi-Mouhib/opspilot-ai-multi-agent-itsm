from mcp.server import MCPServer
from backend.app.mcp.incident_analytics import (
    get_overall_kpis,
    get_top_bottleneck_groups,
    get_priority_breakdown,
)

mcp = MCPServer("opspilot-itsm-analytics")


@mcp.tool()
def overall_incident_kpis() -> dict:
    """Return deterministic KPIs across all 24,918 unique IT incidents (SLA met %, avg/median resolution hours, reassignments, reopens)."""
    return get_overall_kpis()


@mcp.tool()
def top_bottleneck_groups(top_n: int = 5) -> list[dict]:
    """Return the top N assignment groups with the highest average resolution time and SLA violation rates."""
    return get_top_bottleneck_groups(top_n=top_n)


@mcp.tool()
def incident_priority_breakdown() -> list[dict]:
    """Return incident volume, SLA compliance %, and average resolution hours grouped by priority."""
    return get_priority_breakdown()


if __name__ == "__main__":
    # Uses stdio by default for local MCP clients (Claude Desktop, Cursor, etc.)
    # Or pass transport="streamable-http" to serve over HTTP at /mcp
    mcp.run()