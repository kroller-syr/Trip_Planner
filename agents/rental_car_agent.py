"""Rental car search agent node for LangGraph."""

from __future__ import annotations

from typing import Any

from tools.car_tools import search_rental_cars


def rental_car_agent_node(state: dict[str, Any]) -> dict[str, Any]:
    """LangGraph node: searches for rental cars at the destination."""
    request = state["request"]

    cars = search_rental_cars(
        destination=request["destination"],
        pickup_date=request["start_date"],
        return_date=request["end_date"],
        bedrooms=request.get("bedrooms", 1),
    )

    return {"rental_cars": [c.model_dump() for c in cars]}
