"""A small local web page (control panel) for the questions before starting.

The agent opens it in the browser: the person picks what the folders are for, chooses a style while seeing live
previews (the system's light/dark setting is suggested by default) or builds their own, then presses Start. The
answers go back to the agent (panel_answers / `f11 panel`).

Safety: it listens on 127.0.0.1 only, every request needs the random token from the link, the Host header must be
local (no DNS rebinding), and previews only read logos the server itself found in the chosen folder.
"""

from __future__ import annotations

import io
import json
import secrets
import threading
import time
import unicodedata
from dataclasses import asdict, dataclass, field
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from PIL import Image

from . import brand, design, intake, macshape, styles
from .paths import F11Error, data_home

PAGE = Path(__file__).with_name("data") / "panel.html"
PREVIEW = 256
SAMPLE_COLOR = "#2F6FDE"
# A neutral sample mark for previews when no real logo is chosen.
SAMPLE_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120">'
              '<path fill="{c}" d="M60 6l14 40 40 14-40 14-14 40-14-40-40-14 40-14z"/>'
              '<circle cx="98" cy="22" r="10" fill="{c}" opacity=".55"/></svg>')
MAX_FOLDERS = 60


@dataclass
class Session:
    token: str
    folder: str | None
    lang: str
    created: float = field(default_factory=time.time)
    folders: list[str] = field(default_factory=list)
    logos: dict = field(default_factory=dict)          # folder index -> logo path | None
    answers: dict | None = None


_lock = threading.Lock()
_server: ThreadingHTTPServer | None = None
_sessions: dict[str, Session] = {}
_cache: dict = {}


# ---------------------------------------------------------------- previews

def _sample_logo(color: str) -> Image.Image:
    key = ("sample", color)
    if key not in _cache:
        import resvg_py
        png = resvg_py.svg_to_bytes(svg_string=SAMPLE_SVG.format(c=color), width=600)
        _cache[key] = Image.open(io.BytesIO(bytes(png))).convert("RGBA")
    return _cache[key]


def _logo_for(s: Session, index: int) -> Path | None:
    if index not in s.logos:
        found = None
        if s.folder and 0 <= index < len(s.folders):
            try:
                hits = brand.find_logos(Path(s.folder) / s.folders[index], limit=1)
                found = Path(hits[0]["path"]) if hits else None
            except (F11Error, OSError):
                found = None
        s.logos[index] = found
    return s.logos[index]


def style_from(q: dict) -> styles.Style:
    """A style from the query: a saved name, or the custom builder's fields (not saved)."""
    name = q.get("style") or ""
    if name and name != intake.CUSTOM:
        return styles.get(name)
    shape = q.get("shape") if q.get("shape") in styles.SHAPES else "macos"
    front = q.get("front") if q.get("front") in styles.FRONTS else "light"
    logo = q.get("logo") if q.get("logo") in styles.LOGO_MODES else "original"
    colors = [c.strip() for c in (q.get("front_colors") or "").split(",") if c.strip()][:3]
    for c in [q.get("tab_color"), q.get("logo_color"), *colors]:
        if c:
            design.parse_color(c)
    return styles.Style("preview", "preview", "preview", shape, front, logo, q.get("logo_color") or None,
                        q.get("tab_color") or None, colors, float(q.get("scale") or .8))


def preview_png(s: Session, q: dict) -> bytes:
    st = style_from(q)
    color = q.get("color") or SAMPLE_COLOR
    design.parse_color(color)
    logo_path = None
    if q.get("folder", "") not in ("", "sample"):
        logo_path = _logo_for(s, int(q["folder"]))
    key = (repr(st.public()), color, str(logo_path))
    if key in _cache:
        return _cache[key]
    if logo_path:
        logo = brand.load_logo(logo_path)
        if not q.get("color"):
            color = brand.dominant_color(logo)
    else:
        ink = "#FFFFFF" if st.front in ("solid", "dark") else macshape.darken(color, .1)
        logo = _sample_logo(ink)
    logo = brand.paint_logo(logo, st)
    if st.shape == "macos":
        img = brand.render(logo, color, st, macshape.SIZE).resize((PREVIEW, PREVIEW), Image.LANCZOS)
    else:
        img = brand.render(logo, color, st, PREVIEW)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    _cache[key] = buf.getvalue()
    return _cache[key]


# ---------------------------------------------------------------- answers

def info(s: Session) -> dict:
    lang = s.lang
    return {
        "lang": lang, "folder": s.folder, "folders": [unicodedata.normalize("NFC", n) for n in s.folders],
        "purposes": intake.purpose_choices(lang),
        "styles": styles.listing(lang),
        "suggested": styles.suggestion(lang),
        "labels": {k: v[lang] for k, v in intake.LABELS.items()},
        "shapes": [{"value": k, "title": v[lang]} for k, v in intake.SHAPE_TITLES.items()],
        "fronts": [{"value": k, "title": v[lang]} for k, v in intake.FRONT_TITLES.items()],
        "logos": [{"value": k, "title": v[lang]} for k, v in intake.LOGO_TITLES.items()],
        "submitted": s.answers is not None,
    }


def submit(s: Session, data: dict) -> dict:
    purpose = data.get("purpose") or ""
    if purpose not in intake.PURPOSES:
        raise F11Error("Pick what the folders are for.")
    style = data.get("style") or ""
    if style == intake.CUSTOM:
        c = data.get("custom") or {}
        colors = [x.strip() for x in str(c.get("front_colors") or "").split(",") if x.strip()]
        style = styles.save_custom(
            name=str(c.get("style_name") or "").strip(), shape=c.get("shape") or "macos",
            front=c.get("front") or "light", logo=c.get("logo") or "original",
            logo_color=(c.get("logo_color") or "").strip() or None,
            tab_color=(c.get("tab_color") or "").strip() or None, front_colors=colors or None,
            scale=float(c.get("scale") or .8)).name
    else:
        styles.get(style)                                   # raises for an unknown style
    chosen = [s.folders[i] for i in data.get("folders") or [] if isinstance(i, int) and 0 <= i < len(s.folders)]
    plan = intake.plan(purpose, style, str(data.get("details") or ""), s.folder)
    if chosen:
        plan["only_folders"] = chosen
    s.answers = {"status": "ready", **plan}
    out = data_home() / "panel"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{s.token[:12]}.json").write_text(json.dumps(s.answers, ensure_ascii=False, indent=1), encoding="utf-8")
    return s.answers


# ---------------------------------------------------------------- HTTP

class _Handler(BaseHTTPRequestHandler):
    server_version = "Folder11Panel"

    def log_message(self, *args):                         # stdout belongs to MCP; keep quiet
        pass

    def _session(self, q: dict) -> Session | None:
        host = (self.headers.get("Host") or "").split(":")[0]
        if host not in ("127.0.0.1", "localhost"):
            return None
        return _sessions.get(q.get("t", ""))

    def _send(self, code: int, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, data):
        self._send(code, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        s = self._session(q)
        if s is None:
            return self._send(HTTPStatus.FORBIDDEN, b"This link has expired. Ask the agent to open the panel again.",
                              "text/plain; charset=utf-8")
        try:
            if u.path == "/":
                return self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            if u.path == "/api/info":
                return self._json(200, info(s))
            if u.path == "/api/preview":
                return self._send(200, preview_png(s, q), "image/png")
        except (F11Error, ValueError) as e:
            return self._json(400, {"error": str(e)})
        self._send(404, b"not found", "text/plain")

    def do_POST(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        s = self._session(q)
        if s is None or u.path != "/api/submit":
            return self._json(403, {"error": "forbidden"})
        try:
            n = min(int(self.headers.get("Content-Length") or 0), 100_000)
            data = json.loads(self.rfile.read(n) or b"{}")
            return self._json(200, submit(s, data))
        except (F11Error, ValueError, TypeError) as e:
            return self._json(400, {"error": str(e)})


def _ensure_server() -> int:
    global _server
    with _lock:
        if _server is None:
            _server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
            _server.daemon_threads = True
            threading.Thread(target=_server.serve_forever, name="f11-panel", daemon=True).start()
        return _server.server_address[1]


def _subfolders(folder: str | None) -> list[str]:
    if not folder:
        return []
    root = Path(folder).expanduser()
    if not root.is_dir():
        raise F11Error(f"Not a folder: {root}")
    names = [p.name for p in root.iterdir() if p.is_dir() and not p.name.startswith(".")]
    return sorted(names, key=lambda n: unicodedata.normalize("NFC", n).lower())[:MAX_FOLDERS]


def open_panel(folder: str | None = None, lang: str = "ar", browser: bool = True) -> dict:
    """Start (or reuse) the local server, make a session and open the page. Returns its link and id."""
    folder = str(Path(folder).expanduser().resolve()) if folder else None
    s = Session(secrets.token_urlsafe(24), folder, intake.lang_of(lang))
    s.folders = _subfolders(folder)                       # names as on disk, so paths join exactly
    _sessions[s.token] = s
    url = f"http://127.0.0.1:{_ensure_server()}/?t={s.token}"
    if browser:
        import webbrowser
        webbrowser.open(url)
    return {"panel_id": s.token[:12], "url": url, "folders": len(s.folders)}


def _find(panel_id: str) -> Session | None:
    return next((s for t, s in _sessions.items() if t.startswith(panel_id) and len(panel_id) >= 12), None)


def answers(panel_id: str) -> dict:
    s = _find(panel_id)
    if s is None:
        saved = data_home() / "panel" / f"{panel_id}.json"
        if len(panel_id) >= 12 and saved.is_file():
            return json.loads(saved.read_text(encoding="utf-8"))
        raise F11Error("Unknown panel id; open the panel again.")
    return s.answers or {"status": "waiting", "hint": "The person has not pressed Start yet."}


def wait(panel_id: str, seconds: float) -> dict:
    end = time.time() + max(0.0, seconds)
    while True:
        out = answers(panel_id)
        if out.get("status") != "waiting" or time.time() >= end:
            return out
        time.sleep(.5)


def stop() -> None:
    global _server
    with _lock:
        if _server is not None:
            _server.shutdown()
            _server.server_close()
            _server = None
        _sessions.clear()
