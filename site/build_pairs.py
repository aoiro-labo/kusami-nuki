#!/usr/bin/env python3
"""pairs.example.json から、Worker に埋め込む pairs.ts を作る。

差分の範囲もここで計算して埋め込む。Worker 側で diff を計算しない。
"""

from __future__ import annotations

import difflib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT.parent / "evals/ab/pairs.example.json"
OUT = ROOT / "src/pairs.ts"


def spans(a: str, b: str) -> tuple[list[list[int]], list[list[int]]]:
    matcher = difflib.SequenceMatcher(None, a, b, autojunk=False)
    left: list[list[int]] = []
    right: list[list[int]] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        if i2 > i1:
            left.append([i1, i2])
        if j2 > j1:
            right.append([j1, j2])
    return left, right


def side(item: dict, key: str, base: Path) -> str:
    if key in item:
        return str(item[key])
    return (base / str(item[key + "_file"])).read_text(encoding="utf-8")


def main() -> int:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    base = MANIFEST.parent
    pairs = []
    for item in data["pairs"]:
        a = side(item, "a", base)
        b = side(item, "b", base)
        a_spans, b_spans = spans(a, b)
        pairs.append(
            {
                "id": item["id"],
                "genre": item.get("genre", ""),
                "a": a,
                "b": b,
                "aSpans": a_spans,
                "bSpans": b_spans,
            }
        )

    lines = [
        "// 生成ファイル: site/build_pairs.py で作り直す。",
        "export type Pair = {",
        "  id: string;",
        "  genre: string;",
        "  a: string;",
        "  b: string;",
        "  aSpans: [number, number][];",
        "  bSpans: [number, number][];",
        "};",
        "",
        "export const PAIRS: Pair[] = [",
    ]
    for pair in pairs:
        lines.append(json.dumps(pair, ensure_ascii=False) + ",")
    lines.append("];")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(pairs)} ペアを {OUT} に書きました")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
