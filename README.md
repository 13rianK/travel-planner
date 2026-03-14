# Travel Planner — Claude Skill

An end-to-end personalized vacation planner skill for Claude. Takes travelers from an initial quiz through interactive itinerary design to a polished Word document with hyperlinks, backup restaurants, cultural tips, and more.

## What It Does

The skill guides Claude through a four-phase workflow:

1. **Travel Quiz** — Conversational gathering of trip logistics, travel style, activity priorities, favorite past trip memories, and budget
2. **Macro Itinerary Design** — Two distinct itinerary philosophies presented for the user to choose from, with interactive refinement
3. **Detailed Build-Out** — Full day-by-day itinerary with specific accommodations, timed activities, restaurant recommendations (with backups), verified transport instructions, packing list, booking checklist, and budget summary
4. **Dashboard & Documents** — Interactive Streamlit dashboard with maps and day cards, plus a polished `.docx` document

## Architecture

```
┌──────────────┐     ┌──────────────────┐     ┌──────────────────┐
│  Claude Chat  │────▶│  trip_data.json   │◀────│  Streamlit App   │
│  (planning)   │     │  (single source   │     │  (visual/        │
│               │◀────│   of truth)       │────▶│   interactive)   │
└──────────────┘     └──────────────────┘     └──────────────────┘
                              │
                              ▼
                     ┌──────────────────┐
                     │  generate_docs.py │
                     │  (.docx + .pdf)   │
                     └──────────────────┘
```

A shared JSON file (`trip_data.json`) is the single source of truth. Claude builds it during the chat, the Streamlit dashboard reads it for visual feedback, and the document generator renders it into a formatted Word document.

## Document Output

The generated `.docx` includes 13 sections:

1. Cover page
2. Trip overview with key stats
3. Key reservations summary (book-these-first callout)
4. Day-by-day overview table
5. Detailed day-by-day itinerary (with activity links, backup restaurants, transport details)
6. Activities not included (swappable alternatives)
7. Rain contingency plan (indoor alternatives by city)
8. Arrival survival guide (airport→hotel, transit cards, ATMs, SIM, key phrases)
9. Cultural tips & local etiquette
10. Packing list (categorized by essentials, clothing, tech, toiletries, destination-specific)
11. Booking checklist with deadlines and priorities
12. Budget summary with per-person and group totals
13. Emergency information

## Installation

### Prerequisites

- Python 3.8+
- pip

### Setup

```bash
# Clone the repository
git clone https://github.com/13rianK/travel-planner.git
cd travel-planner

# Install dependencies
pip install -r scripts/requirements.txt
```

The `requirements.txt` installs:
- `streamlit` — interactive dashboard
- `folium` + `streamlit-folium` — map visualization
- `plotly` — budget charts
- `python-docx` — Word document generation

### Optional: PDF conversion

PDF output requires LibreOffice. If installed, the generator will automatically convert `.docx` to `.pdf`:

```bash
# macOS
brew install --cask libreoffice

# Ubuntu/Debian
sudo apt install libreoffice
```

## Usage

### As a Claude Skill

Place the `travel-planner` folder in your Claude skills directory. The skill triggers automatically when you mention trips, vacations, travel plans, itineraries, or destinations.

Example prompts that activate the skill:
- "Help me plan a 10-day trip to Japan"
- "I'm thinking about visiting Greece with friends"
- "We have two weeks off in September — where should we go?"

### Streamlit Dashboard (standalone)

```bash
# Launch the dashboard with an existing trip_data.json
streamlit run scripts/streamlit_app.py -- --data path/to/trip_data.json --port 8501
```

Then open `http://localhost:8501` in your browser. The dashboard provides:
- **Map & Route** tab — Folium map with markers and route polyline
- **Day by Day** tab — Cards for each day with reorder buttons
- **Budget** tab — Plotly pie and bar charts
- **Packing & Bookings** tab — Interactive checklists

### Document Generator (standalone)

```bash
# Generate a .docx (and .pdf if LibreOffice is available)
python scripts/generate_documents.py --data path/to/trip_data.json --output-dir ./output
```

### Creating trip_data.json Manually

See `assets/trip_data_template.json` for the full schema. The key top-level fields are:

| Field | Description |
|-------|-------------|
| `trip_meta` | Name, travelers, dates, budget |
| `preferences` | Accommodation style, energy level, activity priorities |
| `itinerary[]` | Day-by-day with accommodation, activities, meals, transport |
| `rain_alternatives[]` | Indoor backup activities by city |
| `swappable_activities[]` | Activities that didn't make the cut |
| `arrival_guide` | Airport→hotel, transit cards, ATMs, SIM, key phrases |
| `cultural_tips[]` | Etiquette and local customs by category |
| `packing_list` | Categorized packing checklist |
| `booking_checklist[]` | What to book and when |
| `budget_summary` | Cost breakdown with per-person totals |

## Project Structure

```
travel-planner/
├── SKILL.md                          # Core skill instructions for Claude
├── README.md                         # This file
├── assets/
│   └── trip_data_template.json       # JSON schema template
├── references/
│   └── restricted_countries.md       # US DoS Level 4 no-travel list
├── scripts/
│   ├── requirements.txt              # Python dependencies
│   ├── streamlit_app.py              # Interactive dashboard (666 lines)
│   └── generate_documents.py         # Word document generator
├── evals/
│   ├── evals.json                    # Test case definitions
│   ├── grade_evals.py                # Programmatic grading script
│   └── iteration-1/                  # Eval results and benchmark data
│       ├── benchmark.json
│       ├── eval-1-japan-couple/
│       ├── eval-2-italy-friends/
│       └── eval-3-nyc-solo/
└── examples/                         # Sample generated itineraries
    ├── Greece_Island_Escape_Itinerary.docx
    └── Alpine_to_Urban_-_3_Weeks_Through_Central_Europe_Itinerary.docx
```

## Eval Results

The skill was tested against 3 scenarios (Japan couple 10-day, Italy friends 7-day, NYC solo 4-day) with and without the skill:

| Metric | With Skill | Without Skill | Delta |
|--------|-----------|---------------|-------|
| Pass rate | 100% | 55% | +45% |
| Avg time | 206s | 506s | 2.5x faster |
| Avg tokens | 101K | 112K | -10% |

The baseline (without skill) struggled most with structured output — packing lists, booking checklists, and budget summaries were frequently missing or malformed.

## Sample Itineraries

Three sample `.docx` outputs are included in `examples/`:

- **Japan Discovery** — 10-day couple trip: Tokyo → Kyoto → Osaka
- **Greece Island Escape** — 8-day group of 5: Athens → Mykonos → Santorini
- **Alpine to Urban** — 21-day solo backpacking: Zurich → Interlaken → Lucerne → Innsbruck → Salzburg → Vienna → Munich → Berlin
