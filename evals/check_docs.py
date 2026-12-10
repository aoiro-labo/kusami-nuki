#!/usr/bin/env python3
"""ドキュメント類を kusami-nuki と yomiyasu の両方で点検する。

使い方:
    python3 evals/check_docs.py                 # 現在の候補数を表示
    python3 evals/check_docs.py --strict        # ベースラインから増えていたら失敗
    python3 evals/check_docs.py --update-baseline

yomiyasu の lint が見つかった場合は、その指摘が kusami-nuki 側でも
候補になっているかを照合する。対応する検出がない指摘は「未対応」として
表示し、--strict では失敗する。

候補には型の名前そのものへの言及（引用）も含まれる。増えた候補を読んで、
言及か使用かを見分け、使用として直した場合だけベースラインを更新する。
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent
LINT = ROOT / "skills/kusami-nuki/scripts/kusami_lint.py"
DETECT = ROOT / "skills/kusami-nuki/scripts/kusami_detect.py"
BASELINE = ROOT / ".kusami-docs-baseline.json"
ENV = dict(os.environ, PYTHONIOENCODING="utf-8")

DOC_GLOBS = [
    "README.md",
    "CREDITS.md",
    "CHANGELOG.md",
    "docs/**/*.md",
    "evals/**/README.md",
    "skills/**/SKILL.md",
]

IGNORE_PARTS = {"node_modules", ".git", ".cloudflare", "dist", ".wrangler"}

# yomiyasu の規則と、kusami-nuki 側で同じ層を見る検出。
# "kind" は lint の候補名、"metric" は detect の候補カテゴリ名。
YOMIYASU_RULES = {
    "excess_list": ("metric", "箇条書き比率%"),
    "excess_bold": ("metric", "太字/1000字"),
    "katakana_term": ("metric", "カタカナ語/1000字"),
    "emoji_prohibited": ("metric", "絵文字"),
    "negative_parallelism": ("kind", ("否定対比", "引用内の否定対比")),
    "negative_parallelism_density": ("kind", ("否定対比", "引用内の否定対比")),
    "count_declaration": ("kind", "数の宣言"),
    "pause_comma": ("kind", "短い主題の読点"),
    "slop_vocabulary": ("kind", "スロップ語彙"),
    "metaphor_verb": ("kind", "比喩動詞"),
    "metaphor_label": ("kind", "比喩の見出し"),
    "say_hedge": ("kind", "言い切りを避ける"),
    "trailing_colon": ("kind", "行末のコロン"),
    "bold_label_list": ("kind", "太字ラベル"),
    "calque": ("kind", "直訳調"),
    "renyo_noun": ("kind", "直訳調"),
    "sentence_end_repetition": ("kind", "文末の同型反復"),
    "short_mochiron": ("kind", "もちろん"),
    "dash_decoration": ("kind", "ダッシュの演出"),
    "dash_insertion": ("kind", "ダッシュの演出"),
    "meta_filler": ("kind", "姿勢の宣言"),
    "fragment_run": ("kind", "未完の文"),
}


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
    detected = run_json(DETECT, path)
    return {
        "lint": len(lint),
        "detect_categories": detected["metrics"]["候補カテゴリ数"],
        "lint_findings": lint,
        "detect_flags": detected["flags"],
    }


def find_yomiyasu(explicit: Optional[str]) -> Optional[Path]:
    candidates = []
    if explicit:
        candidates.append(Path(explicit))
    env = os.environ.get("YOMIYASU_LINT")
    if env:
        candidates.append(Path(env))
    candidates.extend([
        ROOT.parent / "yomiyasu/scripts/yomiyasu_lint.py",
        Path.home() / ".agents/skills/yomiyasu/scripts/yomiyasu_lint.py",
        Path.home() / ".claude/skills/yomiyasu/scripts/yomiyasu_lint.py",
    ])
    for pattern in (
        "*/.agents/skills/yomiyasu/scripts/yomiyasu_lint.py",
        "*/.claude/skills/yomiyasu/scripts/yomiyasu_lint.py",
    ):
        candidates.extend(Path.home().glob(pattern))
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def yomiyasu_findings(lint: Path, path: Path) -> list[dict]:
    r = subprocess.run(
        [sys.executable, str(lint), "--json", str(path)],
        capture_output=True, text=True, encoding="utf-8", env=ENV,
    )
    if r.returncode != 0:
        raise SystemExit(r.stderr)
    return json.loads(r.stdout).get("findings", [])


def is_covered(finding: dict, measured: dict) -> bool:
    mapped = YOMIYASU_RULES.get(finding["rule"])
    if mapped is None:
        return False
    kind, names = mapped
    if isinstance(names, str):
        names = (names,)
    if kind == "metric":
        return any(flag.startswith(name + ":") for name in names for flag in measured["detect_flags"])
    return any(
        item["line"] == finding["line"] and item["kind"] in names
        for item in measured["lint_findings"]
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--update-baseline", action="store_true")
    ap.add_argument("--yomiyasu", help="yomiyasu_lint.py のパス")
    ap.add_argument("--no-yomiyasu", action="store_true")
    ap.add_argument("--require-yomiyasu", action="store_true")
    args = ap.parse_args()

    yomiyasu = None if args.no_yomiyasu else find_yomiyasu(args.yomiyasu)
    if not args.no_yomiyasu and yomiyasu is None:
        print("yomiyasu: 見つからないため、クロスチェックを省略します", file=sys.stderr)
        if args.require_yomiyasu:
            print(
                "yomiyasu が必要です。--yomiyasu か環境変数 YOMIYASU_LINT で指定してください。",
                file=sys.stderr,
            )
            return 1

    current = {}
    gaps = {}
    unmapped = set()
    for path in docs():
        name = str(path.relative_to(ROOT)).replace("\\", "/")
        current[name] = measure(path)
        if yomiyasu:
            findings = yomiyasu_findings(yomiyasu, path)
            uncovered = []
            for finding in findings:
                if finding["rule"] not in YOMIYASU_RULES:
                    unmapped.add(finding["rule"])
                elif not is_covered(finding, current[name]):
                    uncovered.append(f"{finding['rule']} L{finding['line']}")
            if uncovered:
                gaps[name] = uncovered

    if args.update_baseline:
        BASELINE.write_text(
            json.dumps(
                {
                    key: {
                        "lint": value["lint"],
                        "detect_categories": value["detect_categories"],
                    }
                    for key, value in current.items()
                },
                ensure_ascii=False,
                indent=2,
            ) + "\n",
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

    if yomiyasu:
        print(f"\nyomiyasu: {yomiyasu}")
        for name, items in gaps.items():
            print(f"  未対応 {name}: {len(items)} 件")
            for item in items[:8]:
                print(f"    {item}")

    if unmapped:
        print(
            "\nyomiyasu の規則に対応する kusami-nuki の検出がありません: "
            + ", ".join(sorted(unmapped)),
            file=sys.stderr,
        )
    if args.strict and (increased or gaps or unmapped):
        if increased:
            print(
                "\n候補が増えたドキュメント: " + ", ".join(increased),
                file=sys.stderr,
            )
            print(
                "言及か使用かを見分けて直し、直した場合だけ "
                "`python3 evals/check_docs.py --update-baseline` で更新してください。",
                file=sys.stderr,
            )
        if gaps:
            print(
                "\nyomiyasu が指摘したのに kusami-nuki が候補にしていない箇所があります。"
                " 検出器を足すか、本文を直してください。",
                file=sys.stderr,
            )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
