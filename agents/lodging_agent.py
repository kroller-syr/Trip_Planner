"""Lodging search agent node for LangGraph."""

from __future__ import annotations

from typing import Any

from tools.hotel_tools import search_hotels
from tools.rental_tools import search_rentals


def lodging_agent_node(state: dict[str, Any]) -> dict[str, Any]:
    """LangGraph node: searches for lodging (hotels or rentals) based on preference."""
    request = state["request"]
    lodging_type = request["lodging_type"]
    destination = request["destination"]
    check_in = request["start_date"]
    check_out = request["end_date"]
    bedrooms = request.get("bedrooms", 1)

    lodging: list[dict] = []

    if lodging_type == "hotel":
        hotels = search_hotels(destination, check_in, check_out, bedrooms=bedrooms)
        lodging = [h.model_dump() for h in hotels]
    elif lodging_type == "rental":
        rentals = search_rentals(destination, check_in, check_out, bedrooms=bedrooms)
        lodging = [r.model_dump() for r in rentals]
    else:
        # Show both if somehow neither is selected
        hotels = search_hotels(destination, check_in, check_out, bedrooms=bedrooms)
        rentals = search_rentals(destination, check_in, check_out, bedrooms=bedrooms)
        lodging = [h.model_dump() for h in hotels] + [r.model_dump() for r in rentals]

    return {"lodging": lodging}
