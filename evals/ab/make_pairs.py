#!/usr/bin/env python3
"""生成した文章のフォルダから、A/B 用の pairs.json を作る。

想定する置き方:
    evals/corpus/generated/<model>/<genre>/<case>/a.md  （または before.md）
    evals/corpus/generated/<model>/<genre>/<case>/b.md  （または after.md）
    evals/corpus/generated/<model>/<genre>/<case>/meta.json （任意）

meta.json に {"genre": "ブログ"} があれば、その値をジャンルに使う。
なければフォルダ名から推測する。

使い方:
    python3 evals/ab/make_pairs.py --root evals/corpus/generated --out evals/ab/pairs.generated.json
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path


def pair_files(folder: Path) -> tuple[Path, Path] | None:
    if (folder / "a.md").is_file() and (folder / "b.md").is_file():
        return folder / "a.md", folder / "b.md"
    if (folder / "before.md").is_file() and (folder / "after.md").is_file():
        return folder / "before.md", folder / "after.md"
    return None


def genre_of(folder: Path, root: Path) -> str:
    meta = folder / "meta.json"
    if meta.is_file():
        try:
            data = json.loads(meta.read_text(encoding="utf-8"))
            if isinstance(data.get("genre"), str) and data["genre"]:
                return data["genre"]
        except (ValueError, OSError):
            pass
    parts = folder.relative_to(root).parts
    # <model>/<genre>/<case> なら genre、<genre>/<case> なら genre を使う
    if len(parts) >= 3:
        return parts[1]
    return parts[0] if parts else ""


def rel(path: Path, base: Path) -> str:
    return os.path.relpath(path, base).replace("\\", "/")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    root = Path(args.root).resolve()
    out = Path(args.out).resolve()
    if not root.is_dir():
        raise SystemExit(f"フォルダがありません: {root}")

    pairs = []
    for folder in sorted(p for p in root.rglob("*") if p.is_dir()):
        files = pair_files(folder)
        if files is None:
            continue
        a, b = files
        pair_id = rel(folder, root)
        pairs.append(
            {
                "id": pair_id,
                "genre": genre_of(folder, root),
                "a_file": rel(a, out.parent),
                "b_file": rel(b, out.parent),
            }
        )

    if not pairs:
        raise SystemExit("a.md/b.md か before.md/after.md の組が見つかりません")

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps({"pairs": pairs}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"{len(pairs)} ペアを {out} に書きました")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
