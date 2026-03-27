"""Flight search tool using SerpAPI Google Flights engine."""

from __future__ import annotations

import logging
import urllib.parse

from serpapi import GoogleSearch

from config import SERPAPI_KEY
from models.schemas import FlightOption

# Major cities → IATA airport codes (expandable)
CITY_TO_IATA: dict[str, str] = {
    "new york": "JFK",
    "nyc": "JFK",
    "los angeles": "LAX",
    "la": "LAX",
    "chicago": "ORD",
    "houston": "IAH",
    "phoenix": "PHX",
    "philadelphia": "PHL",
    "san antonio": "SAT",
    "san diego": "SAN",
    "dallas": "DFW",
    "austin": "AUS",
    "san francisco": "SFO",
    "seattle": "SEA",
    "denver": "DEN",
    "boston": "BOS",
    "nashville": "BNA",
    "washington": "DCA",
    "washington dc": "DCA",
    "dc": "DCA",
    "atlanta": "ATL",
    "miami": "MIA",
    "orlando": "MCO",
    "las vegas": "LAS",
    "portland": "PDX",
    "detroit": "DTW",
    "minneapolis": "MSP",
    "tampa": "TPA",
    "charlotte": "CLT",
    "salt lake city": "SLC",
    "honolulu": "HNL",
    "anchorage": "ANC",
    "london": "LHR",
    "paris": "CDG",
    "tokyo": "NRT",
    "rome": "FCO",
    "barcelona": "BCN",
    "amsterdam": "AMS",
    "berlin": "BER",
    "madrid": "MAD",
    "lisbon": "LIS",
    "dublin": "DUB",
    "sydney": "SYD",
    "toronto": "YYZ",
    "vancouver": "YVR",
    "cancun": "CUN",
    "mexico city": "MEX",
    "san juan": "SJU",
    "maui": "OGG",
    "kona": "KOA",
    "fort lauderdale": "FLL",
    "new orleans": "MSY",
    "pittsburgh": "PIT",
    "st louis": "STL",
    "kansas city": "MCI",
    "raleigh": "RDU",
    "indianapolis": "IND",
    "milwaukee": "MKE",
    "richmond": "RIC",
    "savannah": "SAV",
    "charleston": "CHS",
}


def _parse_distance_miles(distance_str: str) -> float:
    """Extract numeric miles from a distance string like '27 mi'."""
    try:
        return float(distance_str.replace("mi", "").strip().replace(",", ""))
    except (ValueError, AttributeError):
        return float("inf")


# Keywords that indicate a train station rather than an airport
_STATION_KEYWORDS = (
    "station", "hbf", "hauptbahnhof", "gare", "bahnhof",
    "centraal", "central", "termini", "estación", "estacao",
)


def _is_train_station(name: str) -> bool:
    """Return True if the entry name looks like a train station, not an airport."""
    lower = name.lower()
    # Quick check: if 'airport' appears it's definitely an airport
    if "airport" in lower:
        return False
    return any(kw in lower for kw in _STATION_KEYWORDS)


def _resolve_via_autocomplete(query: str) -> str | None:
    """Use SerpAPI Google Flights Autocomplete to resolve a city to its closest IATA airport.

    Filters out train-station entries (e.g. ZWS Stuttgart Central Station)
    and picks the closest actual airport by distance.
    """
    if not SERPAPI_KEY:
        return None
    try:
        params = {
            "engine": "google_flights_autocomplete",
            "q": query,
            "hl": "en",
            "gl": "us",
            "api_key": SERPAPI_KEY,
        }
        results = GoogleSearch(params).get_dict()
        for suggestion in results.get("suggestions", []):
            # Filter to real airports only (exclude train stations)
            airports = [
                a for a in suggestion.get("airports", [])
                if not _is_train_station(a.get("name", ""))
            ]
            if airports:
                closest = min(airports, key=lambda a: _parse_distance_miles(a.get("distance", "")))
                return closest["id"]
    except Exception as exc:
        logging.warning("Flights autocomplete lookup failed for %r: %s", query, exc)
    return None


def resolve_airport_code(city: str) -> str:
    """Resolve a city name to an IATA airport code.

    Strategy:
      1. Exact match in the hardcoded CITY_TO_IATA dictionary (fast, no API call).
      2. SerpAPI Google Flights Autocomplete API (handles any city worldwide).
      3. If the raw input is already a 3-letter IATA code, return it as-is.
    """
    normalized = city.lower().strip()
    # Remove common suffixes
    for suffix in [", usa", ", us", ", united states", " usa", " us"]:
        normalized = normalized.replace(suffix, "")
    # Remove state abbreviations like ", TX", ", CA"
    parts = normalized.split(",")
    city_name = parts[0].strip()

    # 1. Fast exact match
    if city_name in CITY_TO_IATA:
        return CITY_TO_IATA[city_name]

    # 2. SerpAPI Flights Autocomplete lookup
    #    Try city name alone first (API works poorly with state abbreviations),
    #    then fall back to the full normalized string.
    api_code = _resolve_via_autocomplete(city_name) or _resolve_via_autocomplete(normalized)
    if api_code:
        return api_code

    # 3. Input might already be a valid IATA code (e.g. "TRI", "HHH")
    raw = city.strip()
    if len(raw) == 3 and raw.isalpha():
        return raw.upper()

    logging.warning("Could not resolve airport code for %r — using first 3 chars", city)
    return city_name[:3].upper()


def _build_google_flights_url(
    departure_id: str, arrival_id: str, outbound_date: str, return_date: str | None
) -> str:
    """Build a Google Flights search URL for the user to book manually."""
    params = {
        "hl": "en",
        "gl": "us",
        "curr": "USD",
    }
    base = "https://www.google.com/travel/flights"
    dep = urllib.parse.quote(departure_id)
    arr = urllib.parse.quote(arrival_id)
    date_out = urllib.parse.quote(outbound_date)
    url = f"{base}?q=Flights+from+{dep}+to+{arr}+on+{date_out}"
    if return_date:
        url += f"+returning+{urllib.parse.quote(return_date)}"
    return url


def search_flights(
    departure_city: str,
    destination_city: str,
    outbound_date: str,
    return_date: str,
) -> list[FlightOption]:
    """Search for flights using SerpAPI Google Flights engine.

    Returns a list of FlightOption sorted by price.
    """
    if not SERPAPI_KEY:
        return _mock_flights(departure_city, destination_city, outbound_date, return_date)

    departure_id = resolve_airport_code(departure_city)
    arrival_id = resolve_airport_code(destination_city)

    params = {
        "engine": "google_flights",
        "departure_id": departure_id,
        "arrival_id": arrival_id,
        "outbound_date": outbound_date,
        "return_date": return_date,
        "currency": "USD",
        "hl": "en",
        "gl": "us",
        "type": "1",  # Round trip
        "api_key": SERPAPI_KEY,
    }

    search = GoogleSearch(params)
    results = search.get_dict()

    # If the API returned an error, fall back to mock data
    if "error" in results:
        logging.warning(f"SerpAPI flight search error: {results['error']}. Using mock data.")
        return _mock_flights(departure_city, destination_city, outbound_date, return_date)

    flights: list[FlightOption] = []
    # Use the encoded Google Flights URL from search metadata — it opens
    # Google Flights pre-filled with the exact route/dates so the user sees
    # the specific results and can select the flight to book.
    google_flights_url = (
        results.get("search_metadata", {})
        .get("google_flights_url", "")
    )
    fallback_url = google_flights_url or _build_google_flights_url(
        departure_id, arrival_id, outbound_date, return_date
    )

    for section in ("best_flights", "other_flights"):
        for group in results.get(section, []):
            legs = group.get("flights", [])
            if not legs:
                continue

            first_leg = legs[0]
            last_leg = legs[-1]
            flight_nums = ", ".join(f.get("flight_number", "") for f in legs)
            airline_names = ", ".join(dict.fromkeys(f.get("airline", "") for f in legs))

            booking_url = fallback_url

            flights.append(
                FlightOption(
                    airline=airline_names,
                    flight_numbers=flight_nums,
                    departure_time=first_leg.get("departure_airport", {}).get("time", ""),
                    arrival_time=last_leg.get("arrival_airport", {}).get("time", ""),
                    departure_airport=first_leg.get("departure_airport", {}).get("id", departure_id),
                    arrival_airport=last_leg.get("arrival_airport", {}).get("id", arrival_id),
                    price=float(group.get("price", 0)),
                    duration_minutes=group.get("total_duration", 0),
                    stops=len(group.get("layovers", [])),
                    booking_url=booking_url,
                )
            )

    flights.sort(key=lambda f: f.price if f.price > 0 else float("inf"))
    return flights[:10]


# Approximate latitude/longitude for IATA airport codes used to estimate
# flight distance.  Only needs to be "close enough" for mock data.
_AIRPORT_COORDS: dict[str, tuple[float, float]] = {
    # North America
    "JFK": (40.64, -73.78), "LAX": (33.94, -118.41), "ORD": (41.97, -87.91),
    "ATL": (33.64, -84.43), "DFW": (32.90, -97.04), "DEN": (39.86, -104.67),
    "SFO": (37.62, -122.38), "SEA": (47.45, -122.31), "MIA": (25.80, -80.29),
    "BOS": (42.37, -71.02), "IAH": (29.98, -95.34), "PHX": (33.44, -112.01),
    "MSP": (44.88, -93.22), "DTW": (42.21, -83.35), "CLT": (35.21, -80.94),
    "MCO": (28.43, -81.31), "BNA": (36.12, -86.68), "AUS": (30.19, -97.67),
    "TPA": (27.98, -82.53), "SLC": (40.79, -111.98), "DCA": (38.85, -77.04),
    "LAS": (36.08, -115.15), "PDX": (45.59, -122.60), "PHL": (39.87, -75.24),
    "SAN": (32.73, -117.19), "SAT": (29.53, -98.47), "RDU": (35.88, -78.79),
    "IND": (39.72, -86.29), "MCI": (39.30, -94.71), "PIT": (40.50, -80.23),
    "STL": (38.75, -90.37), "MKE": (42.95, -87.90), "RIC": (37.51, -77.32),
    "CHS": (32.90, -80.04), "SAV": (32.13, -81.20), "MSY": (29.99, -90.26),
    "HNL": (21.32, -157.92), "ANC": (61.17, -150.00), "FLL": (26.07, -80.15),
    "SJU": (18.44, -66.00), "OGG": (20.90, -156.43), "KOA": (19.74, -156.05),
    "TRI": (36.48, -82.41), "HHH": (32.22, -80.70), "AVL": (35.44, -82.54),
    "MYR": (33.68, -78.93),
    # Europe
    "LHR": (51.47, -0.46), "CDG": (49.01, 2.55), "AMS": (52.31, 4.76),
    "FRA": (50.03, 8.57), "MUC": (48.35, 11.79), "FCO": (41.80, 12.25),
    "MAD": (40.47, -3.56), "BCN": (41.30, 2.08), "LIS": (38.77, -9.13),
    "DUB": (53.42, -6.27), "BER": (52.36, 13.51), "STR": (48.69, 9.22),
    "ZRH": (47.46, 8.55), "VIE": (48.11, 16.57), "CPH": (55.62, 12.66),
    "OSL": (60.19, 11.10), "ARN": (59.65, 17.94), "HEL": (60.32, 24.97),
    # Asia / Oceania
    "NRT": (35.76, 140.39), "HND": (35.55, 139.78), "ICN": (37.46, 126.44),
    "PEK": (40.08, 116.58), "SIN": (1.35, 103.99), "BKK": (13.69, 100.75),
    "SYD": (-33.95, 151.18), "DEL": (28.56, 77.10), "DXB": (25.25, 55.36),
    # Canada / Latin America
    "YYZ": (43.68, -79.63), "YVR": (49.19, -123.18), "CUN": (21.04, -86.87),
    "MEX": (19.44, -99.07), "GRU": (-23.43, -46.47), "EZE": (-34.82, -58.54),
    "BOG": (4.70, -74.15), "SCL": (-33.39, -70.79), "LIM": (-12.02, -77.11),
}


def _estimate_flight_minutes(dep_code: str, arr_code: str) -> int:
    """Estimate nonstop flight time in minutes based on great-circle distance."""
    import math
    c1 = _AIRPORT_COORDS.get(dep_code)
    c2 = _AIRPORT_COORDS.get(arr_code)
    if not c1 or not c2:
        # Unknown airports — default to 300 min (5 h) domestic-ish guess
        return 300
    lat1, lon1 = math.radians(c1[0]), math.radians(c1[1])
    lat2, lon2 = math.radians(c2[0]), math.radians(c2[1])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    dist_miles = 3959 * 2 * math.asin(math.sqrt(a))
    # Average cruise speed ~530 mph + 30 min for taxi/climb/descent
    return int(dist_miles / 530 * 60) + 30


def _mock_flights(
    departure_city: str, destination_city: str, outbound_date: str, return_date: str
) -> list[FlightOption]:
    """Return mock flight data when SerpAPI key is not available or returns no results."""
    dep = resolve_airport_code(departure_city)
    arr = resolve_airport_code(destination_city)
    base_url = _build_google_flights_url(dep, arr, outbound_date, return_date)

    base_dur = _estimate_flight_minutes(dep, arr)
    is_international = base_dur > 360  # > 6 hours suggests international

    # Build mock entries whose prices / durations scale with distance
    # price_mult and dur_mult vary per entry to simulate different options
    mock_data = [
        ("United Airlines",    "UA 1234", 1.00, 1.00, 0),
        ("Delta Air Lines",   "DL 5678", 1.08, 0.95, 0),
        ("American Airlines", "AA 9012", 0.90, 1.15, 1),
        ("Lufthansa",         "LH 3456", 1.15, 1.00, 1) if is_international else
        ("Southwest Airlines","WN 3456", 0.85, 1.10, 0),
        ("British Airways",   "BA 7890", 1.20, 1.05, 1) if is_international else
        ("JetBlue Airways",   "B6 7890", 0.97, 1.00, 1),
    ]

    # Scale base price with distance (domestic ~$300, transatlantic ~$800+)
    base_price = max(200, min(1800, base_dur * 1.1))

    flights = []
    for airline, flight_num, price_mult, dur_mult, stops in mock_data:
        duration = int(base_dur * dur_mult)
        if stops > 0:
            duration += 90  # layover time
        # Compute a rough arrival time
        dep_hour = 8
        arr_hour = dep_hour + duration // 60
        arr_min = duration % 60
        flights.append(
            FlightOption(
                airline=airline,
                flight_numbers=flight_num,
                departure_time=f"{outbound_date} {dep_hour:02d}:00",
                arrival_time=f"{outbound_date} {arr_hour:02d}:{arr_min:02d}",
                departure_airport=dep,
                arrival_airport=arr,
                price=round(base_price * price_mult, 2),
                duration_minutes=duration,
                stops=stops,
                booking_url=base_url,
            )
        )
    return flights
