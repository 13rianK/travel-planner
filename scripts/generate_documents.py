#!/usr/bin/env python3
"""
Generate .docx and .pdf trip itinerary documents from trip_data.json.

Usage:
    python generate_documents.py --data trip_data.json --output-dir ./output

Produces:
    - [TripName]_Itinerary.docx
    - [TripName]_Itinerary.pdf (via LibreOffice conversion)
"""

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime

try:
    from docx import Document
    from docx.shared import Inches, Pt, Cm, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.section import WD_ORIENT
except ImportError:
    print("ERROR: python-docx is required. Install with: pip install python-docx --break-system-packages")
    sys.exit(1)


# ---------------------------------------------------------------------------
# Styling Constants
# ---------------------------------------------------------------------------

COLOR_PRIMARY = RGBColor(0x66, 0x7E, 0xEA)     # Blue-purple
COLOR_SECONDARY = RGBColor(0x76, 0x4B, 0xA2)    # Purple
COLOR_DARK = RGBColor(0x2C, 0x3E, 0x50)         # Dark slate
COLOR_LIGHT_BG = RGBColor(0xF8, 0xF9, 0xFA)     # Light gray bg
COLOR_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
COLOR_TEXT = RGBColor(0x33, 0x33, 0x33)

FONT_NAME = "Calibri"


def add_hyperlink(paragraph, text, url):
    """Add a clickable hyperlink to a paragraph. Returns the run for further styling."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    # Create the relationship
    part = paragraph.part
    r_id = part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)

    # Build the hyperlink XML element
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)

    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")

    # Blue underlined style
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "4472C4")
    rPr.append(color)
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rPr.append(u)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "20")  # 10pt
    rPr.append(sz)
    font_el = OxmlElement("w:rFonts")
    font_el.set(qn("w:ascii"), FONT_NAME)
    font_el.set(qn("w:hAnsi"), FONT_NAME)
    rPr.append(font_el)

    new_run.append(rPr)
    new_run.text = text
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def add_spacer(doc, pt=6):
    """Add a small vertical spacer paragraph after a table or section."""
    p = doc.add_paragraph("")
    p.paragraph_format.space_before = Pt(pt)
    p.paragraph_format.space_after = Pt(pt)


def style_doc(doc):
    """Apply consistent styling to the document."""
    style = doc.styles["Normal"]
    style.font.name = FONT_NAME
    style.font.size = Pt(11)
    style.font.color.rgb = COLOR_TEXT
    style.paragraph_format.space_after = Pt(6)

    for level, size, color in [("Heading 1", 22, COLOR_PRIMARY), ("Heading 2", 16, COLOR_SECONDARY), ("Heading 3", 13, COLOR_DARK)]:
        h = doc.styles[level]
        h.font.name = FONT_NAME
        h.font.size = Pt(size)
        h.font.color.rgb = color
        h.font.bold = True
        h.paragraph_format.space_before = Pt(18)
        h.paragraph_format.space_after = Pt(8)


def add_table(doc, headers, rows, col_widths=None):
    """Add a styled table to the document."""
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"

    # Header row
    hdr = table.rows[0]
    for i, text in enumerate(headers):
        cell = hdr.cells[i]
        cell.text = text
        for paragraph in cell.paragraphs:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
            for run in paragraph.runs:
                run.bold = True
                run.font.size = Pt(10)
                run.font.name = FONT_NAME
                run.font.color.rgb = COLOR_WHITE
        # Header background
        shading = cell._element
        from docx.oxml.ns import qn
        shading_elm = shading.find(qn("w:tcPr"))
        if shading_elm is None:
            from docx.oxml import OxmlElement
            shading_elm = OxmlElement("w:tcPr")
            shading.insert(0, shading_elm)
        shd = shading_elm.find(qn("w:shd"))
        if shd is None:
            from docx.oxml import OxmlElement
            shd = OxmlElement("w:shd")
            shading_elm.append(shd)
        shd.set(qn("w:fill"), "667EEA")
        shd.set(qn("w:val"), "clear")

    # Data rows
    for row_data in rows:
        row = table.add_row()
        for i, text in enumerate(row_data):
            cell = row.cells[i]
            cell.text = str(text)
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(10)
                    run.font.name = FONT_NAME

    # Set column widths if provided
    if col_widths:
        for row in table.rows:
            for i, width in enumerate(col_widths):
                if i < len(row.cells):
                    row.cells[i].width = Inches(width)

    return table


# ---------------------------------------------------------------------------
# Document Sections
# ---------------------------------------------------------------------------

def add_cover_page(doc, meta):
    """Create the cover/title page."""
    # Add some spacing
    for _ in range(6):
        doc.add_paragraph("")

    # Trip name
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(meta.get("name", "My Trip"))
    run.font.size = Pt(36)
    run.font.color.rgb = COLOR_PRIMARY
    run.bold = True
    run.font.name = FONT_NAME

    # Dates
    dates = meta.get("dates", {})
    if dates.get("start") and dates.get("end"):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(f"{dates['start']}  to  {dates['end']}")
        run.font.size = Pt(16)
        run.font.color.rgb = COLOR_DARK
        run.font.name = FONT_NAME

    # Travelers
    travelers = meta.get("travelers", [])
    if travelers:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(", ".join(travelers))
        run.font.size = Pt(14)
        run.font.color.rgb = COLOR_SECONDARY
        run.font.name = FONT_NAME

    # Decorative line
    doc.add_paragraph("")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("━" * 40)
    run.font.color.rgb = COLOR_PRIMARY

    doc.add_page_break()


def add_overview(doc, data):
    """Add trip overview section."""
    doc.add_heading("Trip Overview", level=1)

    meta = data.get("trip_meta", {})
    itinerary = data.get("itinerary", [])
    prefs = data.get("preferences", {})

    # Quick stats
    locations = list(dict.fromkeys(d.get("location", "") for d in itinerary))
    countries = list(dict.fromkeys(d.get("country", "") for d in itinerary))

    stats = [
        ["Duration", f"{len(itinerary)} days"],
        ["Destinations", ", ".join(locations)],
    ]
    if len(countries) > 1:
        stats.append(["Countries", ", ".join(countries)])
    if meta.get("num_travelers"):
        stats.append(["Travelers", str(meta["num_travelers"])])
    budget = meta.get("budget", {})
    if budget.get("max"):
        currency = budget.get("currency", "USD")
        stats.append(["Budget", f"{currency} {budget.get('min', 0):,.0f} – {budget['max']:,.0f}"])

    add_table(doc, ["Detail", "Info"], stats, col_widths=[2.0, 4.5])
    add_spacer(doc)

    # Preferences summary
    doc.add_heading("Travel Preferences", level=2)
    if prefs.get("accommodation"):
        doc.add_paragraph(f"Accommodation: {prefs['accommodation'].title()}")
    if prefs.get("energy_level"):
        doc.add_paragraph(f"Energy Level: {prefs['energy_level'].title()}")
    if prefs.get("activity_priorities"):
        doc.add_paragraph(f"Top Interests: {', '.join(p.title() for p in prefs['activity_priorities'])}")

    doc.add_page_break()


def add_day_overview(doc, itinerary):
    """Add a quick-reference day-by-day overview table."""
    doc.add_heading("Day-by-Day Overview", level=1)
    doc.add_paragraph("A quick reference for your trip at a glance.")

    rows = []
    for day in itinerary:
        day_num = f"Day {day.get('day', '?')}"
        date_str = day.get("date", "")
        location = day.get("location", "TBD")
        country = day.get("country", "")
        loc_str = f"{location}, {country}" if country else location
        theme = day.get("theme", "")
        rows.append([day_num, date_str, loc_str, theme])

    add_table(doc, ["Day", "Date", "Location", "Theme / Main Activity"],
              rows, col_widths=[0.7, 1.2, 2.0, 3.0])
    add_spacer(doc)
    doc.add_page_break()


def add_day_section(doc, day):
    """Add a single day's detailed itinerary."""
    day_num = day.get("day", "?")
    location = day.get("location", "TBD")
    country = day.get("country", "")
    date_str = day.get("date", "")
    theme = day.get("theme", "")

    # Day heading
    heading_text = f"Day {day_num}"
    if date_str:
        heading_text += f" — {date_str}"
    heading_text += f" | {location}"
    if country:
        heading_text += f", {country}"
    doc.add_heading(heading_text, level=1)

    if theme:
        p = doc.add_paragraph()
        run = p.add_run(theme)
        run.italic = True
        run.font.color.rgb = COLOR_SECONDARY

    # Transport (how to get here)
    transport = day.get("transport", {})
    if transport and transport.get("details"):
        doc.add_heading("Getting Here", level=3)
        doc.add_paragraph(transport["details"])
        details = []
        if transport.get("duration"):
            details.append(f"Duration: {transport['duration']}")
        if transport.get("cost"):
            details.append(f"Cost: {transport['cost']}")
        if transport.get("booking_required"):
            details.append("Booking required")
        if details:
            doc.add_paragraph(" | ".join(details))
        if transport.get("alternative_times"):
            doc.add_paragraph(f"Alternative departures: {', '.join(transport['alternative_times'])}")
        if transport.get("notes"):
            doc.add_paragraph(transport["notes"])

    # Accommodation
    accom = day.get("accommodation", {})
    if accom and accom.get("name"):
        doc.add_heading("Accommodation", level=3)
        p = doc.add_paragraph()
        run = p.add_run(accom["name"])
        run.bold = True
        details = []
        if accom.get("type"):
            details.append(accom["type"].title())
        if accom.get("price_per_night"):
            currency = accom.get("currency", "$")
            details.append(f"~{currency}{accom['price_per_night']}/night")
        if accom.get("neighborhood"):
            details.append(accom["neighborhood"])
        if details:
            doc.add_paragraph(" · ".join(details))
        if accom.get("notes"):
            doc.add_paragraph(accom["notes"])
        if accom.get("booking_platform"):
            doc.add_paragraph(f"Book via: {accom['booking_platform']}")

    # Activities
    activities = day.get("activities", [])
    if activities:
        doc.add_heading("Activities", level=3)
        rows = []
        for act in activities:
            time = act.get("time", "")
            name = act.get("name", "")
            duration = act.get("duration", "")
            cost = act.get("cost", "Free")
            booking = "Yes" if act.get("booking_required") else "No"
            rows.append([time, name, duration, cost, booking])

        add_table(doc, ["Time", "Activity", "Duration", "Cost", "Book?"],
                  rows, col_widths=[1.0, 2.5, 1.0, 0.8, 0.7])
        add_spacer(doc)

        # Activity descriptions with links
        for act in activities:
            if act.get("description"):
                p = doc.add_paragraph()
                run = p.add_run(f"{act.get('name', '')}: ")
                run.bold = True
                run.font.size = Pt(10)
                run.font.name = FONT_NAME
                desc_run = p.add_run(act["description"])
                desc_run.font.size = Pt(10)
                desc_run.font.name = FONT_NAME
                # Add link if URL provided
                url = act.get("url", "")
                if url:
                    p.add_run("  ").font.size = Pt(10)
                    add_hyperlink(p, "More info →", url)

    # Meals
    meals = day.get("meals", [])
    if meals:
        doc.add_heading("Dining", level=3)
        rows = []
        for meal in meals:
            meal_type = meal.get("type", "").title()
            name = meal.get("name", "")
            cuisine = meal.get("cuisine", "")
            price = meal.get("price_range", "")
            reservation = "Yes" if meal.get("reservation_required") else "No"
            rows.append([meal_type, name, cuisine, price, reservation])

        add_table(doc, ["Meal", "Restaurant", "Cuisine", "Price", "Reserve?"],
                  rows, col_widths=[1.0, 2.0, 1.2, 0.8, 1.0])
        add_spacer(doc)

        for meal in meals:
            if meal.get("notes") or meal.get("url"):
                p = doc.add_paragraph()
                run = p.add_run(f"{meal.get('type', '').title()} — {meal.get('name', '')}: ")
                run.bold = True
                run.font.size = Pt(10)
                run.font.name = FONT_NAME
                if meal.get("notes"):
                    notes_run = p.add_run(meal["notes"])
                    notes_run.font.size = Pt(10)
                    notes_run.font.name = FONT_NAME
                url = meal.get("url", "")
                if url:
                    p.add_run("  ").font.size = Pt(10)
                    add_hyperlink(p, "Map →", url)
            # Backup restaurants
            alternatives = meal.get("alternatives", [])
            if alternatives:
                p = doc.add_paragraph()
                run = p.add_run(f"  Backup options: ")
                run.font.size = Pt(9)
                run.font.name = FONT_NAME
                run.font.color.rgb = COLOR_DARK
                run.italic = True
                for j, alt in enumerate(alternatives):
                    if j > 0:
                        sep = p.add_run(" · ")
                        sep.font.size = Pt(9)
                        sep.font.name = FONT_NAME
                    alt_name = alt.get("name", "")
                    alt_url = alt.get("url", "")
                    alt_note = alt.get("note", "")
                    if alt_url:
                        add_hyperlink(p, alt_name, alt_url)
                    else:
                        r = p.add_run(alt_name)
                        r.font.size = Pt(9)
                        r.font.name = FONT_NAME
                    if alt_note:
                        r = p.add_run(f" ({alt_note})")
                        r.font.size = Pt(9)
                        r.font.name = FONT_NAME
                        r.font.color.rgb = COLOR_DARK


def add_packing_list(doc, packing):
    """Add packing list section."""
    doc.add_page_break()
    doc.add_heading("Packing List", level=1)

    categories = [
        ("Essentials", "essentials"),
        ("Clothing", "clothing"),
        ("Tech & Electronics", "tech"),
        ("Toiletries", "toiletries"),
        ("Destination-Specific", "destination_specific"),
    ]

    for label, key in categories:
        items = packing.get(key, [])
        if items:
            doc.add_heading(label, level=2)
            for item in items:
                p = doc.add_paragraph(style="List Bullet")
                p.text = item


def add_booking_checklist(doc, checklist):
    """Add booking checklist section."""
    if not checklist:
        return

    doc.add_heading("Booking Checklist", level=1)

    rows = []
    for item in checklist:
        rows.append([
            item.get("item", ""),
            item.get("deadline", ""),
            item.get("priority", "").title(),
            item.get("status", "pending").title(),
            item.get("notes", ""),
        ])

    add_table(doc, ["Item", "Deadline", "Priority", "Status", "Notes"],
              rows, col_widths=[2.0, 1.0, 0.8, 0.8, 2.0])
    add_spacer(doc)


def add_key_reservations(doc, checklist):
    """Add a prominent key reservations summary near the top of the document."""
    if not checklist:
        return

    # Filter to high-priority items only
    high_priority = [item for item in checklist if item.get("priority", "").lower() == "high"]
    if not high_priority:
        high_priority = checklist[:5]  # fallback: first 5 items

    doc.add_heading("Key Reservations — Book These First", level=1)
    doc.add_paragraph("These items require advance booking. Don't wait — popular options sell out.")

    rows = []
    for item in high_priority:
        rows.append([
            item.get("item", ""),
            item.get("deadline", ""),
            item.get("notes", ""),
        ])

    add_table(doc, ["What to Book", "When", "Notes"],
              rows, col_widths=[2.5, 1.2, 3.3])
    add_spacer(doc)
    doc.add_page_break()


def add_swappable_activities(doc, swappable):
    """Add a section of activities not included but worth considering."""
    if not swappable:
        return

    doc.add_page_break()
    doc.add_heading("Activities Not Included — But Worth Swapping In", level=1)
    doc.add_paragraph(
        "These didn't make the final itinerary, but any of them could replace a scheduled "
        "activity if your interests shift or plans change."
    )

    for act in swappable:
        doc.add_heading(act.get("name", "Activity"), level=3)
        p = doc.add_paragraph()
        desc_run = p.add_run(act.get("description", ""))
        desc_run.font.size = Pt(10)
        desc_run.font.name = FONT_NAME

        url = act.get("url", "")
        if url:
            p.add_run("  ").font.size = Pt(10)
            add_hyperlink(p, "More info →", url)

        details = []
        if act.get("duration"):
            details.append(f"Duration: {act['duration']}")
        if act.get("cost"):
            details.append(f"Cost: {act['cost']}")
        if act.get("replaces"):
            details.append(f"Could replace: {act['replaces']}")
        if details:
            p2 = doc.add_paragraph(" · ".join(details))
            for run in p2.runs:
                run.font.size = Pt(10)
                run.font.name = FONT_NAME
                run.font.color.rgb = COLOR_DARK


def add_rain_contingency(doc, rain_alts):
    """Add rain contingency plan section."""
    if not rain_alts:
        return

    doc.add_page_break()
    doc.add_heading("Rain Contingency Plan", level=1)
    doc.add_paragraph(
        "Weather happens. Here are indoor alternatives you can swap in if it rains."
    )

    for city_block in rain_alts:
        city = city_block.get("city", "")
        activities = city_block.get("activities", [])
        if not activities:
            continue

        doc.add_heading(city, level=2)
        rows = []
        for act in activities:
            name = act.get("name", "")
            desc = act.get("description", "")
            days = act.get("replaces_days", [])
            days_str = ", ".join(f"Day {d}" for d in days) if days else "Any"
            rows.append([name, desc, days_str])

        add_table(doc, ["Activity", "Description", "Good For"],
                  rows, col_widths=[2.0, 3.5, 1.5])
        add_spacer(doc)

        # Add links below table
        for act in activities:
            url = act.get("url", "")
            if url:
                p = doc.add_paragraph()
                run = p.add_run(f"{act.get('name', '')}: ")
                run.bold = True
                run.font.size = Pt(9)
                run.font.name = FONT_NAME
                add_hyperlink(p, "More info →", url)


def add_arrival_guide(doc, guide):
    """Add arrival survival guide section."""
    if not guide:
        return

    doc.add_page_break()
    doc.add_heading("Arrival Survival Guide", level=1)
    doc.add_paragraph("Everything you need for a smooth first day on the ground.")

    sections = [
        ("Getting to Your Hotel", "airport_to_hotel"),
        ("Transit Card", "transit_card"),
        ("Cash & ATMs", "atm_cash"),
        ("Phone & Internet", "sim_options"),
        ("Luggage Forwarding", "luggage_forwarding"),
    ]

    for title, key in sections:
        content = guide.get(key, "")
        if content:
            doc.add_heading(title, level=3)
            doc.add_paragraph(content)

    # Key phrases
    phrases = guide.get("key_phrases", [])
    if phrases:
        doc.add_heading("Key Phrases", level=3)
        rows = []
        for phrase in phrases:
            rows.append([
                phrase.get("english", ""),
                phrase.get("local", ""),
                phrase.get("pronunciation", ""),
            ])
        add_table(doc, ["English", "Local", "Pronunciation"],
                  rows, col_widths=[2.0, 2.5, 2.5])
        add_spacer(doc)


def add_cultural_tips(doc, tips):
    """Add cultural tips section."""
    if not tips:
        return

    doc.add_page_break()
    doc.add_heading("Cultural Tips & Local Know-How", level=1)
    doc.add_paragraph("Understanding local customs will enrich your experience and help you navigate with confidence.")

    for category_block in tips:
        category = category_block.get("category", "Tips")
        tip_list = category_block.get("tips", [])
        if not tip_list:
            continue

        doc.add_heading(category, level=2)
        for tip in tip_list:
            p = doc.add_paragraph(style="List Bullet")
            p.text = tip


def add_budget_summary(doc, budget_summary, meta):
    """Add budget summary section."""
    if not budget_summary.get("grand_total"):
        return

    doc.add_heading("Budget Summary", level=1)

    currency = budget_summary.get("currency", "USD")
    rows = [
        ["Accommodation", f"{currency} {budget_summary.get('accommodation_total', 0):,.0f}"],
        ["Transport", f"{currency} {budget_summary.get('transport_total', 0):,.0f}"],
        ["Activities", f"{currency} {budget_summary.get('activities_total', 0):,.0f}"],
        ["Food & Dining", f"{currency} {budget_summary.get('food_total', 0):,.0f}"],
        ["Miscellaneous", f"{currency} {budget_summary.get('misc_total', 0):,.0f}"],
    ]

    total = budget_summary.get("grand_total", 0)
    rows.append(["TOTAL", f"{currency} {total:,.0f}"])

    if meta.get("num_travelers", 1) > 1:
        pp = budget_summary.get("per_person", total / max(meta.get("num_travelers", 1), 1))
        rows.append(["Per Person", f"{currency} {pp:,.0f}"])

    add_table(doc, ["Category", "Estimated Cost"], rows, col_widths=[3.0, 3.0])
    add_spacer(doc)

    # Budget comparison
    budget = meta.get("budget", {})
    if budget.get("max"):
        doc.add_paragraph("")
        diff = budget["max"] - total
        if diff >= 0:
            doc.add_paragraph(f"This estimate is {currency} {diff:,.0f} under your maximum budget of {currency} {budget['max']:,.0f}.")
        else:
            doc.add_paragraph(f"This estimate is {currency} {abs(diff):,.0f} over your maximum budget of {currency} {budget['max']:,.0f}. Consider adjusting accommodation or activity choices to reduce costs.")


def add_emergency_info(doc):
    """Add emergency information section."""
    doc.add_page_break()
    doc.add_heading("Emergency Information", level=1)

    doc.add_paragraph("Keep this information accessible during your trip.")
    doc.add_paragraph("")

    rows = [
        ["Local Emergency Number", "Research for each destination (112 in EU, 110/119 in Japan, 911 in US, etc.)"],
        ["Nearest Embassy/Consulate", "Look up before departure for each country"],
        ["Travel Insurance", "Policy number and 24/7 helpline"],
        ["Bank/Credit Card", "International helpline for lost/stolen cards"],
        ["Accommodation Contact", "Phone numbers for each hotel/Airbnb host"],
        ["Emergency Contact at Home", "Name and phone number"],
    ]

    add_table(doc, ["Contact", "Details"], rows, col_widths=[2.5, 4.0])
    add_spacer(doc)
    doc.add_paragraph("Tip: Take photos of your passport, travel insurance, and booking confirmations. Store them in a cloud service accessible from any device.")


# ---------------------------------------------------------------------------
# Main Generation
# ---------------------------------------------------------------------------

def generate_docx(data, output_path):
    """Generate the complete .docx document."""
    doc = Document()
    style_doc(doc)

    meta = data.get("trip_meta", {})
    itinerary = data.get("itinerary", [])

    # Cover page
    add_cover_page(doc, meta)

    # Overview
    add_overview(doc, data)

    # Key reservations summary (prominent, early placement)
    add_key_reservations(doc, data.get("booking_checklist", []))

    # Day-by-day overview (quick reference table)
    if itinerary:
        add_day_overview(doc, itinerary)

    # Day-by-day itinerary
    for i, day in enumerate(itinerary):
        if i > 0:
            doc.add_page_break()
        add_day_section(doc, day)

    # Swappable activities (not included but worth considering)
    add_swappable_activities(doc, data.get("swappable_activities", []))

    # Rain contingency
    add_rain_contingency(doc, data.get("rain_alternatives", []))

    # Arrival survival guide
    add_arrival_guide(doc, data.get("arrival_guide", {}))

    # Cultural tips
    add_cultural_tips(doc, data.get("cultural_tips", []))

    # Packing list
    add_packing_list(doc, data.get("packing_list", {}))

    # Booking checklist (full version)
    doc.add_page_break()
    add_booking_checklist(doc, data.get("booking_checklist", []))

    # Budget summary
    doc.add_page_break()
    add_budget_summary(doc, data.get("budget_summary", {}), meta)

    # Emergency info
    add_emergency_info(doc)

    doc.save(output_path)
    print(f"Created: {output_path}")
    return output_path


def convert_to_pdf(docx_path, output_dir):
    """Convert .docx to .pdf using LibreOffice."""
    try:
        # Try the soffice.py wrapper first (if available from the docx skill)
        soffice_wrapper = os.path.join(os.path.dirname(__file__), "..", "..", "docx", "scripts", "office", "soffice.py")
        if os.path.exists(soffice_wrapper):
            result = subprocess.run(
                ["python", soffice_wrapper, "--headless", "--convert-to", "pdf", "--outdir", output_dir, docx_path],
                capture_output=True, text=True, timeout=120,
            )
        else:
            # Direct LibreOffice call
            result = subprocess.run(
                ["soffice", "--headless", "--convert-to", "pdf", "--outdir", output_dir, docx_path],
                capture_output=True, text=True, timeout=120,
            )

        if result.returncode == 0:
            pdf_name = os.path.splitext(os.path.basename(docx_path))[0] + ".pdf"
            pdf_path = os.path.join(output_dir, pdf_name)
            if os.path.exists(pdf_path):
                print(f"Created: {pdf_path}")
                return pdf_path

        print(f"LibreOffice conversion output: {result.stdout} {result.stderr}")

    except FileNotFoundError:
        print("LibreOffice not found. Trying alternative PDF generation...")
    except subprocess.TimeoutExpired:
        print("LibreOffice conversion timed out.")

    # Fallback: try using the docx skill's soffice.py approach
    try:
        result = subprocess.run(
            ["libreoffice", "--headless", "--convert-to", "pdf", "--outdir", output_dir, docx_path],
            capture_output=True, text=True, timeout=120,
        )
        if result.returncode == 0:
            pdf_name = os.path.splitext(os.path.basename(docx_path))[0] + ".pdf"
            pdf_path = os.path.join(output_dir, pdf_name)
            if os.path.exists(pdf_path):
                print(f"Created: {pdf_path}")
                return pdf_path
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    print("WARNING: Could not generate PDF. The .docx file was created successfully.")
    return None


def main():
    parser = argparse.ArgumentParser(description="Generate trip itinerary documents")
    parser.add_argument("--data", required=True, help="Path to trip_data.json")
    parser.add_argument("--output-dir", default=".", help="Output directory for documents")
    args = parser.parse_args()

    # Load data
    with open(args.data, "r") as f:
        data = json.load(f)

    os.makedirs(args.output_dir, exist_ok=True)

    # Generate filename from trip name
    trip_name = data.get("trip_meta", {}).get("name", "Trip")
    safe_name = "".join(c if c.isalnum() or c in " -_" else "" for c in trip_name).strip().replace(" ", "_")
    if not safe_name:
        safe_name = "Trip_Itinerary"

    docx_filename = f"{safe_name}_Itinerary.docx"
    docx_path = os.path.join(args.output_dir, docx_filename)

    # Generate .docx
    generate_docx(data, docx_path)

    # Convert to PDF
    convert_to_pdf(docx_path, args.output_dir)

    print("\nDocument generation complete!")


if __name__ == "__main__":
    main()
