"""Write the extension's 512 px icon: a Folder11 folder with "11" on it."""
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import resvg_py  # noqa: E402

from f11 import design  # noqa: E402

svg = design.compose(design.text_emblem("11"), "#2F6FDE", "#FFFFFF")
png = resvg_py.svg_to_bytes(svg_string=svg, width=512, height=512)
Path(sys.argv[1]).write_bytes(bytes(png))
print("icon:", sys.argv[1])
