#!/usr/bin/env python3
"""生成から A/B、集計までを1コマンドで回す。

判断（どちらがよいか、なぜか）だけを人が行い、それ以外はこのスクリプトが進める。
生成コマンドと適用コマンドは設定ファイルで差し替える。

使い方:
    python3 evals/ab/pipeline.py run --config evals/ab/pipeline.example.json
    python3 evals/ab/pipeline.py run --config my.json --no-generate --no-apply
    python3 evals/ab/pipeline.py report --config my.json
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")


def load_config(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def fill(value, values: dict) -> str:
    text = str(value)
    for key, replacement in values.items():
        text = text.replace("{" + key + "}", str(replacement))
    return text


def fill_list(items: list, values: dict) -> list[str]:
    return [fill(item, values) for item in items]


def resolve_command(cmd: list[str]) -> list[str]:
    exe = shutil.which(cmd[0])
    if exe is None:
        raise SystemExit(
            f"実行ファイルが見つかりません: {cmd[0]}\n"
            "pipeline の generate_command / apply_command を、環境にあるコマンドに変えてください。"
        )
    resolved = [exe, *cmd[1:]]
    # Windows の .cmd / .bat は CreateProcess で直接起動できないため cmd /c を挟む
    if os.name == "nt" and exe.lower().endswith((".cmd", ".bat")):
        resolved = [
            os.environ.get("COMSPEC", "cmd.exe"),
            "/d",
            "/s",
            "/c",
            subprocess.list2cmdline(resolved),
        ]
    return resolved


def run_command(cmd: list[str], stdin: str | None = None) -> str:
    if not cmd:
        raise SystemExit("コマンドが空です")
    resolved = resolve_command(cmd)
    try:
        r = subprocess.run(
            resolved,
            input=stdin,
            stdin=subprocess.DEVNULL if stdin is None else None,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=ENV,
        )
    except OSError as error:
        raise SystemExit(f"コマンドを起動できません: {cmd[0]}（{error}）") from error
    if r.returncode != 0:
        sys.stderr.write(r.stderr)
        raise SystemExit(f"コマンドが失敗しました（終了コード {r.returncode}）: {cmd[0]}")
    return r.stdout


def validate_config(cfg: dict) -> None:
    for key in ("generate_command", "apply_command"):
        cmd = cfg.get(key) or []
        if cmd and shutil.which(cmd[0]) is None:
            raise SystemExit(
                f"{key} の実行ファイルが見つかりません: {cmd[0]}\n"
                "pipeline.example.json をコピーし、環境にあるコマンドへ変えてください。"
            )
    models = cfg.get("models") or []
    if models and all(model in ("model-a", "model-b") for model in models):
        raise SystemExit(
            "models がサンプルのままです。pipeline.example.json をコピーして、"
            "実際のモデル名に変えてください。"
        )


def clean(text: str) -> str:
    text = text.replace("\r\n", "\n").strip()
    if text.startswith("```"):
        lines = text.split("\n")
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text


def folder_of(cfg: dict, model: str, case: dict) -> Path:
    return Path(cfg["output_root"]) / model / str(case["genre"]) / str(case["id"])


def write_meta(folder: Path, model: str, case: dict) -> None:
    path = folder / "meta.json"
    meta = {}
    if path.is_file():
        try:
            meta = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            meta = {}
    meta.update(
        {
            "model": model,
            "genre": str(case.get("genre", "")),
            "length": str(case.get("length", "")),
        }
    )
    path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def generate(cfg: dict, force: bool) -> None:
    models = cfg.get("models") or []
    cases = cfg.get("cases") or []
    command = cfg.get("generate_command") or []
    if not models or not cases:
        print("models / cases がないので生成を飛ばします。")
        return
    if not command:
        raise SystemExit("generate_command がありません。")

    for model in models:
        for case in cases:
            folder = folder_of(cfg, model, case)
            before = folder / "before.md"
            if before.exists() and not force:
                print(f"skip（既存）: {before}")
                continue
            values = {
                "model": model,
                "prompt": case.get("prompt", ""),
                "genre": case.get("genre", ""),
                "length": case.get("length", ""),
                "id": case.get("id", ""),
            }
            raw = clean(run_command(fill_list(command, values)))
            folder.mkdir(parents=True, exist_ok=True)
            before.write_text(raw + "\n", encoding="utf-8")
            write_meta(folder, model, case)
            print(f"生成: {before}")


def apply(cfg: dict, force: bool) -> None:
    models = cfg.get("models") or []
    cases = cfg.get("cases") or []
    command = cfg.get("apply_command") or []
    if not models or not cases or not command:
        print("apply_command / models / cases がないので適用を飛ばします。")
        return

    uses_input = any("{input}" in str(item) for item in command)
    for model in models:
        for case in cases:
            folder = folder_of(cfg, model, case)
            before = folder / "before.md"
            after = folder / "after.md"
            if not before.is_file():
                print(f"skip（生の出力なし）: {before}")
                continue
            if after.exists() and not force:
                print(f"skip（既存）: {after}")
                continue
            raw = before.read_text(encoding="utf-8")
            values = {
                "model": model,
                "prompt": case.get("prompt", ""),
                "genre": case.get("genre", ""),
                "length": case.get("length", ""),
                "id": case.get("id", ""),
                "input": raw,
                "before": str(before),
                "after": str(after),
            }
            applied = clean(run_command(fill_list(command, values), stdin=None if uses_input else raw))
            after.write_text(applied + "\n", encoding="utf-8")
            print(f"適用: {after}")


def build_pairs(cfg: dict) -> None:
    cmd = [
        sys.executable,
        str(HERE / "make_pairs.py"),
        "--root",
        str(cfg["output_root"]),
        "--out",
        str(cfg["pairs_out"]),
    ]
    print(run_command(cmd).strip())


def run_test(cfg: dict, open_browser: bool) -> None:
    cmd = [
        sys.executable,
        str(HERE / "ab_test.py"),
        "--pairs",
        str(cfg["pairs_out"]),
        "--port",
        str(cfg.get("port", 8765)),
        "--results",
        str(cfg.get("results_dir", "evals/ab/results")),
    ]
    if open_browser:
        cmd.append("--open")
    try:
        r = subprocess.run(cmd, env=ENV)
        if r.returncode != 0:
            raise SystemExit(f"A/B サーバーが終了コード {r.returncode} で止まりました")
    except KeyboardInterrupt:
        pass


def collect_report(cfg: dict) -> str:
    parts = []
    results = cfg.get("results_dir", "evals/ab/results")
    if Path(results).exists():
        summary = run_command([sys.executable, str(HERE / "summarize.py"), str(results)])
        parts.append("## A/B 集計\n\n" + summary.strip())
    else:
        parts.append("## A/B 集計\n\n記録がありません。")

    stats = run_command(
        [
            sys.executable,
            str(HERE / "model_stats.py"),
            "--root",
            str(cfg["output_root"]),
            "--results",
            str(results),
        ]
    )
    parts.append("## モデル別の傾向\n\n" + stats.strip())
    return "\n\n".join(parts)


def write_report(cfg: dict, open_browser: bool = False) -> str:
    report = collect_report(cfg)
    report_dir = Path(cfg.get("report_dir", "evals/ab/reports"))
    report_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = report_dir / f"report-{stamp}.md"
    path.write_text("# A/B レポート\n\n" + report + "\n", encoding="utf-8")
    print(report)
    print(f"\nレポート: {path}")
    return str(path)


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)

    run = sub.add_parser("run")
    run.add_argument("--config", required=True)
    run.add_argument("--force", action="store_true")
    run.add_argument("--no-generate", action="store_true")
    run.add_argument("--no-apply", action="store_true")
    run.add_argument("--no-test", action="store_true")
    run.add_argument("--open", action="store_true")

    report = sub.add_parser("report")
    report.add_argument("--config", required=True)

    args = parser.parse_args()
    cfg = load_config(Path(args.config))

    if args.cmd == "report":
        write_report(cfg)
        return 0

    if not args.no_generate:
        validate_config({"generate_command": cfg.get("generate_command"), "models": cfg.get("models")})
    if not args.no_apply:
        validate_config({"apply_command": cfg.get("apply_command")})
    if not args.no_generate:
        generate(cfg, args.force)
    if not args.no_apply:
        apply(cfg, args.force)
    build_pairs(cfg)
    if not args.no_test:
        run_test(cfg, args.open)
    write_report(cfg)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
