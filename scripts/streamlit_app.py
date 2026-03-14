#!/usr/bin/env python3
"""
Trip Planner Dashboard — Streamlit app for visualizing and interacting with trip itineraries.
Reads from a trip_data.json file and provides map, day-by-day, budget, and packing views.
"""

import streamlit as st
import json
import sys
import os
import argparse
from datetime import datetime, timedelta

# ---------------------------------------------------------------------------
# Configuration & Data Loading
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Trip Planner Dashboard",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for cleaner look
st.markdown("""
<style>
    .day-card {
        background: linear-gradient(135deg, #667eea22 0%, #764ba222 100%);
        border-radius: 12px;
        padding: 20px;
        margin: 10px 0;
        border-left: 4px solid #667eea;
    }
    .stat-box {
        background: #f8f9fa;
        border-radius: 8px;
        padding: 15px;
        text-align: center;
    }
    .activity-chip {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 16px;
        font-size: 0.85em;
        margin: 2px;
    }
    div[data-testid="stExpander"] {
        border: 1px solid #e0e0e0;
        border-radius: 8px;
        margin-bottom: 8px;
    }
</style>
""", unsafe_allow_html=True)

CATEGORY_COLORS = {
    "culture": "#6C63FF",
    "nature": "#2ECC71",
    "food": "#E74C3C",
    "city": "#3498DB",
    "experience": "#F39C12",
    "shopping": "#E91E63",
    "beach": "#00BCD4",
    "adventure": "#FF5722",
    "nightlife": "#9C27B0",
}

CATEGORY_ICONS = {
    "culture": "🏛️",
    "nature": "🌿",
    "food": "🍜",
    "city": "🏙️",
    "experience": "🎭",
    "shopping": "🛍️",
    "beach": "🏖️",
    "adventure": "🎢",
    "nightlife": "🍷",
}


def get_data_path():
    """Get the trip data file path from command line args."""
    # Streamlit passes args after '--'
    if "--data" in sys.argv:
        idx = sys.argv.index("--data")
        if idx + 1 < len(sys.argv):
            return sys.argv[idx + 1]
    return "trip_data.json"


def load_data(path):
    """Load trip data from JSON file."""
    if not os.path.exists(path):
        st.error(f"Trip data file not found: {path}")
        st.info("The trip planner will create this file during the planning process.")
        st.stop()
    with open(path, "r") as f:
        return json.load(f)


def save_data(data, path):
    """Save trip data back to JSON file."""
    with open(path, "w") as f:
        json.dump(data, f, indent=2)


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

def render_sidebar(data):
    """Render trip summary in sidebar."""
    meta = data.get("trip_meta", {})
    prefs = data.get("preferences", {})
    budget = meta.get("budget", {})
    itinerary = data.get("itinerary", [])

    st.sidebar.markdown("# 🌍 Trip Planner")
    st.sidebar.markdown("---")

    # Trip name
    trip_name = meta.get("name", "My Trip")
    st.sidebar.markdown(f"### {trip_name}")

    # Dates
    dates = meta.get("dates", {})
    if dates.get("start") and dates.get("end"):
        st.sidebar.markdown(f"📅 **{dates['start']}** → **{dates['end']}**")

    # Travelers
    travelers = meta.get("travelers", [])
    if travelers:
        st.sidebar.markdown(f"👥 **{len(travelers)} traveler(s):** {', '.join(travelers)}")
    elif meta.get("num_travelers"):
        st.sidebar.markdown(f"👥 **{meta['num_travelers']} traveler(s)**")

    st.sidebar.markdown("---")

    # Quick stats
    if itinerary:
        locations = list(dict.fromkeys(d.get("location", "") for d in itinerary))
        countries = list(dict.fromkeys(d.get("country", "") for d in itinerary))

        col1, col2 = st.sidebar.columns(2)
        col1.metric("Days", len(itinerary))
        col2.metric("Cities", len(locations))

        if len(countries) > 1:
            st.sidebar.markdown(f"🌐 **Countries:** {', '.join(countries)}")

    # Budget
    if budget.get("max"):
        currency = budget.get("currency", "USD")
        st.sidebar.markdown("---")
        st.sidebar.markdown("### 💰 Budget")
        if budget.get("min"):
            st.sidebar.markdown(f"**Range:** {currency} {budget['min']:,.0f} – {budget['max']:,.0f}")
        else:
            st.sidebar.markdown(f"**Up to:** {currency} {budget['max']:,.0f}")

        # Show estimated total if available
        budget_summary = data.get("budget_summary", {})
        if budget_summary.get("grand_total"):
            total = budget_summary["grand_total"]
            st.sidebar.markdown(f"**Estimated:** {currency} {total:,.0f}")
            if total > budget["max"]:
                st.sidebar.warning("⚠️ Over budget!")
            elif total < budget.get("min", 0):
                st.sidebar.success("✅ Under budget")

    # Preferences summary
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 🎯 Preferences")
    if prefs.get("accommodation"):
        st.sidebar.markdown(f"🏨 {prefs['accommodation'].title()}")
    if prefs.get("energy_level"):
        energy_map = {"high": "⚡ High Energy", "moderate": "🔄 Moderate", "relaxed": "😌 Relaxed"}
        st.sidebar.markdown(energy_map.get(prefs["energy_level"], prefs["energy_level"]))
    if prefs.get("activity_priorities"):
        priorities = prefs["activity_priorities"]
        icons = [f"{CATEGORY_ICONS.get(p, '📌')} {p.title()}" for p in priorities[:4]]
        st.sidebar.markdown("**Top interests:** " + ", ".join(icons))

    # Auto-refresh note
    st.sidebar.markdown("---")
    st.sidebar.caption("💡 Refresh the page to see updates from the chat.")


# ---------------------------------------------------------------------------
# Map Tab
# ---------------------------------------------------------------------------

def render_map_tab(data):
    """Render the map overview with route and markers."""
    itinerary = data.get("itinerary", [])

    if not itinerary:
        st.info("No itinerary data yet. The map will appear once your trip plan takes shape.")
        return

    # Check for folium availability
    try:
        import folium
        from streamlit_folium import st_folium
    except ImportError:
        st.warning("Map requires `folium` and `streamlit-folium`. Install with: `pip install folium streamlit-folium`")
        render_text_route(itinerary)
        return

    # Collect valid coordinates
    points = []
    for day in itinerary:
        lat = day.get("lat", 0)
        lng = day.get("lng", 0)
        if lat != 0 and lng != 0:
            points.append({
                "lat": lat,
                "lng": lng,
                "location": day.get("location", ""),
                "country": day.get("country", ""),
                "day": day.get("day", 0),
                "theme": day.get("theme", ""),
            })

    if not points:
        st.info("No location coordinates available yet. Coordinates will be added as the itinerary develops.")
        render_text_route(itinerary)
        return

    # Create map centered on the route
    avg_lat = sum(p["lat"] for p in points) / len(points)
    avg_lng = sum(p["lng"] for p in points) / len(points)
    m = folium.Map(location=[avg_lat, avg_lng], zoom_start=5, tiles="CartoDB positron")

    # Add markers for each unique location
    seen = set()
    for p in points:
        key = (p["lat"], p["lng"])
        if key not in seen:
            seen.add(key)
            # Count days at this location
            days_here = [pp for pp in points if pp["lat"] == p["lat"] and pp["lng"] == p["lng"]]
            day_range = f"Day {days_here[0]['day']}" if len(days_here) == 1 else f"Days {days_here[0]['day']}–{days_here[-1]['day']}"

            folium.Marker(
                [p["lat"], p["lng"]],
                popup=f"<b>{p['location']}</b><br>{p['country']}<br>{day_range}",
                tooltip=f"{p['location']} ({day_range})",
                icon=folium.Icon(color="blue", icon="info-sign"),
            ).add_to(m)

    # Draw route line
    if len(points) > 1:
        route_coords = []
        prev = None
        for p in points:
            coord = [p["lat"], p["lng"]]
            if prev is None or coord != prev:
                route_coords.append(coord)
            prev = coord

        if len(route_coords) > 1:
            folium.PolyLine(
                route_coords,
                weight=3,
                color="#667eea",
                opacity=0.7,
                dash_array="10",
            ).add_to(m)

    # Fit bounds
    if len(seen) > 1:
        all_lats = [p["lat"] for p in points]
        all_lngs = [p["lng"] for p in points]
        m.fit_bounds([[min(all_lats) - 1, min(all_lngs) - 1], [max(all_lats) + 1, max(all_lngs) + 1]])

    st_folium(m, width=None, height=500, use_container_width=True)

    # Route summary below map
    st.markdown("### 📍 Route Summary")
    seen_locations = []
    for day in itinerary:
        loc = day.get("location", "Unknown")
        if not seen_locations or seen_locations[-1]["location"] != loc:
            seen_locations.append({"location": loc, "country": day.get("country", ""), "start_day": day["day"], "end_day": day["day"]})
        else:
            seen_locations[-1]["end_day"] = day["day"]

    cols = st.columns(min(len(seen_locations), 5))
    for i, loc in enumerate(seen_locations):
        col = cols[i % len(cols)]
        days_text = f"Day {loc['start_day']}" if loc["start_day"] == loc["end_day"] else f"Days {loc['start_day']}–{loc['end_day']}"
        nights = loc["end_day"] - loc["start_day"] + 1
        col.markdown(f"**{loc['location']}**")
        col.caption(f"{days_text} ({nights} night{'s' if nights > 1 else ''})")


def render_text_route(itinerary):
    """Fallback text-based route display when map isn't available."""
    st.markdown("### 📍 Route")
    for day in itinerary:
        st.markdown(f"**Day {day.get('day', '?')}** — {day.get('location', 'TBD')}, {day.get('country', '')}")


# ---------------------------------------------------------------------------
# Day-by-Day Tab
# ---------------------------------------------------------------------------

def render_days_tab(data, data_path):
    """Render day-by-day cards with reordering controls."""
    itinerary = data.get("itinerary", [])

    if not itinerary:
        st.info("No itinerary yet. Days will appear here as your trip takes shape.")
        return

    st.markdown("### 📋 Day-by-Day Itinerary")
    st.caption("Use the arrow buttons to reorder days. Changes are saved automatically.")

    for idx, day in enumerate(itinerary):
        day_num = day.get("day", idx + 1)
        location = day.get("location", "TBD")
        country = day.get("country", "")
        date_str = day.get("date", "")
        theme = day.get("theme", "")

        # Header with reorder buttons
        header_cols = st.columns([6, 1, 1])
        with header_cols[0]:
            label = f"Day {day_num}"
            if date_str:
                label += f" — {date_str}"
            label += f" | 📍 {location}"
            if country:
                label += f", {country}"
        with header_cols[1]:
            if idx > 0:
                if st.button("⬆️", key=f"up_{idx}", help="Move this day earlier"):
                    itinerary[idx], itinerary[idx - 1] = itinerary[idx - 1], itinerary[idx]
                    renumber_days(itinerary, data.get("trip_meta", {}).get("dates", {}).get("start", ""))
                    save_data(data, data_path)
                    st.rerun()
        with header_cols[2]:
            if idx < len(itinerary) - 1:
                if st.button("⬇️", key=f"down_{idx}", help="Move this day later"):
                    itinerary[idx], itinerary[idx + 1] = itinerary[idx + 1], itinerary[idx]
                    renumber_days(itinerary, data.get("trip_meta", {}).get("dates", {}).get("start", ""))
                    save_data(data, data_path)
                    st.rerun()

        with st.expander(f"**Day {day_num}** — {location}" + (f" | _{theme}_" if theme else ""), expanded=(idx < 3)):
            render_day_card(day)

        st.markdown("")  # spacing


def render_day_card(day):
    """Render the content of a single day card."""
    # Accommodation
    accom = day.get("accommodation", {})
    if accom and accom.get("name"):
        st.markdown(f"🏨 **{accom['name']}**")
        details = []
        if accom.get("type"):
            details.append(accom["type"].title())
        if accom.get("price_per_night"):
            currency = accom.get("currency", "$")
            details.append(f"~{currency}{accom['price_per_night']}/night")
        if accom.get("neighborhood"):
            details.append(accom["neighborhood"])
        if details:
            st.caption(" · ".join(details))
        if accom.get("notes"):
            st.caption(f"💡 {accom['notes']}")

    # Activities
    activities = day.get("activities", [])
    if activities:
        st.markdown("**Activities:**")
        for act in activities:
            icon = CATEGORY_ICONS.get(act.get("category", ""), "📌")
            time = act.get("time", "")
            name = act.get("name", "")
            duration = act.get("duration", "")
            cost = act.get("cost", "")

            line = f"{icon} **{time}** — {name}"
            extras = []
            if duration:
                extras.append(duration)
            if cost:
                extras.append(cost)
            if act.get("booking_required"):
                extras.append("🎟️ Booking required")
            if extras:
                line += f" _({', '.join(extras)})_"

            st.markdown(line)
            if act.get("description"):
                st.caption(f"    {act['description']}")

    # Meals
    meals = day.get("meals", [])
    if meals:
        st.markdown("**Meals:**")
        for meal in meals:
            meal_type = meal.get("type", "").title()
            name = meal.get("name", "")
            cuisine = meal.get("cuisine", "")
            price = meal.get("price_range", "")
            line = f"🍽️ **{meal_type}:** {name}"
            if cuisine:
                line += f" ({cuisine})"
            if price:
                line += f" — {price}"
            st.markdown(line)
            if meal.get("notes"):
                st.caption(f"    {meal['notes']}")
            if meal.get("reservation_required"):
                st.caption("    📞 Reservation recommended")

    # Transport
    transport = day.get("transport", {})
    if transport and transport.get("details"):
        st.markdown("**Getting here:**")
        st.markdown(f"🚆 {transport['details']}")
        extras = []
        if transport.get("duration"):
            extras.append(f"Duration: {transport['duration']}")
        if transport.get("cost"):
            extras.append(f"Cost: {transport['cost']}")
        if transport.get("booking_required"):
            extras.append("🎟️ Booking required")
        if extras:
            st.caption(" · ".join(extras))
        if transport.get("alternative_times"):
            st.caption(f"    Alternative departures: {', '.join(transport['alternative_times'])}")


def renumber_days(itinerary, start_date_str):
    """Renumber days and recalculate dates after reordering."""
    for i, day in enumerate(itinerary):
        day["day"] = i + 1
        if start_date_str:
            try:
                start = datetime.strptime(start_date_str, "%Y-%m-%d")
                day["date"] = (start + timedelta(days=i)).strftime("%Y-%m-%d")
            except ValueError:
                pass


# ---------------------------------------------------------------------------
# Budget Tab
# ---------------------------------------------------------------------------

def render_budget_tab(data):
    """Render budget breakdown with charts."""
    budget_summary = data.get("budget_summary", {})
    meta = data.get("trip_meta", {})
    budget = meta.get("budget", {})
    itinerary = data.get("itinerary", [])

    if not budget_summary.get("grand_total") and not itinerary:
        st.info("Budget details will appear once the detailed itinerary is built.")
        return

    st.markdown("### 💰 Budget Overview")

    # Try to calculate from itinerary if summary isn't populated
    if not budget_summary.get("grand_total") and itinerary:
        budget_summary = calculate_budget_from_itinerary(itinerary, meta.get("num_travelers", 1))

    currency = budget_summary.get("currency", budget.get("currency", "USD"))

    # Summary metrics
    cols = st.columns(4)
    categories = [
        ("Accommodation", budget_summary.get("accommodation_total", 0)),
        ("Transport", budget_summary.get("transport_total", 0)),
        ("Activities", budget_summary.get("activities_total", 0)),
        ("Food", budget_summary.get("food_total", 0)),
    ]
    for col, (label, val) in zip(cols, categories):
        col.metric(label, f"{currency} {val:,.0f}")

    # Grand total
    total = budget_summary.get("grand_total", sum(v for _, v in categories))
    misc = budget_summary.get("misc_total", 0)

    col1, col2, col3 = st.columns(3)
    col1.metric("Total Estimated", f"{currency} {total + misc:,.0f}")
    if meta.get("num_travelers", 1) > 1:
        pp = budget_summary.get("per_person", (total + misc) / max(meta.get("num_travelers", 1), 1))
        col2.metric("Per Person", f"{currency} {pp:,.0f}")
    if budget.get("max"):
        remaining = budget["max"] - (total + misc)
        col3.metric("vs Budget", f"{currency} {remaining:,.0f}", delta=f"{'Under' if remaining >= 0 else 'Over'} budget")

    # Pie chart
    try:
        import plotly.graph_objects as go

        labels = ["Accommodation", "Transport", "Activities", "Food"]
        values = [budget_summary.get(k, 0) for k in ["accommodation_total", "transport_total", "activities_total", "food_total"]]
        if misc > 0:
            labels.append("Miscellaneous")
            values.append(misc)

        if sum(values) > 0:
            fig = go.Figure(data=[go.Pie(
                labels=labels,
                values=values,
                hole=0.4,
                marker_colors=["#667eea", "#764ba2", "#2ECC71", "#E74C3C", "#95a5a6"],
            )])
            fig.update_layout(
                title="Budget Breakdown",
                height=400,
                margin=dict(t=50, b=0, l=0, r=0),
            )
            st.plotly_chart(fig, use_container_width=True)
    except ImportError:
        st.caption("Install plotly for charts: pip install plotly")

    # Daily spending breakdown
    if itinerary and any(d.get("activities") for d in itinerary):
        st.markdown("### 📊 Daily Spending Estimate")
        try:
            import plotly.graph_objects as go

            days = [f"Day {d['day']}" for d in itinerary]
            accom_costs = []
            activity_costs = []
            food_costs = []
            transport_costs = []

            for day in itinerary:
                accom_costs.append(day.get("accommodation", {}).get("price_per_night", 0))
                act_total = sum(a.get("cost_value", 0) for a in day.get("activities", []))
                activity_costs.append(act_total)
                food_total = sum(m.get("estimated_cost", 0) for m in day.get("meals", []))
                food_costs.append(food_total)
                transport_costs.append(day.get("transport", {}).get("cost_value", 0))

            fig = go.Figure()
            fig.add_trace(go.Bar(name="Accommodation", x=days, y=accom_costs, marker_color="#667eea"))
            fig.add_trace(go.Bar(name="Activities", x=days, y=activity_costs, marker_color="#2ECC71"))
            fig.add_trace(go.Bar(name="Food", x=days, y=food_costs, marker_color="#E74C3C"))
            fig.add_trace(go.Bar(name="Transport", x=days, y=transport_costs, marker_color="#764ba2"))
            fig.update_layout(barmode="stack", height=400, margin=dict(t=30, b=0))
            st.plotly_chart(fig, use_container_width=True)
        except ImportError:
            pass


def calculate_budget_from_itinerary(itinerary, num_travelers):
    """Estimate budget from itinerary details."""
    accom = sum(d.get("accommodation", {}).get("price_per_night", 0) for d in itinerary)
    transport = sum(d.get("transport", {}).get("cost_value", 0) for d in itinerary)
    activities = sum(
        sum(a.get("cost_value", 0) for a in d.get("activities", []))
        for d in itinerary
    )
    food = sum(
        sum(m.get("estimated_cost", 0) for m in d.get("meals", []))
        for d in itinerary
    )
    total = accom + transport + activities + food
    return {
        "accommodation_total": accom,
        "transport_total": transport,
        "activities_total": activities,
        "food_total": food,
        "misc_total": 0,
        "grand_total": total,
        "per_person": total / max(num_travelers, 1),
        "currency": "USD",
    }


# ---------------------------------------------------------------------------
# Packing & Logistics Tab
# ---------------------------------------------------------------------------

def render_packing_tab(data):
    """Render packing list and booking checklist."""
    packing = data.get("packing_list", {})
    checklist = data.get("booking_checklist", [])

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### 🎒 Packing List")
        if not any(packing.get(k) for k in ["essentials", "clothing", "tech", "toiletries", "destination_specific"]):
            st.info("Packing list will be generated with the detailed itinerary.")
        else:
            categories = [
                ("📋 Essentials", "essentials"),
                ("👕 Clothing", "clothing"),
                ("📱 Tech", "tech"),
                ("🧴 Toiletries", "toiletries"),
                ("🌍 Destination-Specific", "destination_specific"),
            ]
            for label, key in categories:
                items = packing.get(key, [])
                if items:
                    st.markdown(f"**{label}**")
                    for item in items:
                        st.checkbox(item, key=f"pack_{key}_{item}", value=False)

    with col2:
        st.markdown("### ✅ Booking Checklist")
        if not checklist:
            st.info("Booking checklist will be generated with the detailed itinerary.")
        else:
            # Group by priority
            high = [c for c in checklist if c.get("priority") == "high"]
            medium = [c for c in checklist if c.get("priority") == "medium"]
            low = [c for c in checklist if c.get("priority") not in ("high", "medium")]

            for label, items in [("🔴 Book Now", high), ("🟡 Book Soon", medium), ("🟢 Book Later", low)]:
                if items:
                    st.markdown(f"**{label}**")
                    for item in items:
                        done = item.get("status") == "booked"
                        text = item.get("item", "")
                        if item.get("deadline"):
                            text += f" (by {item['deadline']})"
                        st.checkbox(text, value=done, key=f"book_{item.get('item', '')}")
                        if item.get("notes"):
                            st.caption(f"  {item['notes']}")


# ---------------------------------------------------------------------------
# Main App
# ---------------------------------------------------------------------------

def main():
    data_path = get_data_path()
    data = load_data(data_path)

    render_sidebar(data)

    # Main content tabs
    tab_map, tab_days, tab_budget, tab_packing = st.tabs([
        "🗺️ Map & Route",
        "📋 Day by Day",
        "💰 Budget",
        "🎒 Packing & Bookings",
    ])

    with tab_map:
        render_map_tab(data)

    with tab_days:
        render_days_tab(data, data_path)

    with tab_budget:
        render_budget_tab(data)

    with tab_packing:
        render_packing_tab(data)


if __name__ == "__main__":
    main()
