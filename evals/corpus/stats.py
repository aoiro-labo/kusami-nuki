#!/usr/bin/env python3
"""raw corpus の偏りと候補密度を出す。

使い方:
    python3 evals/corpus/stats.py

index.json のメタデータでジャンル・モデル・文体の本数を数え、
raw と applied の候補密度（1000字あたり）を比べます。
偏りが大きい項目は警告として出します。合否ではありません。
"""

from __future__ import annotations

import collections
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "raw"
LINT = ROOT.parents[1] / "skills/kusami-nuki/scripts/kusami_lint.py"


def lint_count(path: Path) -> int:
    r = subprocess.run(
        [sys.executable, str(LINT), str(path), "--json"],
        capture_output=True, text=True, encoding="utf-8",
    )
    return len(json.loads(r.stdout))


def main() -> int:
    items = json.loads((RAW / "index.json").read_text(encoding="utf-8"))["items"]
    total_chars = sum(it["chars"] for it in items)
    applied = [it for it in items if it["applied_file"]]
    print(f"raw: {len(items)}本 / {total_chars:,}字 / applied: {len(applied)}本")

    for key in ("genre", "model", "style", "slop_class"):
        counts = collections.Counter(it[key] for it in items)
        print(f"\n{key}:")
        for name, n in counts.most_common():
            share = n / len(items)
            mark = "  <- 偏り" if share >= 0.4 else ""
            print(f"  {name}: {n}本 ({share:.0%}){mark}")

    print("\n候補密度（1000字あたり）:")
    for it in items:
        raw_n = lint_count(RAW / it["file"])
        line = f"  {it['id']}: raw {raw_n / it['chars'] * 1000:.1f}"
        if it["applied_file"]:
            app_n = lint_count(RAW / it["applied_file"])
            line += f" -> applied {app_n / it['applied_chars'] * 1000:.1f}"
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
