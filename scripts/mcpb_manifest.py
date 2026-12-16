"""Write mcpb/manifest.json adjusted for one system: python scripts/mcpb_manifest.py <win32|darwin> <out.json>."""
import json
import sys
from pathlib import Path

target, out = sys.argv[1], Path(sys.argv[2])
m = json.loads((Path(__file__).resolve().parents[1] / "mcpb" / "manifest.json").read_text(encoding="utf-8"))
exe = {"win32": "f11.exe", "darwin": "f11"}[target]
m["server"]["entry_point"] = f"server/{exe}"
m["server"]["mcp_config"]["command"] = "${__dirname}/server/" + exe
m["compatibility"]["platforms"] = [target]
out.write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"manifest for {target}: {out}")
