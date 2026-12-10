import { diffChars } from "diff";
import { PAIRS, type Pair } from "./pairs.ts";
import { SKILL } from "./skill.ts";

type Env = {
	DB: D1Database;
	AI: Ai;
	TURNSTILE_SITE_KEY?: string;
	TURNSTILE_SECRET?: string;
	SESSION_SECRET?: string;
	ADMIN_TOKEN?: string;
	ALLOWED_ORIGIN?: string;
	GITHUB_TOKEN?: string;
	GITHUB_REPO?: string;
	GITHUB_WORKFLOW?: string;
};

type Choice = "left" | "right" | "tie";

const SID_RE = /^[A-Za-z0-9_-]{8,64}$/;
const MAX_BODY = 8192;
const RATE_LIMIT = 30;

function json(data: unknown, status = 200): Response {
	return new Response(JSON.stringify(data), {
		status,
		headers: {
			"content-type": "application/json; charset=utf-8",
			"cache-control": "no-store",
		},
	});
}

function enc(value: string): Uint8Array {
	return new TextEncoder().encode(value);
}

async function sha256Hex(value: string): Promise<string> {
	const digest = await crypto.subtle.digest("SHA-256", enc(value));
	return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function hashInt(input: string, secret: string): Promise<number> {
	const key = await crypto.subtle.importKey("raw", enc(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
	const sig = new Uint8Array(await crypto.subtle.sign("HMAC", key, enc(input)));
	return ((sig[0] << 24) | (sig[1] << 16) | (sig[2] << 8) | sig[3]) >>> 0;
}

async function ordersFor(
	session: string,
	pairs: Pair[],
	secret: string,
	seed: string,
): Promise<Map<string, { left: "a" | "b"; right: "a" | "b" }>> {
	// seed ごとに並びをシャッフルし、前半を a 左、後半を b 左にする。
	// これで、ページを開くたびに左右が入れ替わり、かつ片側に偏りにくい。
	const ranked = await Promise.all(
		pairs.map(async (pair) => ({
			id: pair.id,
			rank: await hashInt(`${session}:${pair.id}:${seed}`, secret),
		})),
	);
	ranked.sort((a, b) => a.rank - b.rank || a.id.localeCompare(b.id));
	const map = new Map<string, { left: "a" | "b"; right: "a" | "b" }>();
	const half = ranked.length === 1 ? (ranked[0].rank & 1) : Math.floor(ranked.length / 2);
	ranked.forEach((item, index) => {
		const left = index < half ? "a" : "b";
		map.set(item.id, left === "a" ? { left: "a", right: "b" } : { left: "b", right: "a" });
	});
	return map;
}

const ALLOWED_MODELS = new Set([
	"@cf/deepseek-ai/deepseek-v4.1-flash-1017",
	"@cf/qwen/qwen3.8-27b",
	"@cf/meta/llama-3.3-70b-instruct-fp8-fast",
]);

type StoredPair = {
	id: string;
	genre: string;
	a: string;
	b: string;
	a_spans: string;
	b_spans: string;
};

async function loadPairs(env: Env): Promise<Pair[]> {
	try {
		const rows = await env.DB.prepare(
			"SELECT id, genre, a, b, a_spans, b_spans FROM pairs WHERE active = 1 ORDER BY created_at DESC LIMIT 200",
		).all<StoredPair>();
		const generated = (rows.results ?? []).map((row) => ({
			id: row.id,
			genre: row.genre,
			a: row.a,
			b: row.b,
			aSpans: JSON.parse(row.a_spans) as [number, number][],
			bSpans: JSON.parse(row.b_spans) as [number, number][],
		}));
		return [...generated, ...PAIRS];
	} catch {
		return PAIRS;
	}
}

function spansFor(a: string, b: string): [[number, number][], [number, number][]] {
	const left: [number, number][] = [];
	const right: [number, number][] = [];
	let i = 0;
	let j = 0;
	for (const part of diffChars(a, b)) {
		const len = part.value.length;
		if (part.added) {
			right.push([j, j + len]);
			j += len;
		} else if (part.removed) {
			left.push([i, i + len]);
			i += len;
		} else {
			i += len;
			j += len;
		}
	}
	return [left, right];
}

async function runAI(
	env: Env,
	model: string,
	messages: Array<{ role: string; content: string }>,
	maxTokens: number,
): Promise<string> {
	const ai = env.AI as unknown as {
		run: (model: string, input: unknown) => Promise<unknown>;
	};
	const res = (await ai.run(model, {
		messages,
		max_tokens: maxTokens,
		temperature: 0.8,
	})) as {
		response?: string;
		choices?: Array<{ message?: { content?: string }; text?: string }>;
	};
	return String(res.response ?? res.choices?.[0]?.message?.content ?? res.choices?.[0]?.text ?? "").trim();
}

async function generateWithAI(env: Env, body: Record<string, unknown>): Promise<Response> {
	const model = String(body.model ?? "");
	if (!ALLOWED_MODELS.has(model)) return json({ error: "model" }, 400);
	const prompt = String(body.prompt ?? "").slice(0, 4000);
	if (!prompt) return json({ error: "prompt" }, 400);
	const genre = String(body.genre ?? "生成").slice(0, 40);
	const length = String(body.length ?? "").slice(0, 20);
	try {
		const raw = await runAI(
			env,
			model,
			[
				{ role: "system", content: "あなたは日本語の文章作成者です。" },
				{ role: "user", content: length ? `${prompt}\n\n${length}字程度で。` : prompt },
			],
			2048,
		);
		if (!raw) return json({ error: "ai empty" }, 502);
		let applied = await runAI(
			env,
			model,
			[
				{
					role: "system",
					content: SKILL + "\n\n次の文章を校閲し、本文だけを返してください。",
				},
				{ role: "user", content: raw },
			],
			2048,
		);
		if (!applied || applied.trim() === raw.trim()) {
			applied = await runAI(
				env,
				model,
				[
					{
						role: "system",
						content:
							"次の文章を、意味を変えずに、冗長な前置き・繰り返し・不自然な読点・同じ語尾を直してください。変更がない場合は「変更なし」とだけ返してください。本文だけを返してください。",
					},
					{ role: "user", content: raw },
				],
				2048,
			);
		}
		const b = applied.trim() === "変更なし" ? "" : applied;
		if (!b || b.trim() === raw.trim()) {
			return json(
				{
					error: "no change",
					detail: "適用しても本文が変わりませんでした。プロンプトを変えてもう一度試してください。",
				},
				422,
			);
		}
		const [aSpans, bSpans] = spansFor(raw, b);
		const id = "gen-" + Date.now().toString(36) + "-" + crypto.randomUUID().slice(0, 8);
		await env.DB.prepare(
			"INSERT INTO pairs(id, genre, a, b, a_spans, b_spans, active, created_at) VALUES(?, ?, ?, ?, ?, ?, 1, ?)",
		)
			.bind(id, genre, raw, b, JSON.stringify(aSpans), JSON.stringify(bSpans), new Date().toISOString())
			.run();
		return json({ ok: true, id, model });
	} catch (error) {
		return json({ error: "ai", detail: String(error).slice(0, 200) }, 502);
	}
}

async function verifyTurnstile(secret: string, token: string, ip: string): Promise<boolean> {
	if (!token) return false;
	const body = new FormData();
	body.append("secret", secret);
	body.append("response", token);
	if (ip && ip !== "0.0.0.0") body.append("remoteip", ip);
	try {
		const res = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", {
			method: "POST",
			body,
		});
		const data = (await res.json()) as { success?: boolean };
		return data.success === true;
	} catch {
		return false;
	}
}

function clientIp(request: Request): string {
	return request.headers.get("CF-Connecting-IP") ?? "0.0.0.0";
}

function originAllowed(request: Request, env: Env): boolean {
	const origin = request.headers.get("Origin");
	if (!origin) return true;
	const expected = env.ALLOWED_ORIGIN || new URL(request.url).origin;
	return origin === expected;
}

function minuteBucket(offset = 0): string {
	const now = new Date(Date.now() - offset * 60_000);
	return now.toISOString().slice(0, 16);
}

async function rateLimited(env: Env, ipHash: string): Promise<boolean> {
	const bucket = `${minuteBucket()}:${ipHash}`;
	const row = await env.DB.prepare(
		"INSERT INTO rate_limits(bucket, count) VALUES(?, 1) ON CONFLICT(bucket) DO UPDATE SET count = count + 1 RETURNING count",
	)
		.bind(bucket)
		.first<{ count: number }>();
	await env.DB.prepare("DELETE FROM rate_limits WHERE bucket < ?").bind(minuteBucket(10)).run();
	return Number(row?.count ?? 1) > RATE_LIMIT;
}

function summary(
	rows: Array<{
		pair_id: string;
		position: string;
		label: string;
		tags: string;
		reason: string;
		other_reason: string;
	}>,
) {
	const labels: Record<string, number> = {};
	const positions: Record<string, number> = {};
	const byPair: Record<string, Record<string, number>> = {};
	const tags: Record<string, number> = {};
	for (const row of rows) {
		labels[row.label] = (labels[row.label] ?? 0) + 1;
		positions[row.position] = (positions[row.position] ?? 0) + 1;
		byPair[row.pair_id] ??= {};
		byPair[row.pair_id][row.label] = (byPair[row.pair_id][row.label] ?? 0) + 1;
		try {
			const list = JSON.parse(row.tags) as string[];
			for (const tag of list) tags[tag] = (tags[tag] ?? 0) + 1;
		} catch {
			// 壊れたタグは無視する
		}
	}
	const recent = rows.slice(0, 20).map((row) => ({
		pair_id: row.pair_id,
		label: row.label,
		position: row.position,
		reason: row.reason,
		other_reason: row.other_reason,
		tags: row.tags,
	}));
	return { total: rows.length, labels, positions, byPair, tags, recent };
}

function pageCount(pairs: Pair[]): number {
	return pairs.length;
}

const HTML = String.raw`<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>臭み抜き A/B</title>
<style>
  :root {
    --bg: #f7f6f2; --card: #ffffff; --ink: #25231f; --muted: #777167;
    --line: #ded8cc; --accent: #2f6b52; --accent-weak: #e3efe8;
    --diff: #ffe08a; --diff-ink: #4a3b00;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --bg: #1d1c1a; --card: #262522; --ink: #eeeae0; --muted: #a8a196;
      --line: #3d3a34; --accent: #8fc9ab; --accent-weak: #2b3a32;
      --diff: #6b5a1f; --diff-ink: #fff3c4;
    }
  }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--bg); color: var(--ink);
         font-family: system-ui, -apple-system, "Segoe UI", sans-serif; line-height: 1.7; }
  header { display: flex; align-items: center; justify-content: space-between;
           gap: 1rem; padding: .9rem 1.5rem; border-bottom: 1px solid var(--line); }
  .title { display: flex; align-items: baseline; gap: .8rem; flex-wrap: wrap; }
  .title strong { font-size: 1.1rem; letter-spacing: .02em; }
  .sub { color: var(--muted); font-size: .85rem; }
  #progress { color: var(--muted); font-variant-numeric: tabular-nums; white-space: nowrap; }
  .shell { display: grid; grid-template-columns: 190px minmax(0, 1fr);
           gap: 1.2rem; padding: 1rem 1.5rem 2rem; }
  @media (max-width: 820px) { .shell { grid-template-columns: 1fr; } }
  .side { position: sticky; top: 1rem; align-self: start; }
  @media (max-width: 820px) { .side { position: static; } #list { flex-direction: row; flex-wrap: wrap; } }
  #list { display: flex; flex-direction: column; gap: .4rem; }
  .pill { text-align: left; border: 1px solid var(--line); background: var(--card); color: var(--ink);
          border-radius: 8px; padding: .45rem .6rem; cursor: pointer; display: flex;
          justify-content: space-between; gap: .5rem; font-size: .82rem; }
  .pill.answered { background: var(--accent-weak); border-color: var(--accent); }
  .pill.current { outline: 2px solid var(--accent); outline-offset: 1px; }
  .side-note { color: var(--muted); font-size: .78rem; margin: .8rem 0 0; }
  .hint { margin: 0 0 .7rem; color: var(--muted); font-size: .88rem; }
  main { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; align-items: start; }
  @media (max-width: 760px) { main { grid-template-columns: 1fr; } }
  .panel { background: var(--card); border: 2px solid var(--line); border-radius: 10px;
           padding: 1rem 1.2rem; cursor: pointer; min-height: 260px; overflow: auto;
           max-height: 62vh; transition: border-color .12s, background .12s; }
  .panel:hover { border-color: var(--accent); }
  .panel.selected { border-color: var(--accent); background: var(--accent-weak); }
  .panel h2 { margin: 0 0 .6rem; font-size: .82rem; color: var(--muted);
              letter-spacing: .14em; display: flex; justify-content: space-between; }
  .panel h2 .key { font-weight: 400; letter-spacing: 0; }
  .panel pre { margin: 0; white-space: pre-wrap; word-break: break-word;
               font-family: inherit; font-size: .96rem; }
  mark.diff { background: var(--diff); color: var(--diff-ink); border-radius: 2px; padding: 0 1px; }
  body.plain-diff mark.diff { background: transparent; color: inherit; padding: 0; }
  .note { color: var(--muted); font-size: .8rem; margin: .7rem 0 0; }
  .tags { display: flex; flex-wrap: wrap; gap: .4rem; margin: 1rem 0 .7rem; }
  .chip { border: 1px solid var(--line); background: var(--card); color: var(--ink);
          border-radius: 999px; padding: .3rem .7rem; font-size: .85rem; cursor: pointer; }
  .chip.on { border-color: var(--accent); background: var(--accent-weak); }
  textarea { width: 100%; min-height: 70px; resize: vertical; padding: .6rem .7rem;
             border: 1px solid var(--line); border-radius: 8px; background: var(--card);
             color: var(--ink); font: inherit; }
  .field-label { color: var(--muted); font-size: .8rem; margin: .7rem 0 .2rem; }
  .custom-tag { display: flex; gap: .4rem; margin: .3rem 0 .6rem; }
  .custom-tag input { flex: 1; padding: .4rem .6rem; border: 1px solid var(--line);
                      border-radius: 8px; background: var(--card); color: var(--ink); font: inherit; }
  .custom-tag button { padding: .35rem .7rem; }
  .actions { display: flex; gap: .7rem; align-items: center; margin-top: .7rem; flex-wrap: wrap; }
  .check { color: var(--muted); font-size: .85rem; display: flex; align-items: center; gap: .35rem; }
  button { border: 0; border-radius: 8px; padding: .55rem 1rem; font: inherit;
           background: var(--accent); color: #fff; cursor: pointer; }
  button:disabled { opacity: .4; cursor: default; }
  button.ghost { background: transparent; color: var(--muted); border: 1px solid var(--line); }
  footer { min-height: 2.5rem; padding: .6rem 0 0; color: var(--muted); font-size: .9rem; }
  .credit { color: var(--muted); font-size: .75rem; margin: 1rem 0 0; }
  .credit a { color: inherit; }
  .done { padding: 1rem 0; }
  .done h1 { font-size: 1.15rem; }
  .turnstile { margin-top: .7rem; }
</style>
</head>
<body>
<header>
  <div class="title">
    <strong>臭み抜き A/B</strong>
    <span class="sub">2つの文を読み比べ、良いほうと理由を記録します。版名は回答後に開示します。</span>
  </div>
  <div><span id="progress"></span></div>
</header>
<div class="shell">
  <aside class="side">
    <div id="list"></div>
    <p class="side-note">左右の割り当てはこのセッションで固定です。回答は匿名で保存されます。</p>
  </aside>
  <div class="maincol">
    <p class="hint">左右はランダムです。どちらが元の A/B かは、記録するまで表示されません。1 / 2 / 3 キーでも選べます。</p>
    <main id="pairs"></main>
    <p class="note">改行と文字をそのまま表示します。色付きの部分が、2つの文で異なる箇所です。</p>
    <section id="editor" hidden>
      <p class="field-label">選んだ側がよい理由</p>
      <textarea id="reason" placeholder="任意"></textarea>
      <p class="field-label">選ばなかった側がダメな理由</p>
      <textarea id="other-reason" placeholder="任意"></textarea>
      <p class="field-label">タグ（よく使うもの。自由に追加できます）</p>
      <div class="tags" id="tags"></div>
      <div class="custom-tag">
        <input id="custom-tag" placeholder="自分でタグを追加">
        <button id="add-tag" type="button" class="ghost">追加</button>
      </div>
      <div class="turnstile" id="turnstile"></div>
      <div class="actions">
        <label class="check"><input type="checkbox" id="show-diff" checked> 差分を色付け</label>
        <button id="submit" disabled>この回答を記録</button>
        <button id="skip" class="ghost">後で</button>
      </div>
    </section>
    <footer id="status"></footer>
    <p class="credit">UI の着想: <a href="https://github.com/nanaism/yomiyasu">yomiyasu</a> の A/B 比較（MIT）。文言と実装は kusami-nuki 側で独自に作成。</p>
  </div>
</div>
<script>
  window.onTurnstileLoad = function () {
    if (window.kusamiMountTurnstile) window.kusamiMountTurnstile();
  };
</script>
<script src="https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit&amp;onload=onTurnstileLoad" async defer></script>
<script>
const HAS_TURNSTILE = "__HAS_TURNSTILE__" === "1";
const TURNSTILE_SITE_KEY = "__SITE_KEY__";
const TAGS = ["読みやすい", "リズムがよい", "具体性がある", "構成がよい", "語彙が自然", "意味が保たれている", "不快感が少ない", "その他"];
let sid = localStorage.getItem("kusami-ab-sid");
if (!sid) {
  sid = (crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + Math.random().toString(36).slice(2)).replace(/-/g, "");
  localStorage.setItem("kusami-ab-sid", sid);
}
const seed = (crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + Math.random().toString(36).slice(2)).replace(/-/g, "");
const answeredKey = "kusami-ab-answered-" + sid;
let answered = {};
try { answered = JSON.parse(localStorage.getItem(answeredKey) || "{}"); } catch (e) { answered = {}; }
let pairs = [];
let index = 0;
let choice = null;
let started = Date.now();
let turnstileToken = "";
let turnstileWidget = null;
let turnstileTries = 0;
const selectedTags = new Set();

const $ = (id) => document.getElementById(id);
function setStatus(text) { $("status").textContent = text || ""; }

function mountTurnstile() {
  if (!HAS_TURNSTILE || !TURNSTILE_SITE_KEY || turnstileWidget !== null) return;
  if (!window.turnstile || typeof window.turnstile.render !== "function") {
    if (turnstileTries++ < 50) setTimeout(mountTurnstile, 200);
    return;
  }
  try {
    turnstileWidget = window.turnstile.render("#turnstile", {
      sitekey: TURNSTILE_SITE_KEY,
      callback: (token) => { turnstileToken = token; },
      "expired-callback": () => { turnstileToken = ""; },
      "error-callback": () => { turnstileToken = ""; },
    });
  } catch (e) {
    turnstileWidget = null;
  }
}
window.kusamiMountTurnstile = mountTurnstile;

function resetTurnstile() {
  turnstileToken = "";
  if (turnstileWidget !== null && window.turnstile && typeof window.turnstile.reset === "function") {
    window.turnstile.reset(turnstileWidget);
  }
}

function renderTags() {
  $("tags").textContent = "";
  for (const tag of Array.from(new Set([...TAGS, ...selectedTags]))) {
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

function renderText(el, text, spans) {
  let pos = 0;
  for (const span of spans || []) {
    const start = span[0], end = span[1];
    if (start > pos) el.appendChild(document.createTextNode(text.slice(pos, start)));
    const mark = document.createElement("mark");
    mark.className = "diff";
    mark.textContent = text.slice(start, end);
    el.appendChild(mark);
    pos = end;
  }
  if (pos < text.length) el.appendChild(document.createTextNode(text.slice(pos)));
}

function renderList() {
  const list = $("list");
  list.textContent = "";
  pairs.forEach((p, i) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "pill" + (answered[p.id] ? " answered" : "") + (i === index ? " current" : "");
    const name = document.createElement("span");
    name.textContent = "問" + String(i + 1).padStart(2, "0");
    const state = document.createElement("span");
    state.textContent = answered[p.id] ? "済" : "";
    b.append(name, state);
    b.addEventListener("click", () => { index = i; render(); });
    list.appendChild(b);
  });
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
  $("other-reason").value = "";
  $("custom-tag").value = "";
  $("submit").disabled = true;
  choice = null;
  started = Date.now();
  resetTurnstile();
  renderList();

  if (index >= pairs.length) {
    $("editor").hidden = true;
    $("progress").textContent = "";
    const done = document.createElement("div");
    done.className = "done";
    const h = document.createElement("h1");
    h.textContent = "このセッションの比較は終わりです。";
    const p = document.createElement("p");
    p.textContent = "回答は保存されました。";
    done.append(h, p);
    $("pairs").appendChild(done);
    setStatus("");
    return;
  }

  const pair = pairs[index];
  const answeredCount = pairs.filter((p) => answered[p.id]).length;
  $("progress").textContent = (index + 1) + " / " + pairs.length + " ・ " + answeredCount + " 回答";
  setStatus("");

  for (const side of ["left", "right"]) {
    const panel = document.createElement("article");
    panel.className = "panel";
    panel.dataset.side = side;
    panel.tabIndex = 0;
    const h = document.createElement("h2");
    const name = document.createElement("span");
    name.textContent = side === "left" ? "A" : "B";
    const key = document.createElement("span");
    key.className = "key";
    key.textContent = side === "left" ? "1" : "2";
    h.append(name, key);
    const pre = document.createElement("pre");
    renderText(pre, pair[side], pair[side + "_spans"]);
    panel.append(h, pre);
    panel.addEventListener("click", () => select(side));
    panel.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); select(side); }
    });
    $("pairs").appendChild(panel);
  }
}

async function load() {
  const res = await fetch("api/pairs?sid=" + encodeURIComponent(sid) + "&seed=" + encodeURIComponent(seed));
  if (!res.ok) { setStatus("ペアを読めませんでした。"); return; }
  const data = await res.json();
  pairs = data.pairs || [];
  index = 0;
  render();
}

async function submit() {
  if (choice === null) return;
  if (HAS_TURNSTILE && !turnstileToken) {
    setStatus("認証を待っています。少し待ってからもう一度押してください。");
    return;
  }
  const pair = pairs[index];
  const payload = {
    sid,
    seed,
    pair_id: pair.id,
    choice,
    reason: $("reason").value,
    otherReason: $("other-reason").value,
    tags: Array.from(selectedTags),
    turnstileToken,
    elapsed_ms: Date.now() - started,
  };
  const res = await fetch("api/vote", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    if (res.status === 429) setStatus("回数が多すぎます。少し待ってから試してください。");
    else if (res.status === 403) {
      resetTurnstile();
      setStatus("認証を更新しました。もう一度押してください。");
    } else setStatus("記録できませんでした。");
    return;
  }
  const data = await res.json();
  resetTurnstile();
  answered[pair.id] = true;
  localStorage.setItem(answeredKey, JSON.stringify(answered));
  const r = data.revealed;
  const name = (x) => x === "a" ? "元の版 a" : "元の版 b";
  const chosen = choice === "tie" ? "引き分け" : (choice === "left" ? "A" : "B");
  setStatus("記録しました（" + chosen + "）。A は " + name(r.left) + "、B は " + name(r.right) + " でした。");
  $("submit").disabled = true;
  setTimeout(() => { index += 1; render(); }, 2200);
}

$("show-diff").checked = localStorage.getItem("kusami-ab-show-diff") !== "0";
document.body.classList.toggle("plain-diff", !$("show-diff").checked);
$("show-diff").addEventListener("change", () => {
  localStorage.setItem("kusami-ab-show-diff", $("show-diff").checked ? "1" : "0");
  document.body.classList.toggle("plain-diff", !$("show-diff").checked);
});
function addCustomTag() {
  const value = $("custom-tag").value.trim().slice(0, 40);
  if (!value) return;
  selectedTags.add(value);
  $("custom-tag").value = "";
  renderTags();
}
$("add-tag").addEventListener("click", addCustomTag);
$("custom-tag").addEventListener("keydown", (e) => {
  if (e.key === "Enter") { e.preventDefault(); addCustomTag(); }
});
$("submit").addEventListener("click", submit);
$("skip").addEventListener("click", () => { index += 1; render(); });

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
if (window.turnstile && typeof window.turnstile.render === "function") mountTurnstile();
</script>
</body>
</html>`;

const ADMIN_HTML = String.raw`<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>臭み抜き A/B 管理</title>
<style>
  :root { --bg: #f7f6f2; --card: #fff; --ink: #25231f; --muted: #777167; --line: #ded8cc; --accent: #2f6b52; }
  @media (prefers-color-scheme: dark) { :root { --bg: #1d1c1a; --card: #262522; --ink: #eeeae0; --muted: #a8a196; --line: #3d3a34; --accent: #8fc9ab; } }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--bg); color: var(--ink); font-family: system-ui, -apple-system, "Segoe UI", sans-serif; line-height: 1.7; }
  header { padding: 1rem 1.5rem; border-bottom: 1px solid var(--line); }
  main { max-width: 900px; margin: 0 auto; padding: 1.5rem; }
  section { background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 1rem 1.2rem; margin-bottom: 1rem; }
  h2 { font-size: 1.05rem; margin: 1.2rem 0 .4rem; }
  label { display: block; color: var(--muted); font-size: .85rem; margin: .6rem 0 .2rem; }
  input, select, textarea { width: 100%; padding: .5rem .6rem; border: 1px solid var(--line);
                            border-radius: 8px; background: var(--bg); color: var(--ink); font: inherit; }
  textarea { min-height: 80px; resize: vertical; }
  button { border: 0; border-radius: 8px; padding: .5rem 1rem; background: var(--accent); color: #fff; cursor: pointer; margin-top: .8rem; }
  table { width: 100%; border-collapse: collapse; font-size: .9rem; }
  th, td { border-bottom: 1px solid var(--line); padding: .35rem .4rem; text-align: left; }
  .muted { color: var(--muted); font-size: .85rem; }
  .grid { display: grid; grid-template-columns: 1fr 1fr; gap: .8rem; }
  @media (max-width: 700px) { .grid { grid-template-columns: 1fr; } }
</style>
</head>
<body>
<header><strong>臭み抜き A/B 管理</strong></header>
<main>
  <section>
    <label for="token">ADMIN_TOKEN</label>
    <input id="token" type="password" autocomplete="off" placeholder="site/.dev.vars の ADMIN_TOKEN">
    <button id="connect">接続</button>
    <p class="muted">トークンはブラウザに保存しません。再読み込みすると再入力が必要です。</p>
    <p id="status" class="muted"></p>
  </section>
  <section id="panel" hidden>
    <h2>集計</h2>
    <div id="summary"></div>
    <h2>生成（Workers AI）</h2>
    <p class="muted">外部 API キーなしで、Worker から生成して D1 に追加します。追加したペアは公開ページにすぐ出ます。</p>
    <div class="grid">
      <div>
        <label for="ai-model">モデル</label>
        <select id="ai-model">
          <option value="@cf/deepseek-ai/deepseek-v4.1-flash-1017">DeepSeek V4.1 Flash</option>
          <option value="@cf/qwen/qwen3.8-27b">Qwen 3.8 27B</option>
          <option value="@cf/meta/llama-3.3-70b-instruct-fp8-fast">Llama 3.3 70B</option>
        </select>
      </div>
      <div><label for="ai-genre">ジャンル</label><input id="ai-genre" placeholder="例: ブログ"></div>
      <div><label for="ai-length">長さ</label><input id="ai-length" placeholder="例: 600"></div>
    </div>
    <label for="ai-prompt">プロンプト</label>
    <textarea id="ai-prompt" placeholder="例: 小さなメモアプリを1か月使ったブログ記事を書いてください。"></textarea>
    <button id="ai-generate">Workers AI で生成</button>
    <p id="ai-status" class="muted"></p>

    <h2>生成（GitHub Actions）</h2>
    <p class="muted">複数モデルをまとめて回す場合。モデル API のキーはリポジトリの Secrets に置いてください。</p>
    <div class="grid">
      <div><label for="models">モデル（カンマ区切り）</label><input id="models" placeholder="例: gpt-4.1-mini"></div>
      <div><label for="cases">ケース（カンマ区切り）</label><input id="cases" placeholder="例: blog-short,novel-short"></div>
    </div>
    <button id="generate">GitHub Actions で生成</button>
    <p id="gen-status" class="muted"></p>
  </section>
</main>
<script>
const base = location.pathname.replace(/\/admin\/?$/, "/");
let token = "";
const $ = (id) => document.getElementById(id);
function setStatus(id, text) { $(id).textContent = text || ""; }
function esc(s) { return String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }
async function connect() {
  token = $("token").value.trim();
  const res = await fetch(base + "api/summary", { headers: { authorization: "Bearer " + token } });
  if (!res.ok) { setStatus("status", "接続できませんでした。"); return; }
  $("panel").hidden = false;
  setStatus("status", "接続しました。");
  renderSummary(await res.json());
}
function renderSummary(data) {
  const labels = data.labels || {};
  const positions = data.positions || {};
  const byPair = data.byPair || {};
  let rows = "";
  for (const [id, c] of Object.entries(byPair)) {
    rows += "<tr><td>" + esc(id) + "</td><td>" + (c.a || 0) + "</td><td>" + (c.b || 0) + "</td><td>" + (c.tie || 0) + "</td></tr>";
  }
  const tags = Object.entries(data.tags || {}).map(([k, v]) => esc(k) + " (" + v + ")").join("、");
  const recent = (data.recent || []).map((r) =>
    "<tr><td>" + esc(r.pair_id) + "</td><td>" + esc(r.label) + "</td><td>" + esc(r.reason || "") +
    "</td><td>" + esc(r.other_reason || "") + "</td></tr>"
  ).join("");
  $("summary").innerHTML =
    "<p>回答数: " + data.total + " ／ A: " + (labels.a || 0) + " ／ B: " + (labels.b || 0) + " ／ 引き分け: " + (labels.tie || 0) + "</p>" +
    "<p class=\"muted\">左: " + (positions.left || 0) + " ／ 右: " + (positions.right || 0) + " ／ 引き分け: " + (positions.tie || 0) + "</p>" +
    "<table><thead><tr><th>ペア</th><th>A</th><th>B</th><th>引き分け</th></tr></thead><tbody>" + rows + "</tbody></table>" +
    (tags ? "<p class=\"muted\">タグ: " + tags + "</p>" : "") +
    (recent ? "<h3>最近の理由</h3><table><thead><tr><th>ペア</th><th>選択</th><th>よい理由</th><th>ダメな理由</th></tr></thead><tbody>" + recent + "</tbody></table>" : "");
}
async function generate() {
  setStatus("gen-status", "起動しています...");
  const res = await fetch(base + "api/admin/generate", {
    method: "POST",
    headers: { authorization: "Bearer " + token, "content-type": "application/json" },
    body: JSON.stringify({ models: $("models").value, cases: $("cases").value }),
  });
  if (!res.ok) { setStatus("gen-status", "起動できませんでした（" + res.status + "）。Secrets を確認してください。"); return; }
  setStatus("gen-status", "起動しました。GitHub Actions の進行を確認してください。");
}
async function aiGenerate() {
  setStatus("ai-status", "生成しています...（少し時間がかかります）");
  const res = await fetch(base + "api/admin/generate", {
    method: "POST",
    headers: { authorization: "Bearer " + token, "content-type": "application/json" },
    body: JSON.stringify({
      provider: "workers-ai",
      model: $("ai-model").value,
      genre: $("ai-genre").value,
      length: $("ai-length").value,
      prompt: $("ai-prompt").value,
    }),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    setStatus("ai-status", "生成できませんでした（" + res.status + "）。" + (data.detail || ""));
    return;
  }
  const data = await res.json();
  setStatus("ai-status", "生成しました（" + data.id + "）。公開ページに追加されています。");
  connect();
}
$("connect").addEventListener("click", connect);
$("ai-generate").addEventListener("click", aiGenerate);
$("generate").addEventListener("click", generate);
</script>
</body>
</html>`;

const BASE = "/kusami-ab";

export default {
	async fetch(request: Request, env: Env): Promise<Response> {
		const url = new URL(request.url);
		const secret = env.SESSION_SECRET || "kusami-ab-preview-secret";

		if (request.method === "GET" && url.pathname === BASE) {
			return Response.redirect(url.origin + BASE + "/" + url.search, 308);
		}
		let path = url.pathname;
		if (path === BASE + "/") path = "/";
		else if (path.startsWith(BASE + "/")) path = path.slice(BASE.length);

		if (request.method === "GET" && path === "/admin/") {
			return Response.redirect(url.origin + BASE + "/admin", 308);
		}

		if (request.method === "GET" && path === "/admin") {
			return new Response(ADMIN_HTML, {
				headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store" },
			});
		}

		if (request.method === "GET" && path === "/") {
			const siteKey = env.TURNSTILE_SITE_KEY ?? "";
			const html = HTML.replaceAll("__HAS_TURNSTILE__", siteKey ? "1" : "0").replaceAll(
				"__SITE_KEY__",
				siteKey,
			);
			return new Response(html, {
				headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store" },
			});
		}

		if (request.method === "GET" && path === "/health") {
			const all = await loadPairs(env);
			return json({ ok: true, pairs: all.length });
		}

		if (request.method === "GET" && path === "/api/pairs") {
			const sid = url.searchParams.get("sid") ?? "";
			const seed = url.searchParams.get("seed") ?? "";
			if (!SID_RE.test(sid) || (seed && !SID_RE.test(seed))) return json({ error: "sid" }, 400);
			const out = [];
			const allPairs = await loadPairs(env);
			const orders = await ordersFor(sid, allPairs, secret, seed);
			for (const pair of allPairs) {
				const order = orders.get(pair.id) ?? { left: "a", right: "b" };
				const leftText = order.left === "a" ? pair.a : pair.b;
				const rightText = order.right === "a" ? pair.a : pair.b;
				out.push({
					id: pair.id,
					genre: pair.genre,
					left: leftText,
					right: rightText,
					left_spans: order.left === "a" ? pair.aSpans : pair.bSpans,
					right_spans: order.right === "a" ? pair.aSpans : pair.bSpans,
				});
			}
			return json({ pairs: out });
		}

		if (request.method === "POST" && path === "/api/vote") {
			if (!originAllowed(request, env)) return json({ error: "origin" }, 403);
			const length = Number(request.headers.get("content-length") ?? "0");
			if (length > MAX_BODY) return json({ error: "too large" }, 413);
			let body: Record<string, unknown>;
			try {
				body = (await request.json()) as Record<string, unknown>;
			} catch {
				return json({ error: "bad json" }, 400);
			}
			const sid = String(body.sid ?? "");
			const pairId = String(body.pair_id ?? "");
			const choice = String(body.choice ?? "") as Choice;
			if (!SID_RE.test(sid) || !["left", "right", "tie"].includes(choice)) {
				return json({ error: "input" }, 400);
			}
			const allPairs = await loadPairs(env);
			const pair = allPairs.find((p) => p.id === pairId);
			if (!pair) return json({ error: "pair" }, 404);

			const ip = clientIp(request);
			if (env.TURNSTILE_SECRET && env.TURNSTILE_SITE_KEY) {
				const ok = await verifyTurnstile(env.TURNSTILE_SECRET, String(body.turnstileToken ?? ""), ip);
				if (!ok) return json({ error: "turnstile" }, 403);
			}

			const ipHash = await sha256Hex(`${ip}:${secret}`);
			if (await rateLimited(env, ipHash)) return json({ error: "rate" }, 429);

			const seed = String(body.seed ?? "");
			if (seed && !SID_RE.test(seed)) return json({ error: "seed" }, 400);
			const orders = await ordersFor(sid, allPairs, secret, seed);
			const order = orders.get(pair.id) ?? { left: "a", right: "b" };
			const label = choice === "tie" ? "tie" : order[choice];
			const tags = Array.isArray(body.tags)
				? body.tags.filter((t): t is string => typeof t === "string").map((t) => t.slice(0, 40)).slice(0, 8)
				: [];
			const sessionHash = await sha256Hex(`${sid}:${secret}`);
			const created = new Date().toISOString();
			const country = (request as unknown as { cf?: { country?: string } }).cf?.country ?? "";

			const result = await env.DB.prepare(
				`INSERT INTO votes(created_at, session_hash, pair_id, position, label, reason, other_reason, tags, ip_hash, country)
				 VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
				 ON CONFLICT(session_hash, pair_id) DO NOTHING`,
			)
				.bind(
					created,
					sessionHash,
					pair.id,
					choice,
					label,
					String(body.reason ?? "").slice(0, 500),
					String(body.otherReason ?? "").slice(0, 500),
					JSON.stringify(tags),
					ipHash,
					country,
				)
				.run();

			return json({
				ok: true,
				duplicate: (result.meta.changes ?? 0) === 0,
				revealed: { left: order.left, right: order.right, chosen: label },
			});
		}

		if (request.method === "POST" && path === "/api/admin/generate") {
			if (!originAllowed(request, env)) return json({ error: "origin" }, 403);
			const token = env.ADMIN_TOKEN;
			if (!token) return json({ error: "not found" }, 404);
			const auth = request.headers.get("authorization") ?? "";
			if (auth !== `Bearer ${token}`) return json({ error: "forbidden" }, 403);
			let body: Record<string, unknown> = {};
			try {
				body = (await request.json()) as Record<string, unknown>;
			} catch {
				// 入力なしでも既定値で起動する
			}
			if (String(body.provider ?? "github") === "workers-ai") {
				return generateWithAI(env, body);
			}
			if (!env.GITHUB_TOKEN || !env.GITHUB_REPO) {
				return json({ error: "github not configured" }, 503);
			}
			const workflow = env.GITHUB_WORKFLOW || "generate-pairs.yml";
			const res = await fetch(
				`https://api.github.com/repos/${env.GITHUB_REPO}/actions/workflows/${encodeURIComponent(workflow)}/dispatches`,
				{
					method: "POST",
					headers: {
						authorization: `Bearer ${env.GITHUB_TOKEN}`,
						accept: "application/vnd.github+json",
						"x-github-api-version": "2022-11-28",
						"user-agent": "kusami-ab",
						"content-type": "application/json",
					},
					body: JSON.stringify({
						ref: "main",
						inputs: (() => {
							const inputs: Record<string, string> = {};
							if (String(body.models ?? "").trim()) inputs.models = String(body.models).trim();
							if (String(body.cases ?? "").trim()) inputs.cases = String(body.cases).trim();
							return inputs;
						})(),
					}),
				},
			);
			if (!res.ok) {
				return json(
					{ error: "github", status: res.status, detail: (await res.text()).slice(0, 300) },
					502,
				);
			}
			return json({ ok: true, workflow });
		}

		if (request.method === "GET" && path === "/api/summary") {
			const token = env.ADMIN_TOKEN;
			if (!token) return json({ error: "not found" }, 404);
			const auth = request.headers.get("authorization") ?? "";
			const given = auth.startsWith("Bearer ") ? auth.slice(7) : (url.searchParams.get("token") ?? "");
			if (given !== token) return json({ error: "forbidden" }, 403);
			const rows = await env.DB.prepare(
				"SELECT pair_id, position, label, tags, reason, other_reason FROM votes ORDER BY id DESC LIMIT 5000",
			).all<{
				pair_id: string;
				position: string;
				label: string;
				tags: string;
				reason: string;
				other_reason: string;
			}>();
			return json(summary(rows.results ?? []));
		}

		return json({ error: "not found" }, 404);
	},
} satisfies ExportedHandler<Env>;
