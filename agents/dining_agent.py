"""Dining/restaurant search agent node for LangGraph."""

from __future__ import annotations

from typing import Any

from tools.restaurant_tools import search_restaurants


def dining_agent_node(state: dict[str, Any]) -> dict[str, Any]:
    """LangGraph node: searches for highly-rated restaurants at the destination."""
    request = state["request"]

    restaurants = search_restaurants(
        destination=request["destination"],
        min_rating=4.0,
    )

    return {"restaurants": [r.model_dump() for r in restaurants]}
