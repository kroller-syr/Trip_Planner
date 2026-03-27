"""Restaurant search tool using Google Places API."""

from __future__ import annotations

import urllib.parse

from config import GOOGLE_PLACES_API_KEY
from models.schemas import RestaurantOption

PRICE_LEVEL_MAP = {
    0: "Free",
    1: "$",
    2: "$$",
    3: "$$$",
    4: "$$$$",
    "PRICE_LEVEL_FREE": "Free",
    "PRICE_LEVEL_INEXPENSIVE": "$",
    "PRICE_LEVEL_MODERATE": "$$",
    "PRICE_LEVEL_EXPENSIVE": "$$$",
    "PRICE_LEVEL_VERY_EXPENSIVE": "$$$$",
}


def search_restaurants(
    destination: str,
    min_rating: float = 4.0,
) -> list[RestaurantOption]:
    """Search for restaurants at the destination with rating >= min_rating.

    Uses Google Places Text Search API. Falls back to mock data if API key is missing.
    """
    if not GOOGLE_PLACES_API_KEY:
        return _mock_restaurants(destination, min_rating)

    try:
        import googlemaps

        gmaps = googlemaps.Client(key=GOOGLE_PLACES_API_KEY)
        results = gmaps.places(
            query=f"best restaurants in {destination}",
            type="restaurant",
        )

        restaurants: list[RestaurantOption] = []
        for place in results.get("results", []):
            rating = place.get("rating", 0)
            if rating < min_rating:
                continue

            name = place.get("name", "Unknown")
            address = place.get("formatted_address", place.get("vicinity", ""))
            review_count = place.get("user_ratings_total", 0)
            price_level_raw = place.get("price_level", "")
            price_level = PRICE_LEVEL_MAP.get(price_level_raw, "")

            # Extract cuisine from types
            types = place.get("types", [])
            cuisine_types = [t.replace("_", " ").title() for t in types if t not in (
                "restaurant", "food", "point_of_interest", "establishment"
            )]
            cuisine = cuisine_types[0] if cuisine_types else "Restaurant"

            # Google Maps URL — use the data CID format for a direct link
            place_id = place.get("place_id", "")
            if place_id:
                maps_url = (
                    f"https://www.google.com/maps/search/?api=1"
                    f"&query={urllib.parse.quote(name + ' ' + destination)}"
                    f"&query_place_id={place_id}"
                )
            else:
                maps_url = f"https://www.google.com/maps/search/?api=1&query={urllib.parse.quote(name + ' ' + destination)}"

            restaurants.append(
                RestaurantOption(
                    name=name,
                    cuisine=cuisine,
                    rating=float(rating),
                    price_level=price_level,
                    address=address,
                    review_count=review_count,
                    maps_url=maps_url,
                )
            )

        restaurants.sort(key=lambda r: (-r.rating, -r.review_count))
        return restaurants[:15]

    except Exception:
        return _mock_restaurants(destination, min_rating)


def _mock_restaurants(destination: str, min_rating: float = 4.0) -> list[RestaurantOption]:
    """Return mock restaurant data when Google Places API key is not available."""
    mock_data = [
        ("The Capital Grille", "Steakhouse", 4.7, "$$$", 1250),
        ("Olive & Vine", "Mediterranean", 4.5, "$$", 890),
        ("Sakura Sushi House", "Japanese", 4.6, "$$", 720),
        ("La Trattoria", "Italian", 4.4, "$$", 960),
        ("The Spice Route", "Indian", 4.3, "$$", 540),
        ("Blue Ocean Seafood", "Seafood", 4.8, "$$$", 1100),
        ("Farm to Table Bistro", "American", 4.5, "$$", 780),
        ("El Fuego Cantina", "Mexican", 4.2, "$", 650),
        ("Golden Dragon", "Chinese", 4.1, "$", 430),
        ("Café Parisien", "French", 4.6, "$$$", 670),
    ]

    restaurants = []
    for name, cuisine, rating, price_level, reviews in mock_data:
        if rating < min_rating:
            continue
        maps_url = f"https://www.google.com/maps/search/{urllib.parse.quote(name + ' ' + destination)}"
        restaurants.append(
            RestaurantOption(
                name=f"{name} - {destination}",
                cuisine=cuisine,
                rating=rating,
                price_level=price_level,
                address=f"{destination}",
                review_count=reviews,
                maps_url=maps_url,
            )
        )

    restaurants.sort(key=lambda r: (-r.rating, -r.review_count))
    return restaurants
