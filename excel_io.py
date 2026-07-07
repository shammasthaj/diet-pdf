"""Excel import/export for diet plan data."""

from __future__ import annotations

import io
from datetime import date
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

BASE_DIR = Path(__file__).resolve().parent

# Sheet names
SHEET_INFO = "Client Info"
SHEET_MEALS = "Meal Plan"
SHEET_NOTES = "Guidelines"

# Info sheet fields (field key -> label)
INFO_FIELDS = [
    ("brand_name", "Brand / Studio Name"),
    ("name", "Client Name *"),
    ("date", "Date (YYYY-MM-DD)"),
    ("coach_name", "Coach Name"),
    ("goal", "Goal"),
    ("plan_duration", "Plan Duration"),
    ("calories", "Daily Calories"),
    ("protein_g", "Protein (g)"),
    ("carbs_g", "Carbs (g)"),
    ("fat_g", "Fat (g)"),
    ("fiber_g", "Fiber (g)"),
    ("water_l", "Water (L)"),
    ("disclaimer", "Disclaimer"),
]

MEAL_HEADERS = [
    "Meal Name",
    "Time",
    "Food",
    "Portion",
    "Calories",
    "Protein (g)",
    "Carbs (g)",
    "Fat (g)",
    "Meal Notes",
]

NOTES_HEADERS = ["Type", "Content"]

# Styling
NAVY = "1A1A2E"
GOLD = "C9A962"
CREAM = "FAF7F2"
HEADER_FONT = Font(name="Arial", bold=True, color="FFFFFF", size=11)
TITLE_FONT = Font(name="Arial", bold=True, color=NAVY, size=14)
LABEL_FONT = Font(name="Arial", bold=True, color=NAVY, size=10)
BODY_FONT = Font(name="Arial", size=10)
THIN = Side(style="thin", color=GOLD)
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HEADER_FILL = PatternFill("solid", fgColor=NAVY)
CREAM_FILL = PatternFill("solid", fgColor=CREAM)


def _num(value: Any) -> float:
    if value is None or value == "":
        return 0.0
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _str(value: Any) -> str:
    if value is None:
        return ""
    if hasattr(value, "strftime"):
        return value.strftime("%Y-%m-%d")
    return str(value).strip()


def _style_header_row(ws, row: int, cols: int) -> None:
    for col in range(1, cols + 1):
        cell = ws.cell(row=row, column=col)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER


def _auto_width(ws, min_width: int = 10, max_width: int = 40) -> None:
    for col_cells in ws.columns:
        length = min_width
        col_letter = get_column_letter(col_cells[0].column)
        for cell in col_cells:
            if cell.value:
                length = max(length, min(len(str(cell.value)) + 2, max_width))
        ws.column_dimensions[col_letter].width = length


def validate_plan_data(data: dict[str, Any]) -> None:
    if not data.get("client", {}).get("name", "").strip():
        raise ValueError("Client Name is required in the 'Client Info' sheet.")
    if not data.get("meals"):
        raise ValueError("At least one food item is required in the 'Meal Plan' sheet.")


def parse_excel(source: str | Path | bytes) -> dict[str, Any]:
    """Read an Excel workbook and return diet plan data."""
    if isinstance(source, bytes):
        wb = load_workbook(io.BytesIO(source), data_only=True)
    else:
        wb = load_workbook(source, data_only=True)

    data: dict[str, Any] = {
        "client": {},
        "macros": {},
        "meals": [],
        "guidelines": [],
        "supplements": [],
        "disclaimer": "",
    }

    # --- Client Info sheet ---
    if SHEET_INFO in wb.sheetnames:
        ws = wb[SHEET_INFO]
        field_map = {label: key for key, label in INFO_FIELDS}
        macro_keys = {"calories", "protein_g", "carbs_g", "fat_g", "fiber_g", "water_l"}

        for row in ws.iter_rows(min_row=2, values_only=True):
            if not row or not row[0]:
                continue
            label = _str(row[0])
            value = row[1] if len(row) > 1 else ""
            key = field_map.get(label)
            if not key:
                continue
            if key == "disclaimer":
                data["disclaimer"] = _str(value)
            elif key in macro_keys:
                data["macros"][key] = _num(value) if key != "calories" else int(_num(value))
            elif key == "name":
                data["client"]["name"] = _str(value)
            else:
                data["client"][key] = _str(value) if key != "date" else (_str(value) or date.today().isoformat())

    if not data["client"].get("date"):
        data["client"]["date"] = date.today().isoformat()

    # --- Meal Plan sheet ---
    if SHEET_MEALS in wb.sheetnames:
        ws = wb[SHEET_MEALS]
        meals_order: list[str] = []
        meals_map: dict[str, dict] = {}

        for row in ws.iter_rows(min_row=2, values_only=True):
            if not row:
                continue
            meal_name = _str(row[0]) if len(row) > 0 else ""
            food = _str(row[2]) if len(row) > 2 else ""
            if not meal_name and not food:
                continue
            if not food:
                continue
            if not meal_name:
                meal_name = meals_order[-1] if meals_order else "Meal"

            if meal_name not in meals_map:
                meals_map[meal_name] = {"name": meal_name, "time": "", "items": [], "notes": ""}
                meals_order.append(meal_name)

            meal = meals_map[meal_name]
            if len(row) > 1 and _str(row[1]):
                meal["time"] = _str(row[1])
            if len(row) > 8 and _str(row[8]):
                meal["notes"] = _str(row[8])

            meal["items"].append({
                "food": food,
                "portion": _str(row[3]) if len(row) > 3 else "",
                "calories": _num(row[4]) if len(row) > 4 else 0,
                "protein": _num(row[5]) if len(row) > 5 else 0,
                "carbs": _num(row[6]) if len(row) > 6 else 0,
                "fat": _num(row[7]) if len(row) > 7 else 0,
            })

        data["meals"] = [meals_map[name] for name in meals_order if meals_map[name]["items"]]

    # --- Guidelines sheet ---
    if SHEET_NOTES in wb.sheetnames:
        ws = wb[SHEET_NOTES]
        for row in ws.iter_rows(min_row=2, values_only=True):
            if not row or not row[0] or not row[1]:
                continue
            note_type = _str(row[0]).lower()
            content = _str(row[1])
            if note_type == "guideline":
                data["guidelines"].append(content)
            elif note_type == "supplement":
                data["supplements"].append(content)

    validate_plan_data(data)
    return data


def export_excel(data: dict[str, Any], output: str | Path | None = None) -> bytes:
    """Build an Excel workbook from diet plan data. Returns bytes."""
    wb = Workbook()
    _build_info_sheet(wb, data)
    _build_meals_sheet(wb, data)
    _build_notes_sheet(wb, data)

    if output:
        wb.save(output)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _build_info_sheet(wb: Workbook, data: dict[str, Any]) -> None:
    ws = wb.active
    ws.title = SHEET_INFO
    ws["A1"] = "Diet Plan — Client Information"
    ws["A1"].font = TITLE_FONT
    ws.merge_cells("A1:B1")

    ws.append(["Field", "Value"])
    _style_header_row(ws, 2, 2)

    client = data.get("client", {})
    macros = data.get("macros", {})
    values = {
        "brand_name": client.get("brand_name", ""),
        "name": client.get("name", ""),
        "date": client.get("date", ""),
        "coach_name": client.get("coach_name", ""),
        "goal": client.get("goal", ""),
        "plan_duration": client.get("plan_duration", ""),
        "calories": macros.get("calories", ""),
        "protein_g": macros.get("protein_g", ""),
        "carbs_g": macros.get("carbs_g", ""),
        "fat_g": macros.get("fat_g", ""),
        "fiber_g": macros.get("fiber_g", ""),
        "water_l": macros.get("water_l", ""),
        "disclaimer": data.get("disclaimer", ""),
    }

    for idx, (key, label) in enumerate(INFO_FIELDS, start=3):
        ws.cell(row=idx, column=1, value=label).font = LABEL_FONT
        cell = ws.cell(row=idx, column=2, value=values.get(key, ""))
        cell.font = BODY_FONT
        cell.border = BORDER
        ws.cell(row=idx, column=1).border = BORDER

    _auto_width(ws)


def _build_meals_sheet(wb: Workbook, data: dict[str, Any]) -> None:
    ws = wb.create_sheet(SHEET_MEALS)
    ws.append(MEAL_HEADERS)
    _style_header_row(ws, 1, len(MEAL_HEADERS))

    for meal in data.get("meals", []):
        for i, item in enumerate(meal.get("items", [])):
            ws.append([
                meal.get("name", ""),
                meal.get("time", ""),
                item.get("food", ""),
                item.get("portion", ""),
                item.get("calories", 0),
                item.get("protein", 0),
                item.get("carbs", 0),
                item.get("fat", 0),
                meal.get("notes", "") if i == 0 else "",
            ])

    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.font = BODY_FONT
            cell.border = BORDER
            cell.alignment = Alignment(vertical="center", wrap_text=True)

    _auto_width(ws)


def _build_notes_sheet(wb: Workbook, data: dict[str, Any]) -> None:
    ws = wb.create_sheet(SHEET_NOTES)
    ws.append(NOTES_HEADERS)
    _style_header_row(ws, 1, 2)

    for g in data.get("guidelines", []):
        ws.append(["guideline", g])
    for s in data.get("supplements", []):
        ws.append(["supplement", s])

    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.font = BODY_FONT
            cell.border = BORDER

    _auto_width(ws)


def create_template_bytes() -> bytes:
    """Empty template with example row hints."""
    sample_path = BASE_DIR / "data" / "sample_client.json"
    if sample_path.exists():
        import json
        data = json.loads(sample_path.read_text(encoding="utf-8"))
        # Clear client name so user fills it in
        data["client"]["name"] = ""
        return export_excel(data)

    return export_excel({
        "client": {"brand_name": "Your Brand", "name": "", "date": date.today().isoformat()},
        "macros": {"calories": 2000, "protein_g": 150, "carbs_g": 200, "fat_g": 60},
        "meals": [{"name": "Breakfast", "time": "8:00 AM", "items": [
            {"food": "Example food", "portion": "100g", "calories": 200, "protein": 20, "carbs": 10, "fat": 5}
        ]}],
        "guidelines": ["Example guideline"],
        "supplements": ["Example supplement — dosage"],
    })


def create_sample_excel(path: str | Path) -> Path:
    """Create a filled sample Excel from sample_client.json."""
    import json
    sample = json.loads((BASE_DIR / "data" / "sample_client.json").read_text(encoding="utf-8"))
    path = Path(path)
    export_excel(sample, path)
    return path