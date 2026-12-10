#!/usr/bin/env python3
"""SKILL.md を Worker に埋め込む skill.ts を作る。"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills/kusami-nuki/SKILL.md"
OUT = Path(__file__).resolve().parent / "src/skill.ts"

text = SKILL.read_text(encoding="utf-8")
OUT.write_text(
    "// 生成ファイル: site/build_skill.py で作り直す。\n"
    "export const SKILL = " + json.dumps(text, ensure_ascii=False) + ";\n",
    encoding="utf-8",
)
print(f"wrote {OUT}")
