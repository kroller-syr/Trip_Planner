"""Hotel search tool using SerpAPI Google Hotels engine."""

from __future__ import annotations

import urllib.parse

from serpapi import GoogleSearch

from config import SERPAPI_KEY
from models.schemas import HotelOption


def search_hotels(
    destination: str,
    check_in_date: str,
    check_out_date: str,
    bedrooms: int = 1,
) -> list[HotelOption]:
    """Search for hotels using SerpAPI Google Hotels engine.

    Returns a list of HotelOption sorted by rating.
    """
    if not SERPAPI_KEY:
        return _mock_hotels(destination, check_in_date, check_out_date)

    # Estimate adults from bedrooms (2 per bedroom) to get suitably-sized rooms
    adults = max(2, bedrooms * 2)
    query = f"hotels in {destination}"
    if bedrooms > 1:
        query = f"{bedrooms} bedroom hotel suites in {destination}"

    params = {
        "engine": "google_hotels",
        "q": query,
        "check_in_date": check_in_date,
        "check_out_date": check_out_date,
        "adults": adults,
        "currency": "USD",
        "hl": "en",
        "gl": "us",
        "api_key": SERPAPI_KEY,
    }

    search = GoogleSearch(params)
    results = search.get_dict()

    # If the API returned an error, fall back to mock data
    if "error" in results:
        import logging
        logging.warning(f"SerpAPI hotel search error: {results['error']}. Using mock data.")
        return _mock_hotels(destination, check_in_date, check_out_date)

    hotels: list[HotelOption] = []
    num_nights = max(1, _count_nights(check_in_date, check_out_date))

    for prop in results.get("properties", []):
        name = prop.get("name", "Unknown Hotel")
        rating = prop.get("overall_rating", 0.0)

        # Extract price
        rate_info = prop.get("rate_per_night", {})
        price_str = rate_info.get("lowest", rate_info.get("extracted_lowest", "0"))
        if isinstance(price_str, str):
            price_per_night = float(price_str.replace("$", "").replace(",", "") or 0)
        else:
            price_per_night = float(price_str or 0)

        total = prop.get("total_rate", {}).get("extracted_lowest", price_per_night * num_nights)

        # Use the direct hotel link from SerpAPI (hotel website or Google
        # tracking redirect).  Fall back to a name-specific Google search so
        # the user lands on the exact property, not a generic results page.
        hotel_link = prop.get("link", "")
        if not hotel_link:
            name_q = urllib.parse.quote(f"{name} {destination}")
            hotel_link = f"https://www.google.com/travel/hotels?q={name_q}"
        booking_url = hotel_link

        amenities = [a for a in prop.get("amenities", []) if isinstance(a, str)][:6]

        hotels.append(
            HotelOption(
                name=name,
                rating=float(rating or 0),
                price_per_night=price_per_night,
                total_price=float(total or 0),
                address=prop.get("address", ""),
                amenities=amenities,
                booking_url=booking_url,
            )
        )

    hotels.sort(key=lambda h: h.rating, reverse=True)
    return hotels[:10]


def _count_nights(check_in: str, check_out: str) -> int:
    from datetime import date as dt_date

    try:
        d_in = dt_date.fromisoformat(check_in)
        d_out = dt_date.fromisoformat(check_out)
        return (d_out - d_in).days
    except (ValueError, TypeError):
        return 1


def _mock_hotels(destination: str, check_in_date: str, check_out_date: str) -> list[HotelOption]:
    """Return mock hotel data when SerpAPI key is not available."""
    num_nights = max(1, _count_nights(check_in_date, check_out_date))
    q_encoded = urllib.parse.quote(f"hotels in {destination}")
    base_url = f"https://www.google.com/travel/hotels?q={q_encoded}"

    mock_data = [
        ("The Grand Hotel", 4.7, 189, ["Free WiFi", "Pool", "Gym", "Breakfast"]),
        ("Comfort Suites Downtown", 4.3, 129, ["Free WiFi", "Breakfast", "Parking"]),
        ("Hilton Garden Inn", 4.5, 159, ["Free WiFi", "Pool", "Restaurant", "Gym"]),
        ("Holiday Inn Express", 4.1, 109, ["Free WiFi", "Breakfast", "Parking"]),
        ("Marriott Courtyard", 4.4, 169, ["Free WiFi", "Pool", "Gym", "Bar"]),
    ]

    hotels = []
    for name, rating, ppn, amenities in mock_data:
        hotels.append(
            HotelOption(
                name=f"{name} - {destination}",
                rating=rating,
                price_per_night=float(ppn),
                total_price=float(ppn * num_nights),
                address=f"123 Main St, {destination}",
                amenities=amenities,
                booking_url=base_url,
            )
        )
    return hotels
