#!/usr/bin/env python3
"""kusami_diff.py — 校閲前後の段落単位の差分を要約する。

使い方:
    python3 kusami_diff.py <before> <after>

段落（空行区切りではなく1行1段落の形式）単位で、残った段落・消えた段落・
増えた段落の数を出し、消えた段落と増えた段落を先頭だけ並べる。
全文の差分ではなく、校閲で何が動いたかを掴むための要約。
"""

import difflib
import sys
from pathlib import Path


def paras(path):
    return [l.strip() for l in Path(path).read_text(encoding="utf-8").split("\n") if l.strip()]


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        print("usage: kusami_diff.py <before> <after>", file=sys.stderr)
        return 2
    before, after = paras(args[0]), paras(args[1])
    sm = difflib.SequenceMatcher(a=before, b=after, autojunk=False)
    removed, added, kept = [], [], 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            kept += i2 - i1
        elif tag in ("delete", "replace"):
            removed.extend(before[i1:i2])
        if tag in ("insert", "replace"):
            added.extend(after[j1:j2])
    print(f"段落: {len(before)} → {len(after)}（そのまま残った段落 {kept}）")
    print(f"消えた段落: {len(removed)} / 増えた段落: {len(added)}")
    for label, items in (("消えた", removed), ("増えた", added)):
        for t in items[:10]:
            print(f"{label}: {t[:60]}")
        if len(items) > 10:
            print(f"{label}: ほか {len(items) - 10} 件")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
