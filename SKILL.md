---
name: trip-planner
description: "End-to-end personalized vacation and travel planner. Use this skill whenever the user wants to plan a trip, design a vacation, create a travel itinerary, or organize any kind of travel. Triggers include mentions of 'trip', 'vacation', 'travel plan', 'itinerary', destinations, flight planning, hotel recommendations, or any request like 'help me plan my trip to...' or 'I'm going to X, what should I do?'. Even casual mentions like 'thinking about visiting Japan' or 'we have two weeks off in September' should trigger this skill. Covers domestic and international, single-city and multi-country trips. Includes an interactive quiz, Streamlit dashboard for visual planning, and polished .docx and PDF output."
---

# Personalized Trip Planner

## Overview

This skill guides users through end-to-end vacation planning in four phases:

1. **Travel Quiz** — Conversational quiz gathering logistics, preferences, energy levels, activity interests, past travel memories, and budget
2. **Macro Itinerary Design** — Two distinct itinerary options, refined through user feedback
3. **Detailed Build-Out** — Full itinerary with accommodations, transport times, food, bookings, and packing list
4. **Dashboard & Documents** — Visual Streamlit dashboard + polished .docx and PDF

**Architecture:** A shared JSON file (`trip_data.json`) is the single source of truth. The chat drives planning decisions, the Streamlit dashboard provides visual feedback, and the JSON bridges them. As you make changes in chat, update the JSON and tell the user to refresh the dashboard.

## Setup

Install dependencies before starting:

```bash
pip install streamlit folium streamlit-folium plotly python-docx --break-system-packages
```

## Restricted Destinations

Never plan trips to countries with a US Department of State Level 4 "Do Not Travel" advisory. See `references/restricted_countries.md` for the current list. If a user requests one of these, explain the travel advisory warmly and suggest alternatives in the same region (e.g., suggest Oman or Jordan instead of Yemen).

---

## Phase 1: Travel Quiz

The quiz should feel like an excited conversation between friends planning a trip — not a bureaucratic form. Ask questions in natural groups of 2-3, react to answers with genuine interest, and build on what the user says. The goal is to understand not just *what* they want but *why* they travel.

### Questions to gather (across 5 categories):

**Category 1 — Trip Logistics:**
- Where do you want to go? (Accept anything from "Japan" to "somewhere warm in Europe" — help narrow if vague by asking follow-up questions about what appeals to them)
- Travel dates or duration? (Exact dates, or "about 10 days in October"?)
- Who's going? (Solo, couple, family with kids, friend group — number of people and any relevant details like ages of kids)

**Category 2 — Travel Style:**
- Accommodation preference: Hotels, Airbnbs/vacation rentals, hostels, or a mix?
- Energy level: High energy (packed days, early starts, see everything), moderate (good mix of activity and downtime), or relaxed (slow mornings, fewer activities, soak it in)?
- Walking tolerance: Can walk 15,000+ steps happily, prefer moderate walking with rest breaks, or prefer minimal walking with more taxis/transit?

**Category 3 — Activity Priorities:**
Ask users to pick their top 3-4:
- Museums & history
- Nature & outdoors
- Food & culinary experiences
- City exploration & neighborhoods
- Local experiences & culture
- Shopping & markets
- Beach & relaxation
- Adventure & thrills
- Nightlife & entertainment

**Category 4 — Travel Memories:**
Ask: "What's your favorite memory from a past trip? What made it special?"

This reveals the *feeling* they're chasing. Maybe it was stumbling on a tiny restaurant in Rome, or a sunrise hike in Patagonia, or getting wonderfully lost in Tokyo's backstreets. Use this to infuse the itinerary with moments that could create similar magic.

**Category 5 — Budget:**
Ask for a total trip budget range (e.g., $3,000–$5,000 per person). Clarify whether this includes flights/transit to the destination or just on-the-ground spending. This shapes accommodation tier, restaurant choices, and activity recommendations throughout.

### After the quiz

Summarize everything back in a clean, organized recap. Confirm accuracy before proceeding. Then create the initial `trip_data.json` using the template structure from `assets/trip_data_template.json`, filling in the `trip_meta` and `preferences` sections.

---

## Phase 2: Macro Itinerary Design

### Research first

Use web search to research the destination(s):
- Best neighborhoods to stay in (include a 1-2 sentence description of each neighborhood's character in the itinerary — e.g., "Ginza: Tokyo's luxury shopping district with world-class department stores, galleries, and depachika basement food halls")
- Must-see vs hidden-gem attractions
- Optimal city ordering for multi-city trips (geography, transport connections)
- Seasonal considerations (weather, festivals, crowds, closures) — **be precise about seasonal timing**. Don't say "peak cherry blossoms" if the dates are past peak. Research actual bloom dates for the specific year/region and qualify your language (e.g., "late blossoms and yaezakura varieties" vs "full bloom").
- Typical transit times between cities

### Generate two distinct options

Create two genuinely different high-level itineraries. They should represent different *trip philosophies*, not just swapping one museum for another.

**Good contrasts:**
- "Deep Dive" (fewer locations, more time each, neighborhood-level exploration) vs "Grand Tour" (more cities, hit the highlights, faster pace)
- "Culture & History" focus vs "Nature & Adventure" focus
- "City-Centric" vs "Mix of City + Countryside/Coast"

For each option, present:
- A 1-2 sentence narrative of what this trip *feels like*
- Day-by-day location assignments (which city/area each day)
- 2-3 headline activities per day
- Approximate transport between cities

### Feedback loop

After presenting both options, ask:
- Which option resonates more, or do you want to combine elements?
- Want to spend more or less time anywhere?
- Any activities that excite you or don't interest you?
- Anything missing?

Iterate 1-2 rounds until the user is happy with the macro structure. Keep it conversational — this is the fun part of trip planning.

### Launch the Streamlit dashboard

Once the macro itinerary is agreed upon, write the itinerary data to `trip_data.json` and launch the dashboard:

```bash
# Write trip_data.json first, then:
nohup streamlit run <skill_path>/scripts/streamlit_app.py -- --data <path_to_trip_data.json> --port 8501 > /tmp/streamlit.log 2>&1 &
STREAMLIT_PID=$!
echo "Dashboard PID: $STREAMLIT_PID"
```

Tell the user: "I've launched your trip dashboard at http://localhost:8501. You can open it in your browser to see your itinerary on a map, browse day-by-day cards, and reorder days. Let's keep refining the details here in chat."

**Updating the dashboard:** Whenever you update `trip_data.json`, tell the user to refresh their browser tab to see changes. The app reads from the file on each load.

---

## Phase 3: Detailed Itinerary Build-Out

Now flesh out every day. Use web search extensively for accurate, current information. This is where the itinerary transforms from a sketch into a real travel plan.

### For each day, build out:

**Accommodations:**
- 2-3 specific options matching the user's tier preference
- Include: name, nightly rate, neighborhood, key amenity, and booking platform
- Recommend one as your top pick with a brief reason why

**Activities (with specific times):**
- Structure the day hour by hour: "9:00 AM — Tsukiji Outer Market (2 hours, free entry)"
- Include opening hours, entry fees, and whether booking is required
- Match the user's energy level — don't pack 8 activities for someone who said "relaxed"
- Weave in serendipity moments inspired by their travel memories (e.g., if they loved getting lost in a neighborhood, build in "free exploration time in [interesting area]")
- Balance their priority categories across the trip, not necessarily every day
- **Every activity description must answer three questions:** (1) What makes this place special? (2) Why should they want to go here? (3) What should they focus on or look for while there? Write 2-3 sentences covering all three.
- **Include a `url` field** for every activity linking to the most relevant, reputable webpage — use Google Maps links for specific restaurants/shops/venues, or authoritative guides (e.g., japan-guide.com, atlasobscura.com, official site) for landmarks and attractions

**Transport between cities/locations:**
- Specific options with departure times: "Take the 10:36 AM Nozomi Shinkansen from Tokyo Station to Kyoto Station (2h15m, ~¥14,000)"
- Provide 2-3 departure time options so the user has flexibility
- How to get to/from the station (which subway line, how long, taxi cost)
- Where and when to book (JR Pass? Buy at station? Online in advance?)
- For flights: carrier, approximate departure times, terminal info
- **CRITICAL: Verify every transit instruction for accuracy.** Use web search to confirm: (a) the correct station/line names (e.g., there is no JR station in Ginza — you need Tokyo Metro), (b) the most practical route, not just the fastest (e.g., Kyoto→Osaka via JR Special Rapid is often better than Shinkansen because it avoids the Shin-Osaka transfer), (c) correct line endpoints (e.g., the Randen line doesn't depart from Gojo). Travelers follow these instructions literally — an incorrect station name can strand them.
- **Explain transit cards clearly:** Which cards work (Suica, PASMO, ICOCA), how to load them (station machines, Apple Wallet), what they cover (local trains, buses, convenience stores) vs. what they don't (Shinkansen reserved seats, some express trains)

**Food recommendations:**
- Breakfast, lunch, and dinner suggestions each day
- Mix of destination must-tries and neighborhood favorites
- Note cuisine type, price range, and if reservations are needed
- For food-focused travelers, add extra options and street food stops
- **Include a `url` field** for every restaurant — use a Google Maps link so the traveler can navigate directly
- **Include a decision rationale** in the `notes` field explaining *why* this restaurant was chosen over alternatives (e.g., "Chosen because it offers high-quality kaiseki in a relaxed setting without the formality or 3-month wait of Michelin-starred alternatives")
- **Include 1-2 backup restaurants** per meal in the `alternatives` array — popular restaurants often have long waits, unexpected closures, or queue systems. Each alternative needs a name, url, and one-line note

### After completing the detailed itinerary:

**Rain contingency plan (`rain_alternatives`)** — For each city/area in the trip, provide 3-4 indoor alternatives to swap in on rainy days. Include name, description, url, and which day(s) they'd substitute for. Examples: museums, indoor markets, aquariums, cooking classes, onsen/spa, covered shopping arcades.

**Activities not included (`swappable_activities`)** — A curated list of 5-8 noteworthy activities that didn't make the final itinerary but could be swapped in. For each, include: name, description (what makes it special), which day/activity it could replace, estimated duration, cost, and url. This gives travelers flexibility and a sense of what else is available. Frame it as: "These didn't make the cut, but any of them could replace a scheduled activity if your interests shift."

**Arrival survival guide (`arrival_guide`)** — First-day practical essentials:
- How to get from the airport to the first hotel (specific train/bus/taxi options with costs)
- Where to get a transit card and how to load it
- ATM and cash strategy (which ATMs accept foreign cards, how much cash to carry)
- SIM card or eSIM options and where to buy
- Luggage forwarding services (if relevant, e.g., takkyubin in Japan)
- Key phrases in the local language (hello, thank you, excuse me, where is...?)

**Cultural tips (`cultural_tips`)** — Destination-specific etiquette and practical knowledge:
- Tipping customs
- Cash vs. card norms
- Temple/shrine/church etiquette
- Public transit etiquette (quiet carriages, queuing, eating on trains)
- Dining customs (ordering systems, table charges, water service)
- Trash disposal (especially in places like Japan where bins are rare)
- Dress codes or modesty expectations
- Safety and scam awareness

**Packing list** — Customized based on:
- Destination climate during travel dates
- Planned activities (hiking boots? formal dinner outfit? swimsuit?)
- Trip duration (laundry strategy for longer trips)
- Practical items (power adapters, medications, copies of documents)

**Booking checklist** — Prioritized timeline:
- Book NOW: flights, high-demand hotels, popular restaurant reservations
- Book 2-4 weeks before: trains, attraction tickets, tours
- Book on arrival or day-of: local transit cards, spontaneous activities

**Budget summary** — Estimated costs by category:
- Accommodation, transport, activities, food, miscellaneous
- Per-person and group total (both are REQUIRED in `budget_summary`)
- The user's stated budget range is **per-person**. The `per_person` field in `budget_summary` MUST fall within the stated range. `grand_total` = `per_person` × number of travelers.
- Flag clearly if estimates exceed the user's stated budget, and suggest where to trim

### Update the data file

Write all detailed information to `trip_data.json` and tell the user to refresh the dashboard to see the complete plan.

---

## Phase 4: Document Generation

Generate polished .docx and PDF documents of the complete itinerary. Use the bundled generation script:

```bash
python <skill_path>/scripts/generate_documents.py \
  --data trip_data.json \
  --output-dir <output_directory>
```

This produces:
- `[TripName]_Itinerary.docx` — Full Word document
- `[TripName]_Itinerary.pdf` — PDF version (via LibreOffice conversion)

### Document structure

The generated document includes:
1. **Cover page** — Trip name, dates, travelers
2. **Trip overview** — Summary paragraph, key stats, trip-at-a-glance table
3. **Key reservations summary** — Top-of-document callout listing everything that must be booked in advance
4. **Day-by-day overview** — Quick-reference table with one row per day showing: day number, date, location, and main activity/theme
5. **Day-by-day itinerary** — Each day as its own section with accommodation, timed activities (with backup restaurants), meals, and transport
6. **Activities not included** — Curated list of great activities that didn't make the cut but could be swapped in
7. **Rain contingency plan** — Indoor alternatives for each city/area
8. **Arrival survival guide** — Airport-to-hotel, transit cards, ATMs, SIM, luggage forwarding, key phrases
9. **Cultural tips** — Etiquette, customs, and practical local knowledge
10. **Packing list** — Categorized checklist format
11. **Booking checklist** — What to book and when, with deadlines
12. **Budget summary** — Cost breakdown table
13. **Emergency info** — Embassy/consulate contacts, emergency numbers, travel insurance reminder

Copy both files to the output directory so the user can access them.

---

## Data Format

The trip data JSON follows the schema in `assets/trip_data_template.json`. Key structure:

```
trip_meta           → name, travelers, dates, budget, num_days
preferences         → accommodation, energy_level, walking_tolerance, activity_priorities, past_memories
itinerary[]         → day, date, location, country, lat, lng, theme, neighborhood_note,
                       accommodation{}, activities[], meals[] (each meal has alternatives[]), transport{}
rain_alternatives[] → city, activities[] (each: name, description, url, replaces_days[])
swappable_activities[] → name, description, replaces, duration, cost, url
arrival_guide       → airport_to_hotel, transit_card, atm_cash, sim_options, luggage_forwarding, key_phrases[]
cultural_tips[]     → category, tips[]
packing_list        → essentials[], clothing[], tech[], toiletries[], destination_specific[]
booking_checklist[] → item, deadline, priority, status, notes, url
budget_summary      → accommodation, transport, activities, food, misc, grand_total, per_person, currency
```

When building the itinerary, include `lat` and `lng` for each day's location so the map renders correctly. Use approximate city-center coordinates.

## Tips for Great Itineraries

- **Respect jet lag**: Don't schedule a packed first day after a long-haul flight
- **Build in buffer**: Leave some unstructured time — the best travel moments are often unplanned
- **Vary the pace**: Alternate high-energy days with slower ones
- **Consider logistics**: Don't force a 6 AM checkout followed by a 4 PM check-in with no luggage storage plan
- **Think about meals**: Hungry travelers are unhappy travelers — always have a food plan
- **Local context**: Note holidays, closures, prayer times, siesta hours, tipping customs
- **Weather awareness**: Always populate `rain_alternatives` — professional itineraries include Plan B
- **Be realistic about time**: Day trips with hiking + transit + exploration often take 5-7 hours. Don't compress them. Pad generously.
- **Avoid vague instructions**: "Explore the back streets" or "Find a café" is fine for experienced travelers, but always pair it with a specific fallback: "If you want a sure thing, try [name] at [address]"
- **Don't skip icons**: Research whether the destination has obvious must-dos that should at minimum appear in `swappable_activities` if they don't fit the main itinerary (e.g., Nishiki Market in Kyoto, free observation decks in Tokyo)
- **Verify transit meticulously**: This is the #1 source of errors in AI-generated itineraries. Double-check every station name, line name, and connection. If unsure, use web search.
