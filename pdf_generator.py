"""Luxury-themed diet plan PDF generator."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

BASE_DIR = Path(__file__).resolve().parent
FONTS_DIR = BASE_DIR / "fonts"

# Luxury palette
NAVY = colors.HexColor("#1A1A2E")
NAVY_SOFT = colors.HexColor("#252540")
GOLD = colors.HexColor("#C9A962")
GOLD_LIGHT = colors.HexColor("#E8D5A3")
CREAM = colors.HexColor("#FAF7F2")
CREAM_DARK = colors.HexColor("#F0EBE3")
TEXT_DARK = colors.HexColor("#2C2C3A")
TEXT_MUTED = colors.HexColor("#7A7A8C")
WHITE = colors.white
ACCENT_GREEN = colors.HexColor("#4A7C6F")


@dataclass
class ClientInfo:
    name: str
    date: str = ""
    coach_name: str = ""
    brand_name: str = "Nutrition Studio"
    goal: str = ""
    plan_duration: str = ""


@dataclass
class Macros:
    calories: int = 0
    protein_g: float = 0
    carbs_g: float = 0
    fat_g: float = 0
    fiber_g: float = 0
    water_l: float = 0


@dataclass
class FoodItem:
    food: str
    portion: str = ""
    calories: float = 0
    protein: float = 0
    carbs: float = 0
    fat: float = 0
    notes: str = ""


@dataclass
class Meal:
    name: str
    time: str = ""
    items: list[FoodItem] = field(default_factory=list)
    notes: str = ""


@dataclass
class DietPlan:
    client: ClientInfo
    macros: Macros
    meals: list[Meal] = field(default_factory=list)
    guidelines: list[str] = field(default_factory=list)
    supplements: list[str] = field(default_factory=list)
    disclaimer: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DietPlan:
        client_raw = data.get("client", {})
        macros_raw = data.get("macros", {})

        meals: list[Meal] = []
        for meal_data in data.get("meals", []):
            items = [
                FoodItem(
                    food=item.get("food", ""),
                    portion=item.get("portion", ""),
                    calories=float(item.get("calories", 0) or 0),
                    protein=float(item.get("protein", 0) or 0),
                    carbs=float(item.get("carbs", 0) or 0),
                    fat=float(item.get("fat", 0) or 0),
                    notes=item.get("notes", ""),
                )
                for item in meal_data.get("items", [])
            ]
            meals.append(
                Meal(
                    name=meal_data.get("name", "Meal"),
                    time=meal_data.get("time", ""),
                    items=items,
                    notes=meal_data.get("notes", ""),
                )
            )

        if not client_raw.get("date"):
            client_raw["date"] = date.today().isoformat()

        return cls(
            client=ClientInfo(**{k: v for k, v in client_raw.items() if k in ClientInfo.__dataclass_fields__}),
            macros=Macros(**{k: v for k, v in macros_raw.items() if k in Macros.__dataclass_fields__}),
            meals=meals,
            guidelines=data.get("guidelines", data.get("notes", [])),
            supplements=data.get("supplements", []),
            disclaimer=data.get(
                "disclaimer",
                "This plan is personalized guidance. Consult your physician before making dietary changes.",
            ),
        )

    @classmethod
    def from_json_file(cls, path: str | Path) -> DietPlan:
        with open(path, encoding="utf-8") as f:
            return cls.from_dict(json.load(f))


def _register_fonts() -> tuple[str, str]:
    """Register custom fonts; fall back to built-ins if unavailable."""
    serif = "Times-Roman"
    sans = "Helvetica"

    font_pairs = [
        ("LibreBaskerville", FONTS_DIR / "LibreBaskerville.ttf"),
        ("Montserrat", FONTS_DIR / "Montserrat.ttf"),
        ("Montserrat-Bold", FONTS_DIR / "Montserrat-Bold.ttf"),
    ]

    for name, path in font_pairs:
        try:
            if path.exists():
                pdfmetrics.registerFont(TTFont(name, str(path)))
        except Exception:
            continue

    registered = pdfmetrics.getRegisteredFontNames()
    if "LibreBaskerville" in registered:
        serif = "LibreBaskerville"
    elif "Montserrat-Bold" in registered:
        serif = "Montserrat-Bold"
    elif "Montserrat" in registered:
        serif = "Montserrat"

    if "Montserrat" in registered:
        sans = "Montserrat"

    return serif, sans


class LuxuryDietPDF:
    PAGE_W, PAGE_H = A4
    MARGIN = 1.6 * cm

    def __init__(self, plan: DietPlan):
        self.plan = plan
        self.serif, self.sans = _register_fonts()
        self.styles = self._build_styles()

    def _build_styles(self) -> dict[str, ParagraphStyle]:
        return {
            "brand": ParagraphStyle(
                "brand",
                fontName=self.serif,
                fontSize=28,
                leading=32,
                textColor=WHITE,
                alignment=TA_LEFT,
            ),
            "brand_sub": ParagraphStyle(
                "brand_sub",
                fontName=self.sans,
                fontSize=9,
                leading=12,
                textColor=GOLD_LIGHT,
                alignment=TA_LEFT,
                spaceAfter=2,
            ),
            "hero_name": ParagraphStyle(
                "hero_name",
                fontName=self.serif,
                fontSize=22,
                leading=26,
                textColor=TEXT_DARK,
                alignment=TA_LEFT,
            ),
            "hero_meta": ParagraphStyle(
                "hero_meta",
                fontName=self.sans,
                fontSize=10,
                leading=14,
                textColor=TEXT_MUTED,
                alignment=TA_LEFT,
            ),
            "section_title": ParagraphStyle(
                "section_title",
                fontName=self.serif,
                fontSize=16,
                leading=20,
                textColor=NAVY,
                alignment=TA_LEFT,
                spaceBefore=6,
                spaceAfter=8,
            ),
            "meal_title": ParagraphStyle(
                "meal_title",
                fontName=self.serif,
                fontSize=13,
                leading=16,
                textColor=NAVY,
                alignment=TA_LEFT,
            ),
            "meal_time": ParagraphStyle(
                "meal_time",
                fontName=self.sans,
                fontSize=9,
                leading=11,
                textColor=GOLD,
                alignment=TA_LEFT,
            ),
            "body": ParagraphStyle(
                "body",
                fontName=self.sans,
                fontSize=9.5,
                leading=13,
                textColor=TEXT_DARK,
                alignment=TA_LEFT,
            ),
            "bullet": ParagraphStyle(
                "bullet",
                fontName=self.sans,
                fontSize=9.5,
                leading=13,
                textColor=TEXT_DARK,
                alignment=TA_LEFT,
                leftIndent=12,
                bulletIndent=0,
            ),
            "footer": ParagraphStyle(
                "footer",
                fontName=self.sans,
                fontSize=8,
                leading=10,
                textColor=TEXT_MUTED,
                alignment=TA_CENTER,
            ),
            "table_header": ParagraphStyle(
                "table_header",
                fontName=self.sans,
                fontSize=8.5,
                leading=10,
                textColor=WHITE,
                alignment=TA_CENTER,
            ),
            "table_cell": ParagraphStyle(
                "table_cell",
                fontName=self.sans,
                fontSize=9,
                leading=11,
                textColor=TEXT_DARK,
                alignment=TA_LEFT,
            ),
            "table_num": ParagraphStyle(
                "table_num",
                fontName=self.sans,
                fontSize=9,
                leading=11,
                textColor=TEXT_DARK,
                alignment=TA_CENTER,
            ),
            "macro_value": ParagraphStyle(
                "macro_value",
                fontName=self.serif,
                fontSize=18,
                leading=22,
                textColor=NAVY,
                alignment=TA_CENTER,
            ),
            "macro_label": ParagraphStyle(
                "macro_label",
                fontName=self.sans,
                fontSize=8,
                leading=10,
                textColor=TEXT_MUTED,
                alignment=TA_CENTER,
            ),
        }

    def _draw_page_decor(self, canvas, doc) -> None:
        canvas.saveState()

        if doc.page == 1:
            self._draw_cover_band(canvas, doc)
        else:
            # Top accent bar on inner pages
            canvas.setFillColor(NAVY)
            canvas.rect(0, self.PAGE_H - 1.1 * cm, self.PAGE_W, 1.1 * cm, fill=1, stroke=0)

            canvas.setStrokeColor(GOLD)
            canvas.setLineWidth(1.5)
            canvas.line(self.MARGIN, self.PAGE_H - 1.35 * cm, self.PAGE_W - self.MARGIN, self.PAGE_H - 1.35 * cm)

        # Footer
        canvas.setFillColor(CREAM_DARK)
        canvas.rect(0, 0, self.PAGE_W, 1.0 * cm, fill=1, stroke=0)

        canvas.setStrokeColor(GOLD_LIGHT)
        canvas.setLineWidth(0.5)
        canvas.line(self.MARGIN, 1.0 * cm, self.PAGE_W - self.MARGIN, 1.0 * cm)

        canvas.setFont(self.sans, 7.5)
        canvas.setFillColor(TEXT_MUTED)
        footer_left = self.plan.client.brand_name
        footer_right = f"Page {doc.page}"
        canvas.drawString(self.MARGIN, 0.35 * cm, footer_left)
        canvas.drawRightString(self.PAGE_W - self.MARGIN, 0.35 * cm, footer_right)

        canvas.restoreState()

    def _draw_cover_band(self, canvas, doc) -> None:
        canvas.saveState()
        canvas.setFillColor(NAVY)
        canvas.rect(0, self.PAGE_H - 5.8 * cm, self.PAGE_W, 5.8 * cm, fill=1, stroke=0)

        # Gold accent line
        canvas.setStrokeColor(GOLD)
        canvas.setLineWidth(2)
        canvas.line(self.MARGIN, self.PAGE_H - 5.95 * cm, self.PAGE_W - self.MARGIN, self.PAGE_H - 5.95 * cm)

        # Decorative corner marks
        canvas.setLineWidth(0.8)
        x, y = self.MARGIN, self.PAGE_H - 5.5 * cm
        canvas.line(x, y, x + 1.2 * cm, y)
        canvas.line(x, y, x, y - 1.2 * cm)

        canvas.restoreState()

    def _macro_card(self, label: str, value: str, unit: str = "") -> Table:
        display = f"{value}<font size='9' color='#7A7A8C'> {unit}</font>" if unit else value
        data = [
            [Paragraph(display, self.styles["macro_value"])],
            [Paragraph(label.upper(), self.styles["macro_label"])],
        ]
        card = Table(data, colWidths=[3.1 * cm])
        card.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), CREAM),
                    ("BOX", (0, 0), (-1, -1), 0.5, GOLD_LIGHT),
                    ("TOPPADDING", (0, 0), (-1, 0), 10),
                    ("BOTTOMPADDING", (0, -1), (-1, -1), 10),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ]
            )
        )
        return card

    def _build_macro_section(self) -> list:
        m = self.plan.macros
        elements = [Paragraph("Daily Nutrition Targets", self.styles["section_title"]), Spacer(1, 4)]

        cards = [
            self._macro_card("Calories", str(int(m.calories))),
            self._macro_card("Protein", str(int(m.protein_g)), "g"),
            self._macro_card("Carbs", str(int(m.carbs_g)), "g"),
            self._macro_card("Fat", str(int(m.fat_g)), "g"),
        ]
        if m.fiber_g:
            cards.append(self._macro_card("Fiber", str(int(m.fiber_g)), "g"))
        if m.water_l:
            cards.append(self._macro_card("Water", str(m.water_l), "L"))

        row = Table([cards], colWidths=[3.1 * cm] * len(cards))
        row.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        elements.append(row)
        elements.append(Spacer(1, 14))
        return elements

    def _meal_table(self, meal: Meal) -> Table:
        headers = ["Food", "Portion", "Cal", "P", "C", "F"]
        rows = [
            [Paragraph(h, self.styles["table_header"]) for h in headers],
        ]

        for item in meal.items:
            rows.append(
                [
                    Paragraph(item.food, self.styles["table_cell"]),
                    Paragraph(item.portion or "—", self.styles["table_num"]),
                    Paragraph(str(int(item.calories)) if item.calories else "—", self.styles["table_num"]),
                    Paragraph(str(int(item.protein)) if item.protein else "—", self.styles["table_num"]),
                    Paragraph(str(int(item.carbs)) if item.carbs else "—", self.styles["table_num"]),
                    Paragraph(str(int(item.fat)) if item.fat else "—", self.styles["table_num"]),
                ]
            )

        # Meal totals
        total_cal = sum(i.calories for i in meal.items)
        total_p = sum(i.protein for i in meal.items)
        total_c = sum(i.carbs for i in meal.items)
        total_f = sum(i.fat for i in meal.items)
        rows.append(
            [
                Paragraph("<b>Meal Total</b>", self.styles["table_cell"]),
                Paragraph("", self.styles["table_cell"]),
                Paragraph(f"<b>{int(total_cal)}</b>", self.styles["table_num"]),
                Paragraph(f"<b>{int(total_p)}</b>", self.styles["table_num"]),
                Paragraph(f"<b>{int(total_c)}</b>", self.styles["table_num"]),
                Paragraph(f"<b>{int(total_f)}</b>", self.styles["table_num"]),
            ]
        )

        col_widths = [6.2 * cm, 2.4 * cm, 1.5 * cm, 1.2 * cm, 1.2 * cm, 1.2 * cm]
        table = Table(rows, colWidths=col_widths, repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                    ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
                    ("FONTNAME", (0, 0), (-1, 0), self.sans),
                    ("FONTSIZE", (0, 0), (-1, 0), 8.5),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
                    ("TOPPADDING", (0, 0), (-1, 0), 8),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -2), [WHITE, CREAM]),
                    ("BACKGROUND", (0, -1), (-1, -1), CREAM_DARK),
                    ("BOX", (0, 0), (-1, -1), 0.4, GOLD_LIGHT),
                    ("INNERGRID", (0, 0), (-1, -1), 0.25, GOLD_LIGHT),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 1), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 1), (-1, -1), 6),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        return table

    def _build_daily_totals(self) -> Table | None:
        all_items = [item for meal in self.plan.meals for item in meal.items]
        if not all_items:
            return None

        total_cal = sum(i.calories for i in all_items)
        total_p = sum(i.protein for i in all_items)
        total_c = sum(i.carbs for i in all_items)
        total_f = sum(i.fat for i in all_items)

        data = [
            [
                Paragraph("<b>Daily Totals (from meals)</b>", self.styles["table_cell"]),
                Paragraph(f"<b>{int(total_cal)}</b>", self.styles["table_num"]),
                Paragraph(f"<b>{int(total_p)}g</b>", self.styles["table_num"]),
                Paragraph(f"<b>{int(total_c)}g</b>", self.styles["table_num"]),
                Paragraph(f"<b>{int(total_f)}g</b>", self.styles["table_num"]),
            ]
        ]
        table = Table(data, colWidths=[7.0 * cm, 2.5 * cm, 2.5 * cm, 2.5 * cm, 2.5 * cm])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), NAVY),
                    ("TEXTCOLOR", (0, 0), (-1, -1), GOLD_LIGHT),
                    ("BOX", (0, 0), (-1, -1), 0.6, GOLD),
                    ("TOPPADDING", (0, 0), (-1, -1), 10),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                    ("LEFTPADDING", (0, 0), (-1, -1), 12),
                    ("ALIGN", (1, 0), (-1, -1), "CENTER"),
                ]
            )
        )
        return table

    def _build_meals_section(self) -> list:
        elements = [Paragraph("Meal Plan", self.styles["section_title"]), Spacer(1, 6)]

        for idx, meal in enumerate(self.plan.meals):
            header_parts = [Paragraph(meal.name, self.styles["meal_title"])]
            if meal.time:
                header_parts.append(Spacer(1, 2))
                header_parts.append(Paragraph(meal.time, self.styles["meal_time"]))

            block = header_parts + [Spacer(1, 6), self._meal_table(meal)]
            if meal.notes:
                block.append(Spacer(1, 4))
                block.append(Paragraph(f"<i>{meal.notes}</i>", self.styles["body"]))

            elements.append(KeepTogether(block))
            if idx < len(self.plan.meals) - 1:
                elements.append(Spacer(1, 12))

        daily = self._build_daily_totals()
        if daily:
            elements.append(Spacer(1, 14))
            elements.append(daily)

        return elements

    def _build_list_section(self, title: str, items: list[str]) -> list:
        if not items:
            return []
        elements = [Paragraph(title, self.styles["section_title"]), Spacer(1, 4)]
        for item in items:
            elements.append(Paragraph(f"<bullet>&bull;</bullet> {item}", self.styles["bullet"]))
            elements.append(Spacer(1, 3))
        elements.append(Spacer(1, 10))
        return elements

    def _build_cover_content(self) -> list:
        c = self.plan.client
        elements: list = []

        elements.append(Spacer(1, 4.2 * cm))
        elements.append(Paragraph(c.brand_name, self.styles["brand"]))
        elements.append(Paragraph("PERSONALIZED NUTRITION PLAN", self.styles["brand_sub"]))
        elements.append(Spacer(1, 1.4 * cm))

        meta_lines = [
            f"<b>Prepared for</b>  {c.name}",
            f"<b>Date</b>  {c.date}",
        ]
        if c.goal:
            meta_lines.append(f"<b>Goal</b>  {c.goal}")
        if c.plan_duration:
            meta_lines.append(f"<b>Duration</b>  {c.plan_duration}")
        if c.coach_name:
            meta_lines.append(f"<b>Coach</b>  {c.coach_name}")

        for line in meta_lines:
            elements.append(Paragraph(line, self.styles["hero_meta"]))
            elements.append(Spacer(1, 4))

        elements.append(Spacer(1, 0.8 * cm))
        elements.extend(self._build_macro_section())
        return elements

    def generate(self, output_path: str | Path) -> Path:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        doc = BaseDocTemplate(
            str(output_path),
            pagesize=A4,
            leftMargin=self.MARGIN,
            rightMargin=self.MARGIN,
            topMargin=1.5 * cm,
            bottomMargin=1.4 * cm,
        )

        frame = Frame(
            doc.leftMargin,
            doc.bottomMargin,
            doc.width,
            doc.height,
            id="main",
        )

        template = PageTemplate(id="luxury", frames=[frame], onPage=self._draw_page_decor)
        doc.addPageTemplates([template])

        story = self._build_cover_content()
        story.extend(self._build_meals_section())

        if self.plan.guidelines:
            story.append(PageBreak())
            story.extend(self._build_list_section("Guidelines", self.plan.guidelines))

        if self.plan.supplements:
            story.extend(self._build_list_section("Supplements", self.plan.supplements))

        if self.plan.disclaimer:
            story.append(Spacer(1, 16))
            story.append(
                Paragraph(
                    f"<i>{self.plan.disclaimer}</i>",
                    ParagraphStyle(
                        "disclaimer",
                        parent=self.styles["body"],
                        fontSize=8,
                        textColor=TEXT_MUTED,
                        alignment=TA_CENTER,
                    ),
                )
            )

        doc.build(story)
        return output_path


def generate_pdf_from_data(data: dict[str, Any], output_path: str | Path | None = None) -> Path:
    plan = DietPlan.from_dict(data)
    if output_path is None:
        client_slug = plan.client.name.lower().replace(" ", "_") or "client"
        output_path = BASE_DIR / "output" / f"{client_slug}_diet_plan.pdf"
    return LuxuryDietPDF(plan).generate(output_path)


def generate_pdf_bytes(data: dict[str, Any]) -> bytes:
    import io
    import tempfile

    plan = DietPlan.from_dict(data)
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp_path = Path(tmp.name)
    try:
        LuxuryDietPDF(plan).generate(tmp_path)
        return tmp_path.read_bytes()
    finally:
        tmp_path.unlink(missing_ok=True)


def generate_pdf_from_json(input_path: str | Path, output_path: str | Path | None = None) -> Path:
    plan = DietPlan.from_json_file(input_path)
    if output_path is None:
        client_slug = plan.client.name.lower().replace(" ", "_")
        output_path = BASE_DIR / "output" / f"{client_slug}_diet_plan.pdf"
    return LuxuryDietPDF(plan).generate(output_path)