"""Trip Planner — Streamlit App

A multi-agent trip planning assistant that searches for flights, lodging,
rental cars, and restaurants, then synthesizes results with booking links.
No automatic bookings are made.
"""

import sys
from datetime import date, timedelta
from pathlib import Path

import streamlit as st

# Ensure project root is on sys.path so imports work when run via `streamlit run app.py`
sys.path.insert(0, str(Path(__file__).resolve().parent))

from agents.orchestrator import run_trip_planner

# ─── Page config ───────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Trip Planner",
    page_icon="✈️",
    layout="wide",
)

# ─── Custom CSS ────────────────────────────────────────────────────────────────

st.markdown(
    """
    <style>
    .block-container { max-width: 1100px; }
    .stMetric { background: #f0f2f6; border-radius: 8px; padding: 12px; }
    a.booking-link {
        display: inline-block;
        padding: 6px 16px;
        border-radius: 6px;
        background: #FF4B4B;
        color: white !important;
        text-decoration: none;
        font-weight: 600;
        font-size: 0.85rem;
    }
    a.booking-link:hover { background: #e03e3e; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ─── Header ────────────────────────────────────────────────────────────────────

st.title("✈️ Trip Planner")
st.markdown("Plan your perfect trip — flights, lodging, car rentals, and dining — all in one place.")

# ─── Check for API keys ───────────────────────────────────────────────────────

def _check_env():
    import os
    from dotenv import load_dotenv
    load_dotenv()
    missing = []
    if not os.getenv("OPENAI_API_KEY"):
        missing.append("OPENAI_API_KEY")
    notices = []
    if not os.getenv("SERPAPI_KEY"):
        notices.append("SERPAPI_KEY not set — flight & hotel results will use demo data.")
    if not os.getenv("GOOGLE_PLACES_API_KEY"):
        notices.append("GOOGLE_PLACES_API_KEY not set — restaurant results will use demo data.")
    return missing, notices

missing_keys, api_notices = _check_env()

if missing_keys:
    st.error(f"⚠️ Missing required API key(s): **{', '.join(missing_keys)}**. "
             "Please add them to a `.env` file in the project root. See `.env.example`.")
    st.stop()

if api_notices:
    with st.expander("ℹ️ API Key Notices", expanded=False):
        for notice in api_notices:
            st.info(notice)

# ─── Input Form ────────────────────────────────────────────────────────────────

with st.form("trip_form"):
    st.subheader("📋 Tell us about your trip")

    col1, col2 = st.columns(2)
    with col1:
        destination = st.text_input(
            "🌍 Where would you like to go?",
            placeholder="e.g. Austin, TX",
        )
    with col2:
        departure_city = st.text_input(
            "🏠 Where are you departing from?",
            placeholder="e.g. New York, NY",
        )

    col3, col4 = st.columns(2)
    with col3:
        start_date = st.date_input(
            "📅 Trip start date",
            value=date.today() + timedelta(days=30),
            min_value=date.today(),
        )
    with col4:
        end_date = st.date_input(
            "📅 Trip end date",
            value=date.today() + timedelta(days=37),
            min_value=date.today() + timedelta(days=1),
        )

    col5, col6 = st.columns(2)
    with col5:
        lodging_type = st.radio(
            "🏨 Where would you like to stay?",
            options=["Hotel", "Rental House"],
            horizontal=True,
        )
    with col6:
        bedrooms = st.number_input(
            "🛏️ How many bedrooms do you need?",
            min_value=1,
            max_value=10,
            value=1,
            step=1,
            help="Helps find suitably-sized lodging for your group",
        )

    submitted = st.form_submit_button("🚀 Plan My Trip", use_container_width=True)

# ─── Validation & Execution ───────────────────────────────────────────────────

if submitted:
    # Validate inputs
    errors = []
    if not destination.strip():
        errors.append("Please enter a destination.")
    if not departure_city.strip():
        errors.append("Please enter a departure city.")
    if end_date <= start_date:
        errors.append("End date must be after start date.")

    if errors:
        for e in errors:
            st.error(e)
    else:
        lodging_key = "hotel" if lodging_type == "Hotel" else "rental"
        start_str = start_date.isoformat()
        end_str = end_date.isoformat()

        with st.spinner("🔍 Our agents are searching for the best options…"):
            st.info("⏳ Searching flights, lodging, rental cars, and restaurants in parallel…")
            try:
                trip_plan = run_trip_planner(
                    destination=destination.strip(),
                    departure_city=departure_city.strip(),
                    start_date=start_str,
                    end_date=end_str,
                    lodging_type=lodging_key,
                    bedrooms=bedrooms,
                )
                st.session_state["trip_plan"] = trip_plan
                st.session_state["trip_inputs"] = {
                    "destination": destination.strip(),
                    "departure_city": departure_city.strip(),
                    "start_date": start_str,
                    "end_date": end_str,
                    "lodging_type": lodging_key,
                    "bedrooms": bedrooms,
                }
            except Exception as exc:
                st.error(f"An error occurred while planning your trip: {exc}")
                st.stop()

# ─── Display Results ───────────────────────────────────────────────────────────

if "trip_plan" in st.session_state:
    plan = st.session_state["trip_plan"]
    inputs = st.session_state.get("trip_inputs", {})

    st.divider()
    st.header(f"🗺️ Trip Plan: {inputs.get('departure_city', '')} → {inputs.get('destination', '')}")
    st.caption(f"{inputs.get('start_date', '')} to {inputs.get('end_date', '')}")

    # ── Cost Summary ───────────────────────────────────────────────────────────
    cost = plan.get("cost_breakdown", {})
    total = plan.get("estimated_total_cost", 0)

    st.subheader("💰 Estimated Trip Cost")
    mcol1, mcol2, mcol3, mcol4, mcol5 = st.columns(5)
    mcol1.metric("✈️ Flights", f"${cost.get('flights', 0):,.0f}")
    mcol2.metric("🏨 Lodging", f"${cost.get('lodging', 0):,.0f}")
    mcol3.metric("🚗 Rental Car", f"${cost.get('rental_car', 0):,.0f}")
    mcol4.metric("🍽️ Dining (est.)", f"${cost.get('dining_estimate', 0):,.0f}")
    mcol5.metric("💵 Total Estimate", f"${total:,.0f}")

    st.divider()

    # ── Tabs ───────────────────────────────────────────────────────────────────
    tab_flights, tab_lodging, tab_cars, tab_dining = st.tabs(
        ["✈️ Flights", "🏨 Lodging", "🚗 Rental Cars", "🍽️ Restaurants"]
    )

    # ── Flights Tab ────────────────────────────────────────────────────────────
    with tab_flights:
        flights = plan.get("flights", [])
        if not flights:
            st.warning("No flight results found. Try different cities or dates.")
        else:
            st.markdown(f"**{len(flights)} flight options found** (sorted by price)")
            for i, f in enumerate(flights):
                with st.container():
                    fc1, fc2, fc3, fc4 = st.columns([2, 2, 1, 1])
                    with fc1:
                        st.markdown(f"**{f.get('airline', 'Unknown')}**")
                        st.caption(f.get("flight_numbers", ""))
                    with fc2:
                        dep_time = f.get("departure_time", "")
                        arr_time = f.get("arrival_time", "")
                        dep_apt = f.get("departure_airport", "")
                        arr_apt = f.get("arrival_airport", "")
                        st.markdown(f"🛫 {dep_time} ({dep_apt})")
                        st.markdown(f"🛬 {arr_time} ({arr_apt})")
                    with fc3:
                        duration = f.get("duration_minutes", 0)
                        hours, mins = divmod(duration, 60)
                        stops = f.get("stops", 0)
                        stop_text = "Nonstop" if stops == 0 else f"{stops} stop{'s' if stops > 1 else ''}"
                        st.markdown(f"⏱️ {hours}h {mins}m")
                        st.caption(stop_text)
                    with fc4:
                        price = f.get("price", 0)
                        st.markdown(f"### ${price:,.0f}")
                        url = f.get("booking_url", "")
                        if url:
                            st.markdown(
                                f'<a class="booking-link" href="{url}" target="_blank" rel="noopener noreferrer">View & Book</a>',
                                unsafe_allow_html=True,
                            )
                    st.divider()

    # ── Lodging Tab ────────────────────────────────────────────────────────────
    with tab_lodging:
        lodging = plan.get("lodging", [])
        if not lodging:
            st.warning("No lodging results found.")
        else:
            lodging_label = "Hotels" if inputs.get("lodging_type") == "hotel" else "Rental Properties"
            st.markdown(f"**{len(lodging)} {lodging_label} found**")
            for l in lodging:
                with st.container():
                    lc1, lc2, lc3 = st.columns([3, 1, 1])
                    with lc1:
                        st.markdown(f"**{l.get('name', 'Unknown')}**")
                        address = l.get("address", "")
                        if address:
                            st.caption(f"📍 {address}")
                        # Show amenities or property details
                        amenities = l.get("amenities", [])
                        if amenities:
                            st.caption(f"✨ {', '.join(amenities)}")
                        prop_type = l.get("property_type", "")
                        bedrooms = l.get("bedrooms")
                        platform = l.get("platform", "")
                        if prop_type:
                            detail = f"🏠 {prop_type.title()}"
                            if bedrooms:
                                detail += f" · {bedrooms} BR"
                            if platform:
                                detail += f" · {platform}"
                            st.caption(detail)
                    with lc2:
                        rating = l.get("rating", 0)
                        if rating:
                            st.markdown(f"⭐ **{rating:.1f}**")
                        ppn = l.get("price_per_night", 0)
                        if ppn:
                            st.caption(f"${ppn:,.0f}/night")
                    with lc3:
                        total = l.get("total_price", 0)
                        st.markdown(f"### ${total:,.0f}")
                        st.caption("total")
                        url = l.get("booking_url", l.get("listing_url", ""))
                        if url:
                            st.markdown(
                                f'<a class="booking-link" href="{url}" target="_blank" rel="noopener noreferrer">View & Book</a>',
                                unsafe_allow_html=True,
                            )
                    st.divider()

    # ── Rental Cars Tab ────────────────────────────────────────────────────────
    with tab_cars:
        cars = plan.get("rental_cars", [])
        if not cars:
            st.warning("No rental car results found.")
        else:
            st.markdown(f"**{len(cars)} rental car options found** (sorted by price)")
            for c in cars:
                with st.container():
                    cc1, cc2, cc3 = st.columns([3, 1, 1])
                    with cc1:
                        st.markdown(f"**{c.get('company', 'Unknown')}**")
                        st.caption(c.get("car_type", ""))
                    with cc2:
                        ppd = c.get("price_per_day", 0)
                        st.markdown(f"${ppd:,.0f}/day")
                    with cc3:
                        total = c.get("total_price", 0)
                        st.markdown(f"### ${total:,.0f}")
                        st.caption("total")
                        url = c.get("booking_url", "")
                        if url:
                            st.markdown(
                                f'<a class="booking-link" href="{url}" target="_blank" rel="noopener noreferrer">Reserve</a>',
                                unsafe_allow_html=True,
                            )
                    st.divider()

    # ── Restaurants Tab ────────────────────────────────────────────────────────
    with tab_dining:
        restaurants = plan.get("restaurants", [])
        if not restaurants:
            st.warning("No restaurant results found with 4+ star ratings.")
        else:
            st.markdown(f"**{len(restaurants)} highly-rated restaurants found** (4-5 ⭐ only)")
            for r in restaurants:
                with st.container():
                    rc1, rc2, rc3 = st.columns([3, 1, 1])
                    with rc1:
                        st.markdown(f"**{r.get('name', 'Unknown')}**")
                        cuisine = r.get("cuisine", "")
                        price_level = r.get("price_level", "")
                        detail = ""
                        if cuisine:
                            detail += f"🍴 {cuisine}"
                        if price_level:
                            detail += f"  ·  {price_level}"
                        if detail:
                            st.caption(detail)
                        address = r.get("address", "")
                        if address:
                            st.caption(f"📍 {address}")
                    with rc2:
                        rating = r.get("rating", 0)
                        reviews = r.get("review_count", 0)
                        st.markdown(f"⭐ **{rating:.1f}**")
                        if reviews:
                            st.caption(f"{reviews:,} reviews")
                    with rc3:
                        url = r.get("maps_url", "")
                        if url:
                            st.markdown(
                                f'<a class="booking-link" href="{url}" target="_blank" rel="noopener noreferrer">View on Maps</a>',
                                unsafe_allow_html=True,
                            )
                    st.divider()

    # ── Disclaimer ─────────────────────────────────────────────────────────────
    st.caption(
        "ℹ️ This tool gathers information only — no bookings are made automatically. "
        "Click the links above to view details and book on the provider's website. "
        "Prices are estimates and may vary."
    )
