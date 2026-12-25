"""The questions asked before any work starts: what the folders are for, then which style.

Used by the MCP tool get_started: as a form when the app supports MCP elicitation, otherwise
handed to the AI to ask with its own question UI. Arabic and English.
"""

from __future__ import annotations

from . import styles

PURPOSES = {
    "client": {
        "ar": "عملاء ومشاريع — أيقونة من شعار كل عميل بألوان هويته",
        "en": "Clients and projects — an icon from each client's own logo, in their brand colours",
        "steps": "For each client folder: find_logos -> pick the real logo (clean SVG/AI/PDF, not a mockup) -> "
                 "brand_icon(folder, style=STYLE, preview_only=True) -> show icon_preview -> after OK, brand_icon(..., style=STYLE).",
    },
    "talents": {
        "ar": "مواهب وهوايات — تصوير، رسم، موسيقى، كتابة، برمجة...",
        "en": "Talents and hobbies — photography, drawing, music, writing, coding...",
        "steps": "Ask which talents/folders. For each: search_icons with the talent word (English or Arabic); if nothing fits, "
                 "draw a simple 24x24 emblem and call design_icon(name, emblem_svg, color, style=STYLE). Preview, then apply_icon.",
    },
    "organize": {
        "ar": "ترتيب وتنظيم — فرز الملفات المتناثرة في مجلدات بأيقونات",
        "en": "Tidy up — sort loose files into named folders with icons",
        "steps": "plan_organize(folder) -> group the 'skipped' files yourself and call again with groups -> show the plan -> "
                 "after OK, execute_plan(plan_id) -> give the journal id. New folders get catalog icons (Windows 11 look); "
                 "to restyle them, apply design_icon(..., style=STYLE) results afterwards.",
    },
    "decorate": {
        "ar": "تزيين — شكل جميل ومتناسق لمجلداتي الحالية",
        "en": "Decorate — a nice, consistent look for folders I already have",
        "steps": "Ask for a colour theme. For each folder: search_icons by the folder's topic, or design_icon(emblem, color "
                 "from the theme, style=STYLE). Keep one colour family. Preview all, then apply after OK.",
    },
    "other": {
        "ar": "سبب آخر — أكتبه بنفسي",
        "en": "Something else — I'll describe it",
        "steps": "Read the user's details, propose a short plan using the tools above, and wait for OK.",
    },
}

CUSTOM = "custom"
LABELS = {
    "q_purpose": {"ar": "وش تبي من تصميم المجلدات؟", "en": "What are the folder icons for?"},
    "q_details": {"ar": "تفاصيل (اختياري): أي مجلد، أسماء العملاء، الألوان...",
                  "en": "Details (optional): which folder, client names, colours..."},
    "q_style": {"ar": "أي ستايل تبي؟", "en": "Which style?"},
    "custom": {"ar": "ستايل خاص — أصمّمه أنا (الشكل والألوان وطريقة الشعار)",
               "en": "My own style — I choose shape, colours and how the logo is painted"},
    "q_custom": {"ar": "صمّم ستايلك", "en": "Design your style"},
    "shape": {"ar": "شكل المجلد", "en": "Folder shape"},
    "front": {"ar": "الواجهة", "en": "Front"},
    "logo": {"ar": "الشعار", "en": "Logo"},
    "tab_color": {"ar": "لون اللسان (مثل #1F5FA8)، فاضي = لون العلامة", "en": "Tab colour (e.g. #1F5FA8), empty = brand colour"},
    "front_colors": {"ar": "ألوان الواجهة (1-3 مفصولة بفاصلة)، فاضي = حسب نوع الواجهة",
                     "en": "Front colours (1-3, comma separated), empty = from the front kind"},
    "logo_color": {"ar": "لون الشعار إذا اخترت لون واحد", "en": "Logo colour when 'one colour'"},
    "style_name": {"ar": "اسم الستايل (إنجليزي snake_case مثل zamakan_gold)", "en": "Style name (snake_case, e.g. zamakan_gold)"},
}
SHAPE_TITLES = {"windows11": {"ar": "ويندوز 11", "en": "Windows 11"}, "macos": {"ar": "ماك", "en": "macOS"}}
FRONT_TITLES = {"light": {"ar": "فاتحة (بيضاء)", "en": "Light (white)"}, "solid": {"ar": "بلون العلامة كاملة", "en": "Solid brand colour"},
                "dark": {"ar": "داكنة", "en": "Dark"}}
LOGO_TITLES = {"original": {"ar": "بألوانه الأصلية", "en": "Original colours"}, "white": {"ar": "أبيض", "en": "White"},
               "one_color": {"ar": "لون واحد أختاره", "en": "One colour I choose"}}


def lang_of(lang: str | None) -> str:
    return "ar" if (lang or "").lower().startswith("ar") else "en"


def t(key: str, lang: str) -> str:
    return LABELS[key][lang]


def style_choices(lang: str) -> list[dict]:
    rows = [{"value": r["name"], "title": r["title"] + (f"  [{r['resolves_to']}]" if r.get("resolves_to") else "")}
            for r in styles.listing(lang)]
    return rows + [{"value": CUSTOM, "title": t("custom", lang)}]


def purpose_choices(lang: str) -> list[dict]:
    return [{"value": k, "title": v[lang]} for k, v in PURPOSES.items()]


def questions(lang: str) -> list[dict]:
    """The questions, for an AI to ask with its own UI (one at a time, offering these options)."""
    return [
        {"id": "purpose", "question": t("q_purpose", lang), "options": purpose_choices(lang), "allow_other_text": True},
        {"id": "details", "question": t("q_details", lang), "free_text": True, "optional": True},
        {"id": "style", "question": t("q_style", lang), "options": style_choices(lang),
         "note": "If the answer is 'custom', ask the custom questions next."},
        {"id": "custom", "only_if": "style == custom", "questions": [
            {"id": "shape", "question": t("shape", lang), "options": [{"value": k, "title": v[lang]} for k, v in SHAPE_TITLES.items()]},
            {"id": "front", "question": t("front", lang), "options": [{"value": k, "title": v[lang]} for k, v in FRONT_TITLES.items()]},
            {"id": "logo", "question": t("logo", lang), "options": [{"value": k, "title": v[lang]} for k, v in LOGO_TITLES.items()]},
            {"id": "tab_color", "question": t("tab_color", lang), "free_text": True, "optional": True},
            {"id": "front_colors", "question": t("front_colors", lang), "free_text": True, "optional": True},
            {"id": "logo_color", "question": t("logo_color", lang), "free_text": True, "optional": True},
            {"id": "style_name", "question": t("style_name", lang), "free_text": True},
        ]},
    ]


def plan(purpose: str, style: str, details: str = "", folder: str | None = None) -> dict:
    """What to do next, for the AI, once the answers are in."""
    if purpose not in PURPOSES:
        purpose = "other"
    steps = PURPOSES[purpose]["steps"].replace("STYLE", repr(style))
    st = styles.get(style)
    out = {"purpose": purpose, "style": style, "style_resolved": {"shape": st.shape, "front": st.front, "logo": st.logo},
           "details": details, "next_steps": steps,
           "rules": "Show previews and wait for the user's OK before applying or moving anything. Give journal ids for undo."}
    if folder:
        out["folder"] = folder
    return out
