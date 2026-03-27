"""Flight search agent node for LangGraph."""

from __future__ import annotations

from typing import Any

from tools.flight_tools import search_flights


def flight_agent_node(state: dict[str, Any]) -> dict[str, Any]:
    """LangGraph node: searches for flights based on trip request state."""
    request = state["request"]

    flights = search_flights(
        departure_city=request["departure_city"],
        destination_city=request["destination"],
        outbound_date=request["start_date"],
        return_date=request["end_date"],
    )

    return {"flights": [f.model_dump() for f in flights]}
