"""LangGraph orchestrator — coordinates all specialized agents in parallel."""

from __future__ import annotations

import operator
from datetime import date as dt_date
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, StateGraph

from agents.dining_agent import dining_agent_node
from agents.flight_agent import flight_agent_node
from agents.lodging_agent import lodging_agent_node
from agents.rental_car_agent import rental_car_agent_node


def _merge_list(left: list, right: list) -> list:
    """Reducer that merges two lists (used for parallel fan-in)."""
    return left + right


class TripState(TypedDict, total=False):
    request: dict[str, Any]
    flights: Annotated[list[dict], _merge_list]
    lodging: Annotated[list[dict], _merge_list]
    rental_cars: Annotated[list[dict], _merge_list]
    restaurants: Annotated[list[dict], _merge_list]
    trip_plan: dict[str, Any]


def synthesizer_node(state: TripState) -> dict[str, Any]:
    """Synthesize results from all agents into a final trip plan with cost estimates."""
    request = state.get("request", {})
    flights = state.get("flights", [])
    lodging = state.get("lodging", [])
    rental_cars = state.get("rental_cars", [])
    restaurants = state.get("restaurants", [])

    # Calculate number of days for the trip
    try:
        start = dt_date.fromisoformat(request.get("start_date", ""))
        end = dt_date.fromisoformat(request.get("end_date", ""))
        num_days = max(1, (end - start).days)
    except (ValueError, TypeError):
        num_days = 1

    # Estimate costs using cheapest available options
    cheapest_flight = min((f.get("price", 0) for f in flights if f.get("price", 0) > 0), default=0)
    flight_cost = cheapest_flight * 2  # Round trip estimate if one-way prices

    cheapest_lodging = 0.0
    if lodging:
        totals = [l.get("total_price", 0) for l in lodging if l.get("total_price", 0) > 0]
        if totals:
            cheapest_lodging = min(totals)
        else:
            per_nights = [l.get("price_per_night", 0) for l in lodging if l.get("price_per_night", 0) > 0]
            if per_nights:
                cheapest_lodging = min(per_nights) * num_days

    cheapest_car = 0.0
    if rental_cars:
        car_totals = [c.get("total_price", 0) for c in rental_cars if c.get("total_price", 0) > 0]
        if car_totals:
            cheapest_car = min(car_totals)

    # Estimate dining: ~$50/day average for suggested restaurants
    dining_estimate = 50.0 * num_days

    total_estimate = flight_cost + cheapest_lodging + cheapest_car + dining_estimate

    cost_breakdown = {
        "flights": round(flight_cost, 2),
        "lodging": round(cheapest_lodging, 2),
        "rental_car": round(cheapest_car, 2),
        "dining_estimate": round(dining_estimate, 2),
    }

    trip_plan = {
        "request": request,
        "flights": flights,
        "lodging": lodging,
        "rental_cars": rental_cars,
        "restaurants": restaurants,
        "estimated_total_cost": round(total_estimate, 2),
        "cost_breakdown": cost_breakdown,
    }

    return {"trip_plan": trip_plan}


def build_graph() -> StateGraph:
    """Build the LangGraph StateGraph with parallel agent fan-out."""
    graph = StateGraph(TripState)

    # Add nodes
    graph.add_node("flight_agent", flight_agent_node)
    graph.add_node("lodging_agent", lodging_agent_node)
    graph.add_node("rental_car_agent", rental_car_agent_node)
    graph.add_node("dining_agent", dining_agent_node)
    graph.add_node("synthesizer", synthesizer_node)

    # Fan-out: START → all 4 agents in parallel
    graph.set_entry_point("flight_agent")
    graph.add_edge("flight_agent", "synthesizer")

    # For parallel execution, we add all agents as entry points
    # LangGraph handles this via conditional edges or multiple entry points
    # Using a dispatcher node for clean parallel fan-out

    return graph


def _dispatch_node(state: TripState) -> list[str]:
    """Return all agent node names to dispatch in parallel."""
    return ["flight_agent", "lodging_agent", "rental_car_agent", "dining_agent"]


def build_trip_planner_graph():
    """Build and compile the full trip planner graph with parallel execution."""
    graph = StateGraph(TripState)

    # Dispatcher — fans out to all agents
    graph.add_node("dispatcher", lambda state: {})
    graph.add_node("flight_agent", flight_agent_node)
    graph.add_node("lodging_agent", lodging_agent_node)
    graph.add_node("rental_car_agent", rental_car_agent_node)
    graph.add_node("dining_agent", dining_agent_node)
    graph.add_node("synthesizer", synthesizer_node)

    # Entry point
    graph.set_entry_point("dispatcher")

    # Fan-out: dispatcher → all 4 agents
    graph.add_edge("dispatcher", "flight_agent")
    graph.add_edge("dispatcher", "lodging_agent")
    graph.add_edge("dispatcher", "rental_car_agent")
    graph.add_edge("dispatcher", "dining_agent")

    # Fan-in: all 4 agents → synthesizer
    graph.add_edge("flight_agent", "synthesizer")
    graph.add_edge("lodging_agent", "synthesizer")
    graph.add_edge("rental_car_agent", "synthesizer")
    graph.add_edge("dining_agent", "synthesizer")

    # Synthesizer → END
    graph.add_edge("synthesizer", END)

    return graph.compile()


def run_trip_planner(
    destination: str,
    departure_city: str,
    start_date: str,
    end_date: str,
    lodging_type: str,
    bedrooms: int = 1,
) -> dict[str, Any]:
    """Run the full trip planning pipeline.

    Args:
        destination: Where the user wants to go
        departure_city: Where the user is departing from
        start_date: Trip start date (YYYY-MM-DD)
        end_date: Trip end date (YYYY-MM-DD)
        lodging_type: "hotel" or "rental"
        bedrooms: Number of bedrooms needed

    Returns:
        Complete trip plan dict with flights, lodging, cars, restaurants, and cost estimates
    """
    app = build_trip_planner_graph()

    initial_state: TripState = {
        "request": {
            "destination": destination,
            "departure_city": departure_city,
            "start_date": start_date,
            "end_date": end_date,
            "lodging_type": lodging_type,
            "bedrooms": bedrooms,
        },
        "flights": [],
        "lodging": [],
        "rental_cars": [],
        "restaurants": [],
    }

    result = app.invoke(initial_state)
    return result.get("trip_plan", {})
