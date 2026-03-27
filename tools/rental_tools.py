"""Mock rental property search tool (Airbnb/VRBO style)."""

from __future__ import annotations

import hashlib
import urllib.parse
from datetime import date as dt_date

from models.schemas import RentalPropertyOption


def search_rentals(
    destination: str,
    check_in_date: str,
    check_out_date: str,
    bedrooms: int = 1,
) -> list[RentalPropertyOption]:
    """Search for rental properties. Returns mock data with real platform search URLs.

    When real Airbnb/VRBO APIs become available, replace this implementation
    while keeping the same function signature.
    """
    num_nights = max(1, _count_nights(check_in_date, check_out_date))
    dest_encoded = urllib.parse.quote(destination)

    airbnb_url = f"https://www.airbnb.com/s/{dest_encoded}/homes?checkin={check_in_date}&checkout={check_out_date}"
    vrbo_url = f"https://www.vrbo.com/search?destination={dest_encoded}&startDate={check_in_date}&endDate={check_out_date}"

    # Deterministic but varied mock data based on destination name
    seed = int(hashlib.md5(destination.encode()).hexdigest()[:8], 16)

    templates = [
        {
            "name": f"Charming Downtown Apartment in {destination}",
            "property_type": "apartment",
            "base_price": 95 + (seed % 40),
            "bedrooms": 1,
            "rating": 4.6,
            "platform": "Airbnb",
            "url": airbnb_url,
        },
        {
            "name": f"Spacious Family House near {destination} Center",
            "property_type": "house",
            "base_price": 175 + (seed % 60),
            "bedrooms": 3,
            "rating": 4.8,
            "platform": "VRBO",
            "url": vrbo_url,
        },
        {
            "name": f"Modern Loft with City Views - {destination}",
            "property_type": "apartment",
            "base_price": 120 + (seed % 35),
            "bedrooms": 1,
            "rating": 4.5,
            "platform": "Airbnb",
            "url": airbnb_url,
        },
        {
            "name": f"Cozy Cottage Retreat in {destination}",
            "property_type": "house",
            "base_price": 145 + (seed % 50),
            "bedrooms": 2,
            "rating": 4.7,
            "platform": "VRBO",
            "url": vrbo_url,
        },
        {
            "name": f"Luxury Condo with Pool - {destination}",
            "property_type": "condo",
            "base_price": 200 + (seed % 80),
            "bedrooms": 2,
            "rating": 4.9,
            "platform": "Airbnb",
            "url": airbnb_url,
        },
    ]

    rentals = []
    for t in templates:
        # Only include properties with enough bedrooms
        if t["bedrooms"] < bedrooms:
            continue
        ppn = float(t["base_price"])
        rentals.append(
            RentalPropertyOption(
                name=t["name"],
                property_type=t["property_type"],
                price_per_night=ppn,
                total_price=ppn * num_nights,
                bedrooms=t["bedrooms"],
                rating=t["rating"],
                platform=t["platform"],
                listing_url=t["url"],
            )
        )

    # If no rentals match, scale up the best option to match requested bedrooms
    if not rentals:
        best = max(templates, key=lambda t: t["bedrooms"])
        ppn = float(best["base_price"]) * (bedrooms / max(best["bedrooms"], 1))
        rentals.append(
            RentalPropertyOption(
                name=f"Large {bedrooms}BR {best['property_type'].title()} in {destination}",
                property_type=best["property_type"],
                price_per_night=round(ppn, 2),
                total_price=round(ppn * num_nights, 2),
                bedrooms=bedrooms,
                rating=best["rating"],
                platform=best["platform"],
                listing_url=best["url"],
            )
        )

    return rentals


def _count_nights(check_in: str, check_out: str) -> int:
    try:
        d_in = dt_date.fromisoformat(check_in)
        d_out = dt_date.fromisoformat(check_out)
        return (d_out - d_in).days
    except (ValueError, TypeError):
        return 1
