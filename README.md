# ✈️ Trip Planner

A multi-agent trip planning application built with **Streamlit**, **LangGraph**, and real-world travel APIs. Enter a destination and departure city, select your dates and lodging preferences, and get organized flight, lodging, rental car, and restaurant options — all in one place.

> **Note:** The app gathers and displays travel options with direct booking links. It does **not** make any bookings automatically.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-1.30%2B-red)
![LangGraph](https://img.shields.io/badge/LangGraph-0.2%2B-green)

---

## Features

- **Parallel multi-agent architecture** — Four specialized agents (flights, lodging, rental cars, restaurants) run simultaneously via a LangGraph state graph
- **Real API integrations** — SerpAPI for Google Flights & Hotels, Google Places for restaurants
- **Smart airport resolution** — Resolves any city worldwide to the correct IATA airport code using the Google Flights Autocomplete API, with train station filtering for European cities
- **Distance-aware mock data** — When APIs return no results, mock flights scale duration and price based on great-circle distance between airports
- **Bedroom-aware results** — Bedroom count influences lodging search and rental car vehicle type (1 BR → sedans, 2+ BR → SUVs/minivans)
- **Direct booking links** — Every result includes a link to Google Flights, the hotel booking platform, Google Maps, or the car rental site
- **Cost summary** — Estimated total trip cost with per-category breakdown
- **Graceful fallbacks** — All tools fall back to realistic mock data when API keys are missing or API calls fail

---

## Architecture

```
START → dispatcher
        ├→ flight_agent ──────┐
        ├→ lodging_agent ─────┤
        ├→ rental_car_agent ──┼→ synthesizer → END
        └→ dining_agent ──────┘
```

| Component | Description |
|-----------|-------------|
| `app.py` | Streamlit UI — input form, results tabs, cost metrics |
| `agents/orchestrator.py` | LangGraph `StateGraph` with parallel fan-out / fan-in |
| `agents/*_agent.py` | Individual agent nodes that call their respective tools |
| `tools/flight_tools.py` | SerpAPI Google Flights + autocomplete airport resolution |
| `tools/hotel_tools.py` | SerpAPI Google Hotels search |
| `tools/rental_tools.py` | Mock Airbnb/VRBO rental property search |
| `tools/car_tools.py` | Mock rental car search (Enterprise, Hertz, Budget) |
| `tools/restaurant_tools.py` | Google Places API restaurant search |
| `models/schemas.py` | Pydantic v2 data models for all entities |
| `config.py` | Centralized environment variable management |

---

## Prerequisites

- **Python 3.12+**
- API keys (see below)

---

## Setup

1. **Clone the repository**

   ```bash
   git clone <repo-url>
   cd Trip_Planner
   ```

2. **Create a virtual environment**

   ```bash
   python -m venv venv
   ```

   Activate it:

   - **Windows:** `.\venv\Scripts\Activate.ps1`
   - **macOS/Linux:** `source venv/bin/activate`

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**

   Copy the example file and fill in your keys:

   ```bash
   cp .env.example .env
   ```

   Edit `.env`:

   ```
   OPENAI_API_KEY=your_openai_api_key_here
   SERPAPI_KEY=your_serpapi_key_here
   GOOGLE_PLACES_API_KEY=your_google_places_api_key_here
   ```

   | Key | Required | Source | Used For |
   |-----|----------|--------|----------|
   | `OPENAI_API_KEY` | Yes | [OpenAI](https://platform.openai.com/api-keys) | LLM orchestration (GPT-4o) |
   | `SERPAPI_KEY` | No* | [SerpAPI](https://serpapi.com/dashboard) | Flight & hotel search |
   | `GOOGLE_PLACES_API_KEY` | No* | [Google Cloud Console](https://console.cloud.google.com/) | Restaurant search |

   *If missing, the app falls back to mock data.

---

## Usage

```bash
streamlit run app.py
```

The app opens at `http://localhost:8501`. Fill in the form:

1. **Destination** — Any city worldwide (e.g., "Stuttgart, Germany", "Hilton Head Island, SC")
2. **Departure city** — Where you're flying from
3. **Trip dates** — Start and end dates
4. **Lodging type** — Hotel or Rental House
5. **Bedrooms** — Number of bedrooms needed

Click **Plan My Trip** and review results across four tabs: Flights, Lodging, Rental Cars, and Restaurants.

---

## Running Tests

```bash
python test_all.py
```

Runs 7 integration tests covering API keys, each search tool individually, and the full orchestrator pipeline end-to-end.

---

## Project Structure

```
Trip_Planner/
├── app.py                  # Streamlit entry point
├── config.py               # API key configuration
├── requirements.txt        # Python dependencies
├── test_all.py             # Integration test suite
├── .env.example            # Environment variable template
├── .gitignore
├── agents/
│   ├── orchestrator.py     # LangGraph state graph
│   ├── flight_agent.py     # Flight search agent
│   ├── lodging_agent.py    # Hotel/rental search agent
│   ├── rental_car_agent.py # Car rental search agent
│   └── dining_agent.py     # Restaurant search agent
├── models/
│   └── schemas.py          # Pydantic data models
└── tools/
    ├── flight_tools.py     # SerpAPI Google Flights
    ├── hotel_tools.py      # SerpAPI Google Hotels
    ├── rental_tools.py     # Mock rental properties
    ├── car_tools.py        # Mock rental cars
    └── restaurant_tools.py # Google Places restaurants
```

---

## API Details

### Airport Resolution

The app resolves city names to IATA airport codes using a three-tier strategy:

1. **Hardcoded dictionary** — ~60 major airports for fast, zero-cost lookups
2. **SerpAPI Flights Autocomplete API** — Resolves any city worldwide; filters out train stations (e.g., ZWS Stuttgart Central Station) and picks the closest actual airport by distance
3. **Pass-through** — If the input is already a 3-letter IATA code, it's used directly

### Mock Data Fallbacks

When SerpAPI returns no results (e.g., niche routes) or API keys are missing, mock flight data uses great-circle distance calculations to produce realistic durations and prices. International routes show international carriers; domestic routes show domestic airlines.
