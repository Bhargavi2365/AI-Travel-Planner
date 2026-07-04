"""
ai.py
-----
This module is the "AI Agent" layer of the project.

generate_itinerary() is the single public entry point used by app.py.
It tries a real LLM call first (OpenAI or Gemini, whichever key is
configured in .env) and, if no key is present or the call fails for
any reason, it falls back to a deterministic rule-based generator so
the app NEVER crashes or shows an empty page during a demo/viva.

This "graceful degradation" pattern is worth mentioning in your
project report / viva - it shows you understand production AI
systems don't blindly trust a single external API call.
"""

import os
import json
import random
import re

USE_PROVIDER = os.getenv("AI_PROVIDER", "openai").lower()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")


PROMPT_TEMPLATE = """You are an expert travel planner.

Generate a travel itinerary based on:
Destination: {destination}
Days: {days}
Budget: INR {budget}
Interests: {interests}

Respond with ONLY valid JSON (no markdown fences, no commentary) in exactly
this schema:

{{
  "destination": "string",
  "days": [
    {{"day": 1, "title": "string", "activities": ["string", "string", "string"]}}
  ],
  "hotels": ["string", "string"],
  "restaurants": ["string", "string"],
  "budget_breakdown": {{
    "hotel": number, "food": number, "transport": number,
    "activities": number, "misc": number
  }},
  "packing_checklist": ["string", "string"]
}}

All numbers in budget_breakdown must be in INR and must sum to approximately {budget}.
Tailor every activity, hotel and restaurant suggestion to the given interests and destination.
"""


# --------------------------------------------------------------------------
# Public entry point
# --------------------------------------------------------------------------
def generate_itinerary(destination, days, budget, interests):
    """
    Returns a dict shaped like:
    {
        "destination": str,
        "source": "openai" | "gemini" | "rule_based",
        "days": [{"day": 1, "title": str, "activities": [str, ...]}, ...],
        "hotels": [str, ...],
        "restaurants": [str, ...],
        "budget_breakdown": {"hotel": int, "food": int, "transport": int,
                              "activities": int, "misc": int},
        "packing_checklist": [str, ...]
    }
    """
    days = int(days)
    budget = float(budget)
    if isinstance(interests, str):
        interests = [i.strip() for i in interests.split(",") if i.strip()]

    result = None

    if OPENAI_API_KEY and USE_PROVIDER == "openai":
        result = _try_openai(destination, days, budget, interests)
    elif GEMINI_API_KEY and USE_PROVIDER == "gemini":
        result = _try_gemini(destination, days, budget, interests)

    # try the other provider as a second attempt if the first failed
    if result is None and GEMINI_API_KEY:
        result = _try_gemini(destination, days, budget, interests)
    if result is None and OPENAI_API_KEY:
        result = _try_openai(destination, days, budget, interests)

    if result is None:
        result = _rule_based_generator(destination, days, budget, interests)

    return result


# --------------------------------------------------------------------------
# OpenAI provider
# --------------------------------------------------------------------------
def _try_openai(destination, days, budget, interests):
    try:
        from openai import OpenAI

        client = OpenAI(api_key=OPENAI_API_KEY)
        prompt = PROMPT_TEMPLATE.format(
            destination=destination, days=days, budget=int(budget),
            interests=", ".join(interests),
        )
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.8,
        )
        text = response.choices[0].message.content
        data = _extract_json(text)
        data["source"] = "openai"
        return data
    except Exception as exc:  # noqa: BLE001 - any failure -> fallback path
        print(f"[ai.py] OpenAI generation failed, falling back: {exc}")
        return None


# --------------------------------------------------------------------------
# Gemini provider
# --------------------------------------------------------------------------
def _try_gemini(destination, days, budget, interests):
    try:
        import google.generativeai as genai

        genai.configure(api_key=GEMINI_API_KEY)
        model = genai.GenerativeModel("gemini-1.5-flash")
        prompt = PROMPT_TEMPLATE.format(
            destination=destination, days=days, budget=int(budget),
            interests=", ".join(interests),
        )
        response = model.generate_content(prompt)
        data = _extract_json(response.text)
        data["source"] = "gemini"
        return data
    except Exception as exc:  # noqa: BLE001
        print(f"[ai.py] Gemini generation failed, falling back: {exc}")
        return None


def _extract_json(text):
    """LLMs sometimes wrap JSON in ```json fences despite instructions - strip them."""
    cleaned = re.sub(r"^```(json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    return json.loads(cleaned)


# --------------------------------------------------------------------------
# Rule-based fallback generator (no API key needed - always works)
# --------------------------------------------------------------------------
ACTIVITY_POOL = {
    "Adventure": [
        "Water sports session (jet-ski, parasailing, banana boat)",
        "Scuba diving / snorkeling excursion",
        "Trekking to a nearby viewpoint",
        "ATV / dune buggy ride",
        "Zip-lining through the forest canopy",
        "White-water rafting",
        "Paragliding over the valley",
    ],
    "Beaches": [
        "Relax at a famous local beach",
        "Beach hopping to 2-3 nearby beaches",
        "Sunset viewing at the coastline",
        "Sunset cruise along the coast",
        "Early morning beach walk & photography",
    ],
    "Historical places": [
        "Guided tour of a historic fort",
        "Visit to an ancient temple / heritage site",
        "Walking tour of the old town / heritage quarter",
        "Museum visit covering local history",
        "Visit to a colonial-era church / monument",
    ],
    "Food": [
        "Local food-trail / street-food crawl",
        "Dinner at a popular local restaurant",
        "Cooking class for regional cuisine",
        "Visit to a famous local cafe",
        "Night market food tasting",
    ],
    "Shopping": [
        "Shopping at the local market/bazaar",
        "Visit to a handicrafts / souvenir market",
        "Shopping mall / boutique street visit",
        "Buying local spices / specialty products",
    ],
    "Nature": [
        "Visit to a waterfall",
        "Nature walk in a botanical garden / sanctuary",
        "Boat ride through backwaters / lake",
        "Wildlife sanctuary safari",
        "Sunrise viewpoint hike",
    ],
}

GENERIC_ACTIVITIES = [
    "Check-in and leisure time",
    "Explore the local neighbourhood on foot",
    "Free time to relax at the hotel",
    "Return journey / check-out",
]

HOTEL_NAME_TEMPLATES = [
    "{dest} Grand Residency (3-star, central location)",
    "The {dest} Beacon Hotel (budget-friendly)",
    "{dest} Palm Retreat Resort (mid-range, good reviews)",
]

RESTAURANT_NAME_TEMPLATES = [
    "Spice Route - {dest} (local cuisine)",
    "The {dest} Kitchen (multi-cuisine, family friendly)",
    "Coastal Bites Cafe (seafood & continental)"
    if True else "",
]

PACKING_BASE = ["Comfortable walking shoes", "Phone charger / power bank",
                "ID proof & travel documents", "Basic first-aid kit", "Reusable water bottle"]

PACKING_BY_INTEREST = {
    "Adventure": ["Sports shoes", "Quick-dry clothes", "Action camera"],
    "Beaches": ["Sunscreen", "Sunglasses", "Swimwear", "Flip-flops", "Beach towel"],
    "Historical places": ["Modest clothing for temples/monuments", "Comfortable footwear", "Guidebook/audio guide app"],
    "Food": ["Antacids/digestion aid", "Reusable cutlery"],
    "Shopping": ["Extra tote bag", "Extra luggage space", "Cash for local markets"],
    "Nature": ["Insect repellent", "Light jacket", "Binoculars", "Camera"],
}


def _rule_based_generator(destination, days, budget, interests):
    interests = interests or ["Nature"]
    random.seed(f"{destination}-{days}-{budget}-{'-'.join(interests)}")

    # Build a flat, shuffled pool of activities relevant to chosen interests
    pool = []
    for interest in interests:
        pool.extend(ACTIVITY_POOL.get(interest, []))
    if not pool:
        pool = GENERIC_ACTIVITIES.copy()
    random.shuffle(pool)

    day_plans = []
    pool_cycle = pool.copy()
    for d in range(1, days + 1):
        activities = []
        # first day always starts with check-in, last day always ends with return
        if d == 1:
            activities.append("Arrival & check-in at hotel")
        if d == days and days > 1:
            activities.append("Last-minute shopping / relaxation")

        num_needed = 3 if days > 1 else 4
        while len(activities) < num_needed:
            if not pool_cycle:
                pool_cycle = pool.copy()
            activities.append(pool_cycle.pop())

        if d == days:
            activities.append("Check-out & return journey")

        title = f"Day {d}: " + (
            "Arrival & First Impressions" if d == 1
            else "Departure Day" if d == days and days > 1
            else f"Exploring {destination}"
        )
        day_plans.append({"day": d, "title": title, "activities": activities})

    hotels = [t.format(dest=destination) for t in HOTEL_NAME_TEMPLATES]
    restaurants = [t.format(dest=destination) for t in RESTAURANT_NAME_TEMPLATES if t]

    # Budget split - percentages roughly matched to typical leisure trip splits
    splits = {"hotel": 0.40, "food": 0.20, "transport": 0.17, "activities": 0.17, "misc": 0.06}
    budget_breakdown = {k: round(budget * v) for k, v in splits.items()}
    # fix rounding drift so it sums exactly to budget
    drift = int(budget) - sum(budget_breakdown.values())
    budget_breakdown["misc"] += drift

    packing = PACKING_BASE.copy()
    for interest in interests:
        packing.extend(PACKING_BY_INTEREST.get(interest, []))
    # de-duplicate while preserving order
    seen = set()
    packing = [p for p in packing if not (p in seen or seen.add(p))]

    return {
        "destination": destination,
        "source": "rule_based",
        "days": day_plans,
        "hotels": hotels,
        "restaurants": restaurants,
        "budget_breakdown": budget_breakdown,
        "packing_checklist": packing,
    }
