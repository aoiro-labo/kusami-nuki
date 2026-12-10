#!/usr/bin/env python3
"""ドキュメント類を kusami-nuki 自身で点検する。

使い方:
    python3 evals/check_docs.py                 # 現在の候補数を表示
    python3 evals/check_docs.py --strict        # ベースラインから増えていたら失敗
    python3 evals/check_docs.py --update-baseline

候補には型の名前そのものへの言及（引用）も含まれる。増えた候補を読んで、
言及か使用かを見分け、使用として直した場合だけベースラインを更新する。
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINT = ROOT / "skills/kusami-nuki/scripts/kusami_lint.py"
DETECT = ROOT / "skills/kusami-nuki/scripts/kusami_detect.py"
BASELINE = ROOT / ".kusami-docs-baseline.json"
ENV = dict(os.environ, PYTHONIOENCODING="utf-8")

DOC_GLOBS = [
    "README.md",
    "CHANGELOG.md",
    "docs/**/*.md",
    "evals/**/README.md",
    "site/**/*.md",
    "skills/**/SKILL.md",
]


IGNORE_PARTS = {"node_modules", ".git", ".cloudflare", "dist", ".wrangler"}


def docs() -> list[Path]:
    found: set[Path] = set()
    for pattern in DOC_GLOBS:
        for path in ROOT.glob(pattern):
            if not path.is_file():
                continue
            rel = path.relative_to(ROOT)
            if IGNORE_PARTS & set(rel.parts):
                continue
            if any(part.startswith(".") for part in rel.parts):
                continue
            found.add(path.resolve())
    return sorted(found)


def run_json(script: Path, path: Path):
    r = subprocess.run(
        [sys.executable, str(script), str(path), "--json"],
        capture_output=True, text=True, encoding="utf-8", env=ENV,
    )
    if r.returncode != 0:
        raise SystemExit(r.stderr)
    return json.loads(r.stdout)


def measure(path: Path) -> dict:
    lint = run_json(LINT, path)
    detect = run_json(DETECT, path)["metrics"]
    return {"lint": len(lint), "detect_categories": detect["候補カテゴリ数"]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--update-baseline", action="store_true")
    args = ap.parse_args()

    current = {
        str(p.relative_to(ROOT)).replace("\\", "/"): measure(p)
        for p in docs()
    }

    if args.update_baseline:
        BASELINE.write_text(
            json.dumps(current, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"updated {BASELINE.name}")
        return 0

    baseline = {}
    if BASELINE.exists():
        baseline = json.loads(BASELINE.read_text(encoding="utf-8"))

    increased = []
    for name, m in current.items():
        b = baseline.get(name)
        if b is None:
            state = "new"
            increased.append(name)
        elif m["lint"] > b["lint"] or m["detect_categories"] > b["detect_categories"]:
            state = "increased"
            increased.append(name)
        elif m["lint"] < b["lint"] or m["detect_categories"] < b["detect_categories"]:
            state = "decreased"
        else:
            state = ""
        print(f"{name}: lint {m['lint']} / detect {m['detect_categories']} {state}")

    if args.strict and increased:
        print(
            "\n候補が増えたドキュメント: " + ", ".join(increased),
            file=sys.stderr,
        )
        print(
            "言及か使用かを見分けて直し、直した場合だけ "
            "`python3 evals/check_docs.py --update-baseline` で更新してください。",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
