#!/usr/bin/env python3
"""WarungDesk — hasilkan demo/data.js dari artefak nyata.

Menyematkan model/browser_model.json + data/kb.json ke dalam demo/data.js
agar demo jalan dari file:// (fetch diblokir CORS) maupun GitHub Pages.
File ini digenerate ulang tiap kali model/KB berubah — jangan edit manual.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
bm = json.loads((ROOT / "model" / "browser_model.json").read_text())
kb = json.loads((ROOT / "data" / "kb.json").read_text())
out = ROOT / "demo" / "data.js"
out.write_text(
    "// Digenerate oleh src/build_demo_data.py dari model/browser_model.json + data/kb.json\n"
    "// JANGAN edit manual — jalankan ulang scriptnya.\n"
    "const BROWSER_MODEL = %s;\nconst KB = %s;\n"
    % (json.dumps(bm, ensure_ascii=False), json.dumps(kb, ensure_ascii=False)),
    encoding="utf-8")
print("demo/data.js: %.1f KB" % (out.stat().st_size / 1024))
