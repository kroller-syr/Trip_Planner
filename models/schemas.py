from __future__ import annotations

from datetime import date
from typing import Literal, Union

from pydantic import BaseModel, Field


class TripRequest(BaseModel):
    destination: str = Field(description="Where the user wants to go")
    departure_city: str = Field(description="Where the user is departing from")
    start_date: date
    end_date: date
    lodging_type: Literal["hotel", "rental"] = Field(
        description="Whether the user prefers a hotel or a rental property"
    )
    bedrooms: int = Field(default=1, ge=1, le=10, description="Number of bedrooms needed")


class FlightOption(BaseModel):
    airline: str
    flight_numbers: str = ""
    departure_time: str = ""
    arrival_time: str = ""
    departure_airport: str = ""
    arrival_airport: str = ""
    price: float = 0.0
    duration_minutes: int = 0
    stops: int = 0
    booking_url: str = ""


class HotelOption(BaseModel):
    name: str
    rating: float = 0.0
    price_per_night: float = 0.0
    total_price: float = 0.0
    address: str = ""
    amenities: list[str] = Field(default_factory=list)
    booking_url: str = ""


class RentalPropertyOption(BaseModel):
    name: str
    property_type: str = ""  # house, apartment, condo
    price_per_night: float = 0.0
    total_price: float = 0.0
    bedrooms: int = 1
    rating: float = 0.0
    platform: str = ""  # Airbnb, VRBO
    listing_url: str = ""


class RentalCarOption(BaseModel):
    company: str
    car_type: str = ""  # economy, midsize, SUV
    price_per_day: float = 0.0
    total_price: float = 0.0
    booking_url: str = ""


class RestaurantOption(BaseModel):
    name: str
    cuisine: str = ""
    rating: float = 0.0
    price_level: str = ""
    address: str = ""
    review_count: int = 0
    maps_url: str = ""


class TripPlan(BaseModel):
    request: TripRequest
    flights: list[FlightOption] = Field(default_factory=list)
    lodging: list[Union[HotelOption, RentalPropertyOption]] = Field(default_factory=list)
    rental_cars: list[RentalCarOption] = Field(default_factory=list)
    restaurants: list[RestaurantOption] = Field(default_factory=list)
    estimated_total_cost: float = 0.0
    cost_breakdown: dict[str, float] = Field(default_factory=dict)
