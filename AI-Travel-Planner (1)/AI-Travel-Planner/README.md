# AI Travel Planner (Python + Flask + LLM)

A working, demoable college mini-project: enter a destination, trip length,
budget, and interests, and get back a full itinerary — day-by-day plan,
hotel & restaurant suggestions, a budget breakdown, and a packing checklist.

## 1. Quick Start

```bash
cd AI-Travel-Planner
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # optional - works fine with all blank
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

> **No API key needed to demo it.** If `.env` has no `OPENAI_API_KEY` or
> `GEMINI_API_KEY`, the app automatically uses a built-in rule-based
> itinerary generator (see "How the AI layer works" below) so it always
> produces a complete, sensible itinerary — perfect for a viva where you
> can't rely on internet/API access.

## 2. Features Implemented

| Feature | Status |
|---|---|
| Enter destination, days, budget | ✅ |
| Choose interests (Adventure, Beaches, Historical places, Food, Shopping, Nature) | ✅ |
| AI-generated day-by-day itinerary | ✅ |
| Hotel suggestions | ✅ |
| Restaurant recommendations | ✅ |
| Estimated total cost / budget breakdown | ✅ |
| Packing checklist | ✅ |
| Optional user login / signup | ✅ |
| Save & re-view past itineraries ("My Plans") | ✅ |
| Weather info (OpenWeatherMap, optional) | ✅ |
| SQLite database | ✅ |

## 3. Tech Stack

- **Frontend:** HTML5, CSS3 (custom, no framework), Jinja2 templates
- **Backend:** Python 3, Flask
- **AI:** OpenAI API (`gpt-4o-mini`) or Google Gemini API (`gemini-1.5-flash`),
  with a deterministic rule-based fallback generator
- **Database:** SQLite (via Python's built-in `sqlite3`)
- **Optional API:** OpenWeatherMap for current weather at the destination

## 4. Folder Structure

```
AI-Travel-Planner/
│
├── app.py                 # Flask routes / controller layer
├── ai.py                  # AI Agent: OpenAI / Gemini / rule-based generator
├── weather.py              # Optional OpenWeatherMap integration
├── database.py             # SQLite data-access layer (users, plans)
├── requirements.txt
├── .env.example             # Copy to .env and fill in API keys (all optional)
├── README.md
│
├── templates/
│   ├── base.html            # Shared layout (navbar, flash messages, footer)
│   ├── index.html           # Trip-input form
│   ├── result.html           # Generated itinerary display
│   ├── login.html            # Shared login / signup form
│   └── history.html          # "My Plans" list for logged-in users
│
├── static/
│   └── style.css
│
└── database.db              # Created automatically on first run
```

## 5. Architecture

```
User (browser)
     │
Frontend (HTML/CSS, Jinja2 templates)
     │  form POST /generate
Flask Backend (app.py)
     │  validates input, calls...
AI Agent (ai.py)
     │  1. Try OpenAI (if OPENAI_API_KEY set)
     │  2. Try Gemini (if GEMINI_API_KEY set)
     │  3. Fallback: rule-based generator (always works)
     │
Travel Plan (dict / JSON): days, hotels, restaurants,
budget_breakdown, packing_checklist
     │
database.py -> SQLite (plans table) — itinerary saved for later viewing
     │
result.html -> rendered itinerary shown to user
```

## 6. How the AI Layer Works (`ai.py`)

`generate_itinerary(destination, days, budget, interests)` is the single
entry point used by the Flask routes.

1. If `OPENAI_API_KEY` (or `GEMINI_API_KEY`) is present in `.env`, it sends
   the following structured prompt to the LLM and asks for a strict JSON
   response (schema documented in `ai.py`):

   ```
   You are an expert travel planner.

   Generate a travel itinerary based on:
   Destination: {destination}
   Days: {days}
   Budget: INR {budget}
   Interests: {interests}

   Respond with ONLY valid JSON ...
   ```

2. If no key is configured, or the API call fails for any reason (network
   issue, rate limit, invalid key, malformed response), `ai.py` **automatically
   falls back** to `_rule_based_generator()`, which:
   - Picks interest-relevant activities from curated pools (e.g. "Water
     sports session" for Adventure, "Fort tour" for Historical places)
   - Builds a day-by-day plan, always starting Day 1 with check-in and
     ending the last day with checkout/return
   - Splits the budget using realistic percentages (Hotel 40%, Food 20%,
     Transport 17%, Activities 17%, Misc 6%)
   - Builds a packing checklist from base essentials + interest-specific items
   - Uses the destination name to seed a repeatable random shuffle, so the
     same inputs always produce the same itinerary (useful for demos)

   This graceful-degradation design is a good talking point in a viva: it
   shows an understanding that production AI systems should not have a
   single point of failure on an external API call.

## 7. Sample Input / Output

**Input:** Destination = Goa, Budget = ₹30,000, Days = 3, Interests = Beaches, Food, Adventure

**Output (abridged):**
```
Day 1: Arrival & check-in, Water sports, Dinner at beach restaurant
Day 2: Fort Aguada, Local market, Sunset cruise
Day 3: Dudhsagar Falls, Shopping, Return

Budget: Hotel ₹12,000 · Food ₹6,000 · Transport ₹5,100 · Activities ₹5,100 · Misc ₹1,800
Packing: Sunscreen, Sunglasses, Swimwear, Power bank, Camera ...
```

## 8. Database Schema (SQLite)

**users**
| column | type |
|---|---|
| id | INTEGER PK |
| username | TEXT UNIQUE |
| password_hash | TEXT |
| created_at | TEXT |

**plans**
| column | type |
|---|---|
| id | INTEGER PK |
| user_id | INTEGER (nullable — plans can be anonymous) |
| destination | TEXT |
| days | INTEGER |
| budget | REAL |
| interests | TEXT |
| itinerary_json | TEXT (full itinerary stored as JSON) |
| created_at | TEXT |

## 9. Environment Variables (`.env`)

All optional — copy `.env.example` to `.env` and fill in what you have:

```
SECRET_KEY=any-random-string
OPENAI_API_KEY=
GEMINI_API_KEY=
AI_PROVIDER=openai
OPENWEATHER_API_KEY=
```

## 10. Future Enhancements

- Voice assistant / chatbot interface for conversational trip planning
- Flight price comparison (Skyscanner/Amadeus API)
- Hotel booking integration (Booking.com/MakeMyTrip API)
- Live weather forecast for the whole trip (not just "now")
- Interactive map view (Google Maps API) with pinned itinerary stops
- Downloadable PDF itinerary
- Multi-language support (i18n)

## 11. Skills Demonstrated

Python · Flask · REST API design · Prompt engineering · Generative AI
integration with graceful fallback · Frontend development (HTML/CSS/Jinja2) ·
SQLite database design · Session-based authentication

## 12. Viva / Demo Tips

- Show the app working **with no API key set** first (rule-based mode) —
  proves the app is robust.
- Then show `.env` with an `OPENAI_API_KEY` added and re-generate the same
  trip to show the LLM-backed output and the `"source": "openai"` tag.
- Walk through `ai.py`'s fallback chain (OpenAI → Gemini → rule-based) —
  examiners like seeing error handling / fallback design.
- Show the SQLite `plans` table via `sqlite3 database.db "SELECT * FROM plans;"`
  to prove persistence.
