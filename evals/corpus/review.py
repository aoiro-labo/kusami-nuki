#!/usr/bin/env python3
"""raw corpus の行単位フィードバックツール。

使い方:
    python evals/corpus/review.py
    python evals/corpus/review.py --port 8766

本文の行をクリックし、誤字・表記・表現・意味の変化などを報告する。
結果は evals/corpus/raw/feedback.jsonl に1行ずつ残る。
"""

from __future__ import annotations

import argparse
import json
import threading
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "raw"
INDEX = RAW / "index.json"
FEEDBACK = RAW / "feedback.jsonl"
LOCK = threading.Lock()


def load_index() -> list[dict]:
    if not INDEX.is_file():
        return []
    data = json.loads(INDEX.read_text(encoding="utf-8"))
    return data.get("items", [])


def read_lines(path: Path) -> list[str]:
    if not path.is_file():
        return []
    return path.read_text(encoding="utf-8").splitlines()


def item_by_id(item_id: str) -> dict | None:
    return next((item for item in load_index() if item["id"] == item_id), None)


class Handler(BaseHTTPRequestHandler):
    server_version = "KusamiReview/1.0"

    def log_message(self, fmt, *args):
        return

    def _json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _html(self):
        body = HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self._html()
            return
        if parsed.path == "/api/files":
            items = []
            for item in load_index():
                applied = item.get("applied_file")
                items.append(
                    {
                        "id": item["id"],
                        "genre": item.get("genre", ""),
                        "style": item.get("style", ""),
                        "chars": item.get("chars", 0),
                        "has_applied": bool(applied and (RAW / applied).is_file()),
                    }
                )
            self._json({"items": items})
            return
        if parsed.path == "/api/text":
            item_id = (parse_qs(parsed.query).get("id") or [""])[0]
            item = item_by_id(item_id)
            if item is None:
                self._json({"error": "not found"}, 404)
                return
            raw = read_lines(RAW / item["file"])
            applied_file = item.get("applied_file")
            applied = read_lines(RAW / applied_file) if applied_file else []
            self._json({"raw": raw, "applied": applied})
            return
        if parsed.path == "/api/feedback":
            item_id = (parse_qs(parsed.query).get("id") or [""])[0]
            rows = []
            if FEEDBACK.is_file():
                for line in FEEDBACK.read_text(encoding="utf-8").splitlines():
                    if not line.strip():
                        continue
                    row = json.loads(line)
                    if not item_id or row.get("id") == item_id:
                        rows.append(row)
            self._json({"items": rows[-100:]})
            return
        self._json({"error": "not found"}, 404)

    def do_POST(self):
        if urlparse(self.path).path != "/api/feedback":
            self._json({"error": "not found"}, 404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self._json({"error": "bad json"}, 400)
            return
        item_id = str(data.get("id", ""))
        if item_by_id(item_id) is None:
            self._json({"error": "id"}, 400)
            return
        side = str(data.get("side", ""))
        if side not in ("raw", "applied"):
            self._json({"error": "side"}, 400)
            return
        row = {
            "at": datetime.now(timezone.utc).isoformat(),
            "id": item_id,
            "side": side,
            "line": int(data.get("line", 0) or 0),
            "excerpt": str(data.get("excerpt", ""))[:300],
            "category": str(data.get("category", ""))[:40],
            "comment": str(data.get("comment", ""))[:1000],
            "suggestion": str(data.get("suggestion", ""))[:1000],
        }
        with LOCK:
            with FEEDBACK.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        self._json({"ok": True})
        return


HTML = """<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>raw corpus レビュー</title>
<style>
  :root { --bg:#f7f6f2; --card:#fff; --ink:#25231f; --muted:#777167; --line:#ded8cc; --accent:#2f6b52; --weak:#e3efe8; }
  @media (prefers-color-scheme: dark) { :root { --bg:#1d1c1a; --card:#262522; --ink:#eeeae0; --muted:#a8a196; --line:#3d3a34; --accent:#8fc9ab; --weak:#2b3a32; } }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--ink); font-family:system-ui,-apple-system,"Segoe UI",sans-serif; line-height:1.7; }
  header { padding:.9rem 1.5rem; border-bottom:1px solid var(--line); display:flex; justify-content:space-between; gap:1rem; }
  .shell { display:grid; grid-template-columns:220px 1fr; gap:1rem; padding:1rem 1.5rem 2rem; }
  @media (max-width:800px) { .shell { grid-template-columns:1fr; } }
  #files { display:flex; flex-direction:column; gap:.35rem; position:sticky; top:1rem; align-self:start; }
  @media (max-width:800px) { #files { position:static; } }
  .file { text-align:left; border:1px solid var(--line); background:var(--card); color:var(--ink); border-radius:8px; padding:.4rem .55rem; cursor:pointer; font-size:.8rem; }
  .file.on { border-color:var(--accent); background:var(--weak); }
  .cols { display:grid; grid-template-columns:1fr 1fr; gap:1rem; }
  @media (max-width:900px) { .cols { grid-template-columns:1fr; } }
  .col { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:.8rem; max-height:60vh; overflow:auto; }
  .col h2 { margin:0 0 .5rem; font-size:.85rem; color:var(--muted); }
  .line { display:flex; gap:.4rem; align-items:flex-start; padding:.08rem 0; }
  .ln { color:var(--muted); font-size:.72rem; min-width:2.2rem; text-align:right; padding-top:.2rem; }
  .txt { flex:1; white-space:pre-wrap; word-break:break-word; font-size:.9rem; }
  .report { border:1px solid var(--line); background:transparent; color:var(--muted); border-radius:6px; font-size:.7rem; padding:.1rem .35rem; cursor:pointer; visibility:hidden; }
  .line:hover .report { visibility:visible; }
  #form { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:.8rem; margin-top:1rem; }
  #form[hidden] { display:none; }
  label { display:block; color:var(--muted); font-size:.8rem; margin:.4rem 0 .15rem; }
  select, input, textarea { width:100%; padding:.45rem .55rem; border:1px solid var(--line); border-radius:8px; background:var(--bg); color:var(--ink); font:inherit; }
  textarea { min-height:60px; resize:vertical; }
  button.primary { border:0; border-radius:8px; padding:.5rem .9rem; background:var(--accent); color:#fff; cursor:pointer; margin-top:.6rem; }
  #feedback { margin-top:1rem; font-size:.85rem; }
  #feedback .row { border-top:1px solid var(--line); padding:.35rem 0; }
  .muted { color:var(--muted); font-size:.8rem; }
</style>
</head>
<body>
<header><strong>raw corpus レビュー</strong><span class="muted">行をクリックして報告</span></header>
<div class="shell">
  <aside id="files"></aside>
  <div>
    <div class="cols">
      <section class="col"><h2>raw</h2><div id="raw"></div></section>
      <section class="col"><h2>applied</h2><div id="applied"></div></section>
    </div>
    <section id="form" hidden>
      <div class="muted" id="target"></div>
      <label for="category">種類</label>
      <select id="category">
        <option>誤字</option><option>表記</option><option>表現</option>
        <option>意味が変わった</option><option>不要</option><option>その他</option>
      </select>
      <label for="comment">コメント</label>
      <textarea id="comment" placeholder="どこが、なぜ気になるか"></textarea>
      <label for="suggestion">直す案（任意）</label>
      <input id="suggestion">
      <button class="primary" id="send">報告する</button>
      <p id="status" class="muted"></p>
    </section>
    <div id="feedback"></div>
  </div>
</div>
<script>
const $ = (id) => document.getElementById(id);
let current = null;
let target = null;
let files = [];

async function loadFiles() {
  const res = await fetch("api/files");
  const data = await res.json();
  files = data.items || [];
  $("files").textContent = "";
  for (const item of files) {
    const b = document.createElement("button");
    b.className = "file" + (current && current.id === item.id ? " on" : "");
    b.textContent = item.id + "  (" + item.chars + "字)";
    b.title = item.genre + " / " + item.style;
    b.addEventListener("click", () => { current = item; loadText(item.id); loadFiles(); });
    $("files").appendChild(b);
  }
}

function renderLines(container, lines, side) {
  container.textContent = "";
  lines.forEach((text, i) => {
    const row = document.createElement("div");
    row.className = "line";
    const ln = document.createElement("span");
    ln.className = "ln";
    ln.textContent = String(i + 1);
    const txt = document.createElement("span");
    txt.className = "txt";
    txt.textContent = text;
    const btn = document.createElement("button");
    btn.className = "report";
    btn.textContent = "報告";
    btn.addEventListener("click", () => openForm(side, i + 1, text));
    row.append(ln, txt, btn);
    container.appendChild(row);
  });
}

async function loadText(id) {
  const res = await fetch("api/text?id=" + encodeURIComponent(id));
  if (!res.ok) return;
  const data = await res.json();
  renderLines($("raw"), data.raw || [], "raw");
  renderLines($("applied"), data.applied || [], "applied");
  $("form").hidden = true;
  loadFeedback(id);
}

function openForm(side, line, excerpt) {
  target = { side, line, excerpt };
  $("target").textContent = side + " の " + line + " 行目: " + excerpt.slice(0, 60);
  $("form").hidden = false;
  $("comment").value = "";
  $("suggestion").value = "";
  $("status").textContent = "";
}

async function send() {
  if (!current || !target) return;
  const res = await fetch("api/feedback", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      id: current.id,
      side: target.side,
      line: target.line,
      excerpt: target.excerpt,
      category: $("category").value,
      comment: $("comment").value,
      suggestion: $("suggestion").value,
    }),
  });
  if (!res.ok) { $("status").textContent = "送れませんでした。"; return; }
  $("status").textContent = "報告しました。";
  loadFeedback(current.id);
}

async function loadFeedback(id) {
  const res = await fetch("api/feedback?id=" + encodeURIComponent(id));
  const data = await res.json();
  $("feedback").textContent = "";
  for (const row of (data.items || []).slice().reverse()) {
    const div = document.createElement("div");
    div.className = "row";
    div.textContent = "[" + row.category + "] " + row.side + " " + row.line + "行: " + row.comment +
      (row.suggestion ? " / 案: " + row.suggestion : "");
    $("feedback").appendChild(div);
  }
}

$("send").addEventListener("click", send);
loadFiles();
</script>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://127.0.0.1:{args.port}/"
    print(f"raw corpus レビュー: {url}")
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
