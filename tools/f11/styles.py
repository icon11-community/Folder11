"""Icon styles: the built-in looks plus custom styles a person makes and keeps.

A style says which folder shape to use (Windows 11 or macOS), what the front looks like, and how the
logo or emblem is painted. Custom styles are saved as JSON in <data home>/styles and can be used by name.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass, field

from . import design
from .paths import F11Error, data_home

SHAPES = ("windows11", "macos")
FRONTS = ("light", "solid", "dark")
LOGO_MODES = ("original", "white", "one_color")


@dataclass
class Style:
    name: str
    title_en: str
    title_ar: str
    shape: str = "windows11"
    front: str = "light"
    logo: str = "original"                        # original | white | one_color
    logo_color: str | None = None                 # for one_color
    tab_color: str | None = None                  # fixed tab colour; None = the brand colour
    front_colors: list[str] = field(default_factory=list)   # 1-3 colours top to bottom; empty = from the front kind
    scale: float = .80                            # share of the front face the logo may fill (macOS)
    custom: bool = False

    def public(self) -> dict:
        d = asdict(self)
        return {k: v for k, v in d.items() if v not in (None, [], "")}


BUILTIN: dict[str, Style] = {s.name: s for s in (
    Style("windows11_light", "Windows 11 — white front, brand-colour tab", "ويندوز 11 — واجهة بيضاء ولسان بلون العلامة",
          "windows11", "light"),
    Style("windows11_solid", "Windows 11 — all brand colour, white logo", "ويندوز 11 — المجلد كله بلون العلامة وشعار أبيض",
          "windows11", "solid", "white"),
    Style("windows11_dark", "Windows 11 dark — dark front, brand-colour tab", "ويندوز 11 داكن — واجهة داكنة ولسان بلون العلامة",
          "windows11", "dark"),
    Style("windows11_auto", "Windows 11 — follows this PC's light/dark setting now", "ويندوز 11 — يتبع وضع الجهاز (فاتح/داكن) الحالي",
          "windows11", "auto"),
    Style("macos_light", "macOS — white front, brand-colour tab", "ماك — واجهة بيضاء ولسان بلون العلامة",
          "macos", "light"),
    Style("macos_solid", "macOS — all brand colour", "ماك — المجلد كله بلون العلامة",
          "macos", "solid", "white"),
    Style("macos_dark", "macOS dark — dark front, brand-colour tab", "ماك داكن — واجهة داكنة ولسان بلون العلامة",
          "macos", "dark"),
    Style("macos_auto", "macOS — follows this Mac's light/dark setting now", "ماك — يتبع وضع الجهاز (فاتح/داكن) الحالي",
          "macos", "auto"),
)}
ALIASES = {"light": "windows11_light", "solid": "windows11_solid"}   # the older brand_icon style names


def system_appearance() -> str:
    """'dark' or 'light': the Mac's appearance, or Windows' app theme; 'light' when unknown."""
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
                return "light" if winreg.QueryValueEx(k, "AppsUseLightTheme")[0] else "dark"
        except OSError:
            return "light"
    if sys.platform != "darwin":
        return "light"
    try:
        r = subprocess.run(["defaults", "read", "-g", "AppleInterfaceStyle"], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return "light"
    return "dark" if r.stdout.strip().lower() == "dark" else "light"


def default_style() -> str:
    """The style suggested by default: this system's folder shape, following its light/dark setting."""
    return "macos_auto" if sys.platform == "darwin" else "windows11_auto"


def suggestion(lang: str = "en") -> dict:
    """The suggested style, what it resolves to right now, and why (for people and AIs)."""
    mode = system_appearance()
    shape = "macos" if sys.platform == "darwin" else "windows11"
    why = {("ar", "dark"): "جهازك على الوضع الداكن", ("ar", "light"): "جهازك على الوضع الفاتح",
           ("en", "dark"): "this computer uses dark mode", ("en", "light"): "this computer uses light mode"}
    return {"style": default_style(), "resolves_to": f"{shape}_{mode}", "appearance": mode,
            "reason": why[("ar" if lang == "ar" else "en", mode)]}


def _dir():
    d = data_home() / "styles"
    d.mkdir(parents=True, exist_ok=True)
    return d


def custom_styles() -> dict[str, Style]:
    out = {}
    for p in sorted(_dir().glob("*.json")):
        try:
            out[p.stem] = Style(**{**json.loads(p.read_text(encoding="utf-8")), "custom": True})
        except (TypeError, ValueError):
            continue                                      # a broken file is skipped, not fatal
    return out


def all_styles() -> dict[str, Style]:
    return {**BUILTIN, **custom_styles()}


def get(name: str | None) -> Style:
    """The style to use. 'auto' fronts are resolved to light or dark from the system setting."""
    name = ALIASES.get(name or "", name) or default_style()
    styles = all_styles()
    if name not in styles:
        raise F11Error(f"Unknown style {name!r}. Styles: {', '.join(styles)}")
    s = styles[name]
    if s.front == "auto":
        s = Style(**{**asdict(s), "front": system_appearance()})
    return s


def save_custom(name: str, shape: str = "macos", front: str = "light", logo: str = "original",
                logo_color: str | None = None, tab_color: str | None = None,
                front_colors: list[str] | None = None, title: str | None = None, scale: float = .80) -> Style:
    """Make (or replace) a custom style and keep it for next time."""
    if not re.fullmatch(r"[a-z0-9]+(?:_[a-z0-9]+)*", name or ""):
        raise F11Error("A style name must be snake_case letters and digits, e.g. my_style.")
    if name in BUILTIN:
        raise F11Error(f"{name!r} is a built-in style; pick another name.")
    if shape not in SHAPES:
        raise F11Error(f"shape must be one of {', '.join(SHAPES)}")
    if front not in FRONTS:
        raise F11Error(f"front must be one of {', '.join(FRONTS)}")
    if logo not in LOGO_MODES:
        raise F11Error(f"logo must be one of {', '.join(LOGO_MODES)}")
    if logo == "one_color" and not logo_color:
        raise F11Error("logo='one_color' needs logo_color, e.g. #2E3338.")
    colors = [c for c in (front_colors or []) if c]
    if len(colors) > 3:
        raise F11Error("front_colors takes at most 3 colours.")
    for c in [logo_color, tab_color, *colors]:
        if c:
            design.parse_color(c)                        # raises a clear error for a bad colour
    if not .2 <= scale <= 1:
        raise F11Error("scale must be between 0.2 and 1.")
    s = Style(name, title or name.replace("_", " "), title or name.replace("_", " "), shape, front, logo,
              logo_color, tab_color, colors, scale, custom=True)
    data = s.public()
    data.pop("custom", None)
    (_dir() / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return s


def delete_custom(name: str) -> bool:
    p = _dir() / f"{name}.json"
    if p.exists():
        p.unlink()
        return True
    return False


def listing(lang: str = "en") -> list[dict]:
    """For people and AIs: name, title, what it looks like, and whether it is custom."""
    out = []
    for s in all_styles().values():
        title = s.title_ar if lang == "ar" else s.title_en
        row = {"name": s.name, "title": title, "shape": s.shape, "front": s.front, "logo": s.logo, "custom": s.custom}
        if s.front == "auto":
            row["resolves_to"] = f"{s.shape}_{system_appearance()}"
        out.append(row)
    return out
