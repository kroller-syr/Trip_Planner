"""Quick validation that all API keys are present and tools work with real APIs."""

import os
import sys
from dotenv import load_dotenv

load_dotenv()

def check_keys():
    keys = ["OPENAI_API_KEY", "SERPAPI_KEY", "GOOGLE_PLACES_API_KEY"]
    all_ok = True
    for k in keys:
        v = os.getenv(k, "")
        if v:
            print(f"  [OK] {k} is set ({len(v)} chars)")
        else:
            print(f"  [MISSING] {k}")
            all_ok = False
    return all_ok

def test_flights():
    from tools.flight_tools import search_flights
    results = search_flights("New York, NY", "Austin, TX", "2026-05-01", "2026-05-08")
    print(f"  Flights returned: {len(results)}")
    if results:
        f = results[0]
        print(f"  Top result: {f.airline} | ${f.price:.0f} | {f.duration_minutes}min | {f.stops} stops")
        print(f"  Booking URL present: {bool(f.booking_url)}")
    return len(results) > 0

def test_hotels():
    from tools.hotel_tools import search_hotels
    results = search_hotels("Austin, TX", "2026-05-01", "2026-05-08", bedrooms=2)
    print(f"  Hotels returned: {len(results)}")
    if results:
        h = results[0]
        print(f"  Top result: {h.name} | {h.rating} stars | ${h.price_per_night:.0f}/night")
        print(f"  Booking URL present: {bool(h.booking_url)}")
    return len(results) > 0

def test_rentals():
    from tools.rental_tools import search_rentals
    # Test with 2 bedrooms — should filter out 1BR listings
    results = search_rentals("Austin, TX", "2026-05-01", "2026-05-08", bedrooms=2)
    print(f"  Rentals returned: {len(results)}")
    all_match = True
    if results:
        r = results[0]
        print(f"  Top result: {r.name} | {r.platform} | ${r.price_per_night:.0f}/night | {r.bedrooms}BR")
        for rental in results:
            if rental.bedrooms < 2:
                print(f"  [FAIL] Rental '{rental.name}' has only {rental.bedrooms}BR")
                all_match = False
    return len(results) > 0 and all_match

def test_cars():
    from tools.car_tools import search_rental_cars
    # Test with bedrooms=2 — should return SUVs/vans, not economy cars
    results = search_rental_cars("Austin, TX", "2026-05-01", "2026-05-08", bedrooms=2)
    print(f"  Cars returned: {len(results)}")
    if results:
        c = results[0]
        print(f"  Top result: {c.company} | {c.car_type} | ${c.total_price:.0f} total")
    return len(results) > 0

def test_restaurants():
    from tools.restaurant_tools import search_restaurants
    results = search_restaurants("Austin, TX", min_rating=4.0)
    print(f"  Restaurants returned: {len(results)}")
    if results:
        r = results[0]
        print(f"  Top result: {r.name} | {r.rating} stars | {r.review_count} reviews | {r.cuisine}")
        print(f"  Maps URL present: {bool(r.maps_url)}")
    return len(results) > 0

def test_orchestrator():
    from agents.orchestrator import run_trip_planner
    result = run_trip_planner(
        destination="Austin, TX",
        departure_city="New York, NY",
        start_date="2026-05-01",
        end_date="2026-05-08",
        lodging_type="hotel",
        bedrooms=2,
    )
    flights = result.get("flights", [])
    lodging = result.get("lodging", [])
    cars = result.get("rental_cars", [])
    restaurants = result.get("restaurants", [])
    total = result.get("estimated_total_cost", 0)
    breakdown = result.get("cost_breakdown", {})

    print(f"  Flights: {len(flights)}")
    print(f"  Lodging: {len(lodging)}")
    print(f"  Rental Cars: {len(cars)}")
    print(f"  Restaurants: {len(restaurants)}")
    print(f"  Estimated Total: ${total:,.0f}")
    print(f"  Breakdown: {breakdown}")

    return all([flights, lodging, cars, restaurants, total > 0])


if __name__ == "__main__":
    print("=" * 60)
    print("TRIP PLANNER - UNIT TESTS")
    print("=" * 60)

    passed = 0
    failed = 0

    print("\n[1/7] Checking API keys...")
    if check_keys():
        passed += 1
    else:
        failed += 1

    tests = [
        ("2/7", "Flight search (SerpAPI)", test_flights),
        ("3/7", "Hotel search (SerpAPI)", test_hotels),
        ("4/7", "Rental property search (mock)", test_rentals),
        ("5/7", "Rental car search (mock)", test_cars),
        ("6/7", "Restaurant search (Google Places)", test_restaurants),
        ("7/7", "Full orchestrator pipeline", test_orchestrator),
    ]

    for num, name, fn in tests:
        print(f"\n[{num}] Testing {name}...")
        try:
            if fn():
                print(f"  PASSED")
                passed += 1
            else:
                print(f"  FAILED (no results)")
                failed += 1
        except Exception as e:
            print(f"  FAILED with error: {e}")
            failed += 1

    print("\n" + "=" * 60)
    print(f"RESULTS: {passed} passed, {failed} failed out of {passed + failed} tests")
    print("=" * 60)
    sys.exit(0 if failed == 0 else 1)
