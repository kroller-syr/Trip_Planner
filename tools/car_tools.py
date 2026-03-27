"""Mock rental car search tool."""

from __future__ import annotations

import urllib.parse
from datetime import date as dt_date

from models.schemas import RentalCarOption


def search_rental_cars(
    destination: str,
    pickup_date: str,
    return_date: str,
    bedrooms: int = 1,
) -> list[RentalCarOption]:
    """Search for rental cars. Returns mock data with real platform search URLs.

    Vehicle selection adapts to group size derived from bedrooms:
    - 1 bedroom: compact/sporty vehicles (2-4 seats)
    - 2+ bedrooms: larger SUVs and vans (6-8 seats)
    """
    num_days = max(1, _count_days(pickup_date, return_date))
    dest_encoded = urllib.parse.quote(destination)

    if bedrooms >= 2:
        # Larger group — show 3-row SUVs and full-size vehicles
        providers = [
            {
                "company": "Enterprise",
                "url": f"https://www.enterprise.com/en/reserve.html?location={dest_encoded}",
                "cars": [
                    ("Full-size SUV (Chevrolet Suburban or similar)", 112),
                    ("Large SUV (Ford Expedition or similar)", 105),
                    ("Minivan (Chrysler Pacifica or similar)", 85),
                    ("Standard SUV (Chevrolet Traverse or similar)", 78),
                ],
            },
            {
                "company": "Hertz",
                "url": f"https://www.hertz.com/rentacar/reservation/?searchType=L&pickUpLocation={dest_encoded}",
                "cars": [
                    ("Full-size SUV (Chevrolet Tahoe or similar)", 115),
                    ("Large SUV (GMC Yukon XL or similar)", 120),
                    ("Minivan (Toyota Sienna or similar)", 82),
                    ("Standard SUV (Ford Explorer or similar)", 75),
                ],
            },
            {
                "company": "Budget",
                "url": f"https://www.budget.com/en/reserve?pickUpLocation={dest_encoded}",
                "cars": [
                    ("Full-size SUV (Chevrolet Suburban or similar)", 108),
                    ("Large SUV (Ford Expedition or similar)", 99),
                    ("Minivan (Dodge Grand Caravan or similar)", 78),
                    ("Standard SUV (Hyundai Palisade or similar)", 72),
                ],
            },
        ]
    else:
        # Solo/couple — show compact and sporty vehicles (2-4 seats)
        providers = [
            {
                "company": "Enterprise",
                "url": f"https://www.enterprise.com/en/reserve.html?location={dest_encoded}",
                "cars": [
                    ("Economy (Nissan Versa or similar)", 35),
                    ("Compact (Toyota Corolla or similar)", 42),
                    ("Sedan (Honda Accord or similar)", 52),
                    ("Convertible (Ford Mustang or similar)", 72),
                ],
            },
            {
                "company": "Hertz",
                "url": f"https://www.hertz.com/rentacar/reservation/?searchType=L&pickUpLocation={dest_encoded}",
                "cars": [
                    ("Economy (Chevrolet Spark or similar)", 38),
                    ("Compact (Hyundai Elantra or similar)", 45),
                    ("Sedan (Hyundai Sonata or similar)", 55),
                    ("Convertible (Chevrolet Camaro or similar)", 78),
                ],
            },
            {
                "company": "Budget",
                "url": f"https://www.budget.com/en/reserve?pickUpLocation={dest_encoded}",
                "cars": [
                    ("Economy (Kia Rio or similar)", 32),
                    ("Compact (Nissan Sentra or similar)", 40),
                    ("Sedan (Nissan Altima or similar)", 48),
                    ("Convertible (Ford Mustang or similar)", 70),
                ],
            },
        ]

    results: list[RentalCarOption] = []
    for provider in providers:
        for car_type, ppd in provider["cars"]:
            results.append(
                RentalCarOption(
                    company=provider["company"],
                    car_type=car_type,
                    price_per_day=float(ppd),
                    total_price=float(ppd * num_days),
                    booking_url=provider["url"],
                )
            )

    results.sort(key=lambda c: c.total_price)
    return results


def _count_days(start: str, end: str) -> int:
    try:
        d_start = dt_date.fromisoformat(start)
        d_end = dt_date.fromisoformat(end)
        return (d_end - d_start).days
    except (ValueError, TypeError):
        return 1
