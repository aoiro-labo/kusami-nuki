#!/usr/bin/env python3
"""A/B 読み比べツール。

2つの文を左右ランダムに並べ、どちらがよいかを理由つきで記録する。
どちらが元の A/B かは、記録するまで表示しない。
判定基準は使う人が決める。このツールは点数や合否を出さない。

使い方:
    python3 evals/ab/ab_test.py --pairs evals/ab/pairs.example.json
    python3 evals/ab/ab_test.py --pairs pairs.json --port 8765 --open
"""

from __future__ import annotations

import argparse
import json
import re
import secrets
import threading
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
RESULTS_DIR = HERE / "results"
PAIRS: list[dict] = []
SESSIONS: dict[str, dict[str, dict[str, str]]] = {}
LOCK = threading.Lock()
SID_RE = re.compile(r"[A-Za-z0-9_-]{8,64}")


def side_text(item: dict, key: str, base: Path) -> str:
    if key in item:
        return str(item[key])
    name = item.get(key + "_file")
    if not name:
        raise SystemExit(f"{key} か {key}_file が必要です: {item.get('id')}")
    return (base / str(name)).read_text(encoding="utf-8")


def load_manifest(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    base = path.parent
    pairs = []
    for item in data.get("pairs", []):
        pairs.append(
            {
                "id": str(item["id"]),
                "genre": str(item.get("genre", "")),
                "a": side_text(item, "a", base),
                "b": side_text(item, "b", base),
            }
        )
    if not pairs:
        raise SystemExit("pairs が空です")
    return pairs


def valid_sid(sid: str) -> bool:
    return bool(SID_RE.fullmatch(sid))


def session_order(sid: str, pair: dict) -> dict[str, str]:
    with LOCK:
        order = SESSIONS.setdefault(sid, {})
        if pair["id"] not in order:
            first = "a" if secrets.randbelow(2) == 0 else "b"
            order[pair["id"]] = {
                "left": first,
                "right": "b" if first == "a" else "a",
            }
        return dict(order[pair["id"]])


class Handler(BaseHTTPRequestHandler):
    server_version = "KusamiAB/1.0"

    def log_message(self, fmt, *args):  # noqa: A003 - stdlib signature
        return

    def _json(self, obj: dict, status: int = 200) -> None:
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _html(self) -> None:
        body = HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 - stdlib signature
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self._html()
            return
        if parsed.path == "/health":
            self._json({"ok": True})
            return
        if parsed.path == "/api/pairs":
            sid = (parse_qs(parsed.query).get("sid") or [""])[0]
            if not valid_sid(sid):
                self._json({"error": "sid"}, 400)
                return
            out = []
            for pair in PAIRS:
                order = session_order(sid, pair)
                out.append(
                    {
                        "id": pair["id"],
                        "genre": pair["genre"],
                        "left": pair[order["left"]],
                        "right": pair[order["right"]],
                    }
                )
            self._json({"pairs": out})
            return
        self._json({"error": "not found"}, 404)

    def do_POST(self) -> None:  # noqa: N802 - stdlib signature
        path = urlparse(self.path).path
        if path == "/api/finish":
            self._json({"ok": True})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        if path != "/api/vote":
            self._json({"error": "not found"}, 404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self._json({"error": "bad json"}, 400)
            return

        sid = str(data.get("sid", ""))
        if not valid_sid(sid):
            self._json({"error": "sid"}, 400)
            return
        pair = next((p for p in PAIRS if p["id"] == data.get("pair_id")), None)
        choice = data.get("choice")
        if pair is None or choice not in ("left", "right", "tie"):
            self._json({"error": "pair or choice"}, 400)
            return

        order = session_order(sid, pair)
        label = "tie" if choice == "tie" else order[choice]
        row = {
            "at": datetime.now(timezone.utc).isoformat(),
            "session": sid,
            "pair_id": pair["id"],
            "genre": pair["genre"],
            "position": choice,
            "label": label,
            "left": order["left"],
            "right": order["right"],
            "reason": str(data.get("reason", ""))[:2000],
            "tags": [str(t)[:40] for t in data.get("tags", []) if isinstance(t, str)][:20],
            "elapsed_ms": int(data.get("elapsed_ms", 0) or 0),
        }

        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        path = RESULTS_DIR / f"{sid}.jsonl"
        with LOCK:
            with path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")

        self._json(
            {
                "ok": True,
                "revealed": {
                    "left": order["left"],
                    "right": order["right"],
                    "chosen": label,
                },
            }
        )


HTML = """<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>A/B 読み比べ</title>
<style>
  :root {
    --bg: #f7f6f2; --card: #ffffff; --ink: #25231f; --muted: #777167;
    --line: #ded8cc; --accent: #2f6b52; --accent-weak: #e3efe8;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --bg: #1d1c1a; --card: #262522; --ink: #eeeae0; --muted: #a8a196;
      --line: #3d3a34; --accent: #8fc9ab; --accent-weak: #2b3a32;
    }
  }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--bg); color: var(--ink);
         font-family: system-ui, -apple-system, "Segoe UI", sans-serif; line-height: 1.7; }
  header { display: flex; align-items: baseline; justify-content: space-between;
           gap: 1rem; padding: 1rem 1.5rem; border-bottom: 1px solid var(--line); }
  header strong { font-size: 1.05rem; letter-spacing: .04em; }
  #progress { color: var(--muted); font-variant-numeric: tabular-nums; }
  .head-right { display: flex; align-items: center; gap: .8rem; }
  .hint { margin: 1rem 1.5rem 0; color: var(--muted); font-size: .9rem; }
  main { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem;
         padding: 1rem 1.5rem; align-items: start; }
  @media (max-width: 760px) { main { grid-template-columns: 1fr; } }
  .panel { background: var(--card); border: 2px solid var(--line); border-radius: 10px;
           padding: 1rem 1.2rem; cursor: pointer; min-height: 260px;
           transition: border-color .12s, background .12s; }
  .panel:hover { border-color: var(--accent); }
  .panel.selected { border-color: var(--accent); background: var(--accent-weak); }
  .panel h2 { margin: 0 0 .6rem; font-size: .85rem; color: var(--muted);
              letter-spacing: .12em; text-transform: uppercase; }
  .panel pre { margin: 0; white-space: pre-wrap; word-break: break-word;
               font-family: inherit; font-size: .98rem; }
  .panel .key { float: right; color: var(--muted); font-size: .8rem; }
  section { padding: 0 1.5rem 1rem; }
  .tags { display: flex; flex-wrap: wrap; gap: .4rem; margin-bottom: .7rem; }
  .chip { border: 1px solid var(--line); background: var(--card); color: var(--ink);
          border-radius: 999px; padding: .3rem .7rem; font-size: .85rem; cursor: pointer; }
  .chip.on { border-color: var(--accent); background: var(--accent-weak); }
  textarea { width: 100%; min-height: 76px; resize: vertical; padding: .6rem .7rem;
             border: 1px solid var(--line); border-radius: 8px; background: var(--card);
             color: var(--ink); font: inherit; }
  .actions { display: flex; gap: .6rem; margin-top: .7rem; }
  button { border: 0; border-radius: 8px; padding: .55rem 1rem; font: inherit;
           background: var(--accent); color: #fff; cursor: pointer; }
  button:disabled { opacity: .4; cursor: default; }
  button.ghost { background: transparent; color: var(--muted); border: 1px solid var(--line); }
  footer { min-height: 2.5rem; padding: 0 1.5rem 2rem; color: var(--muted); font-size: .9rem; }
  .done { padding: 2rem 1.5rem; }
  .done h1 { font-size: 1.2rem; }
</style>
</head>
<body>
<header>
  <strong>A/B 読み比べ</strong>
  <div class="head-right">
    <span id="progress"></span>
    <button id="finish" class="ghost">終了して集計</button>
  </div>
</header>
<p class="hint">左右はランダムです。どちらが元の A/B かは、記録するまで表示されません。判定基準はあなたが決めてください。1 / 2 / 3 キーでも選べます。</p>
<main id="pairs"></main>
<section id="editor" hidden>
  <div class="tags" id="tags"></div>
  <textarea id="reason" placeholder="なぜこちらがよいか（任意）"></textarea>
  <div class="actions">
    <button id="submit" disabled>記録して次へ</button>
    <button id="skip" class="ghost">スキップ</button>
  </div>
</section>
<footer id="status"></footer>
<script>
const TAGS = ["読みやすい", "リズムがよい", "具体性がある", "構成がよい", "語彙が自然", "意味が保たれている", "不快感が少ない", "その他"];
let sid = localStorage.getItem("kusami-ab-sid");
if (!sid) {
  sid = (crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + Math.random().toString(36).slice(2)).replace(/-/g, "");
  localStorage.setItem("kusami-ab-sid", sid);
}
let pairs = [];
let index = 0;
let choice = null;
let started = Date.now();
const selectedTags = new Set();

const $ = (id) => document.getElementById(id);

function setStatus(text) { $("status").textContent = text || ""; }

function renderTags() {
  $("tags").textContent = "";
  for (const tag of TAGS) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "chip" + (selectedTags.has(tag) ? " on" : "");
    b.textContent = tag;
    b.addEventListener("click", () => {
      if (selectedTags.has(tag)) selectedTags.delete(tag); else selectedTags.add(tag);
      renderTags();
    });
    $("tags").appendChild(b);
  }
}

function select(side) {
  choice = side;
  document.querySelectorAll(".panel").forEach((p) => {
    p.classList.toggle("selected", p.dataset.side === side);
  });
  $("submit").disabled = false;
}

function render() {
  $("pairs").textContent = "";
  $("editor").hidden = false;
  selectedTags.clear();
  renderTags();
  $("reason").value = "";
  $("submit").disabled = true;
  choice = null;
  started = Date.now();

  if (index >= pairs.length) {
    $("editor").hidden = true;
    $("progress").textContent = "";
    const done = document.createElement("div");
    done.className = "done";
    const h = document.createElement("h1");
    h.textContent = "このセッションのペアは終わりです。";
    const p = document.createElement("p");
    p.textContent = "記録は evals/ab/results/ に JSONL で残っています。集計は summarize.py で行えます。";
    done.append(h, p);
    $("pairs").appendChild(done);
    setStatus("");
    return;
  }

  const pair = pairs[index];
  $("progress").textContent = (index + 1) + " / " + pairs.length + (pair.genre ? " ・ " + pair.genre : "");
  setStatus("");

  for (const side of ["left", "right"]) {
    const panel = document.createElement("article");
    panel.className = "panel";
    panel.dataset.side = side;
    panel.tabIndex = 0;
    const h = document.createElement("h2");
    h.textContent = side === "left" ? "左" : "右";
    const key = document.createElement("span");
    key.className = "key";
    key.textContent = side === "left" ? "1" : "2";
    h.appendChild(key);
    const pre = document.createElement("pre");
    pre.textContent = pair[side];
    panel.append(h, pre);
    panel.addEventListener("click", () => select(side));
    panel.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); select(side); }
    });
    $("pairs").appendChild(panel);
  }
}

async function load() {
  const res = await fetch("/api/pairs?sid=" + encodeURIComponent(sid));
  if (!res.ok) { setStatus("ペアを読めませんでした。"); return; }
  const data = await res.json();
  pairs = data.pairs || [];
  index = 0;
  render();
}

async function submit() {
  if (choice === null) return;
  const pair = pairs[index];
  const payload = {
    sid,
    pair_id: pair.id,
    choice,
    reason: $("reason").value,
    tags: Array.from(selectedTags),
    elapsed_ms: Date.now() - started,
  };
  const res = await fetch("/api/vote", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) { setStatus("記録できませんでした。"); return; }
  const data = await res.json();
  const r = data.revealed;
  const label = (side) => r[side] === "a" ? "A" : "B";
  const chosen = choice === "tie" ? "引き分け" : (choice === "left" ? "左" : "右");
  setStatus("記録しました（" + chosen + "）。左は " + label("left") + "、右は " + label("right") + " でした。");
  index += 1;
  setTimeout(render, 650);
}

$("submit").addEventListener("click", submit);
$("skip").addEventListener("click", () => { index += 1; render(); });
$("finish").addEventListener("click", async () => {
  setStatus("集計に移ります。このタブは閉じて大丈夫です。");
  $("submit").disabled = true;
  $("skip").disabled = true;
  await fetch("/api/finish", { method: "POST" });
});

document.addEventListener("keydown", (e) => {
  const tag = (e.target && e.target.tagName) || "";
  if (tag === "TEXTAREA" || tag === "INPUT") return;
  if (e.key === "1") { e.preventDefault(); select("left"); }
  else if (e.key === "2") { e.preventDefault(); select("right"); }
  else if (e.key === "3") { e.preventDefault(); select("tie"); }
  else if (e.key === "Enter" && !$("submit").disabled) { e.preventDefault(); submit(); }
  else if (e.key.toLowerCase() === "s") { e.preventDefault(); index += 1; render(); }
});

load();
</script>
</body>
</html>
"""


def main() -> int:
    global PAIRS, RESULTS_DIR
    parser = argparse.ArgumentParser()
    parser.add_argument("--pairs", required=True, help="ペアの JSON ファイル")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--open", action="store_true", help="ブラウザを開く")
    parser.add_argument("--results", default=str(RESULTS_DIR), help="結果の保存先")
    args = parser.parse_args()

    PAIRS = load_manifest(Path(args.pairs))
    RESULTS_DIR = Path(args.results)

    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://127.0.0.1:{args.port}/"
    print(f"A/B 読み比べ: {url}  ({len(PAIRS)} ペア)")
    print(f"結果: {RESULTS_DIR}")
    if args.open:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
