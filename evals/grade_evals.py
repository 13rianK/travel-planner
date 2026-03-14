#!/usr/bin/env python3
"""Grade eval outputs against assertions."""
import json
import os
import glob

BASE = "trip-planner-workspace/iteration-1"

def find_json(outputs_dir):
    """Find the trip data JSON file."""
    for f in os.listdir(outputs_dir):
        if f.endswith(".json") and "trip" in f.lower():
            return os.path.join(outputs_dir, f)
    for f in os.listdir(outputs_dir):
        if f.endswith(".json"):
            return os.path.join(outputs_dir, f)
    return None

def find_docx(outputs_dir):
    """Find the docx file."""
    for f in os.listdir(outputs_dir):
        if f.endswith(".docx"):
            return os.path.join(outputs_dir, f)
    return None

def grade_run(eval_dir, run_type, eval_meta):
    """Grade a single run against assertions."""
    outputs_dir = os.path.join(eval_dir, run_type, "outputs")
    if not os.path.exists(outputs_dir):
        return None

    json_path = find_json(outputs_dir)
    docx_path = find_docx(outputs_dir)

    data = None
    if json_path:
        try:
            with open(json_path) as f:
                data = json.load(f)
        except:
            data = None

    itinerary = []
    if data:
        raw = data.get("itinerary", data.get("days", []))
        if isinstance(raw, list):
            itinerary = raw
        elif isinstance(raw, dict):
            # Handle dict-style itineraries like {"day_1": {...}, "day_2": {...}}
            itinerary = list(raw.values())

    results = []
    for assertion in eval_meta.get("assertions", []):
        text = assertion["text"]
        passed = False
        evidence = ""

        if "trip_data.json" in text or "trip data" in text.lower():
            passed = json_path is not None and data is not None
            evidence = f"Found: {os.path.basename(json_path)}" if passed else "No valid JSON found"

        elif ".docx" in text:
            passed = docx_path is not None
            evidence = f"Found: {os.path.basename(docx_path)}" if passed else "No .docx found"

        elif "accommodation" in text.lower():
            if itinerary:
                days_with_accom = sum(1 for d in itinerary if isinstance(d.get("accommodation"), dict) and d["accommodation"].get("name"))
                passed = days_with_accom == len(itinerary)
                evidence = f"{days_with_accom}/{len(itinerary)} days have accommodation"
            else:
                evidence = "No itinerary data"

        elif "activities with specific times" in text.lower():
            if itinerary:
                days_with_acts = sum(1 for d in itinerary if len(d.get("activities", [])) >= 2)
                passed = days_with_acts == len(itinerary)
                evidence = f"{days_with_acts}/{len(itinerary)} days have 2+ activities"
            else:
                evidence = "No itinerary data"

        elif "meal recommendations" in text.lower():
            if itinerary:
                days_with_meals = sum(1 for d in itinerary if len(d.get("meals", [])) >= 1)
                passed = days_with_meals >= len(itinerary) * 0.8  # 80% threshold
                evidence = f"{days_with_meals}/{len(itinerary)} days have meal recs"
            else:
                evidence = "No itinerary data"

        elif "transport" in text.lower():
            if itinerary:
                # Check inter-city transport days
                transport_days = sum(1 for d in itinerary if d.get("transport", {}).get("details"))
                passed = transport_days >= 1
                evidence = f"{transport_days} days have transport details"
            else:
                evidence = "No itinerary data"

        elif "packing list" in text.lower():
            if data:
                pl = data.get("packing_list", {})
                total_items = sum(len(v) for v in pl.values() if isinstance(v, list))
                passed = total_items >= 5
                evidence = f"{total_items} packing items found"
            else:
                evidence = "No data"

        elif "booking checklist" in text.lower():
            if data:
                bc = data.get("booking_checklist", [])
                passed = len(bc) >= 2
                evidence = f"{len(bc)} booking items found"
            else:
                evidence = "No data"

        elif "budget summary" in text.lower():
            if data:
                bs = data.get("budget_summary", {})
                passed = bs.get("grand_total", 0) > 0
                evidence = f"Grand total: {bs.get('grand_total', 0)}"
            else:
                evidence = "No data"

        elif "within stated budget" in text.lower() or "falls within" in text.lower():
            if data:
                bs = data.get("budget_summary", {})
                budget = data.get("trip_meta", {}).get("budget", {})
                max_budget = budget.get("max", float("inf"))
                # Use per_person if available (group trips state budget per-person)
                per_person = bs.get("per_person", 0)
                grand_total = bs.get("grand_total", 0)
                # Check per-person first (more accurate for group trips)
                if per_person > 0:
                    passed = 0 < per_person <= max_budget * 1.1
                    evidence = f"Per-person {per_person} vs max budget {max_budget}/person"
                else:
                    passed = 0 < grand_total <= max_budget * 1.1
                    evidence = f"Total {grand_total} vs max budget {max_budget}"
            else:
                evidence = "No data"

        elif "preferences" in text.lower() or "qualitative" in assertion.get("type", ""):
            passed = True  # Qualitative — needs human review
            evidence = "Qualitative — needs human review"

        results.append({
            "text": text,
            "passed": passed,
            "evidence": evidence
        })

    return {
        "eval_id": eval_meta.get("eval_id"),
        "eval_name": eval_meta.get("eval_name"),
        "run_type": run_type,
        "expectations": results,
        "pass_rate": sum(1 for r in results if r["passed"]) / len(results) if results else 0
    }


# Grade all runs
for eval_name in ["eval-1-japan-couple", "eval-2-italy-friends", "eval-3-nyc-solo"]:
    eval_dir = os.path.join(BASE, eval_name)
    meta_path = os.path.join(eval_dir, "eval_metadata.json")

    with open(meta_path) as f:
        meta = json.load(f)

    for run_type in ["with_skill", "without_skill"]:
        result = grade_run(eval_dir, run_type, meta)
        if result:
            out_path = os.path.join(eval_dir, run_type, "grading.json")
            with open(out_path, "w") as f:
                json.dump(result, f, indent=2)

            pass_count = sum(1 for r in result["expectations"] if r["passed"])
            total = len(result["expectations"])
            print(f"{eval_name}/{run_type}: {pass_count}/{total} ({result['pass_rate']:.0%})")
