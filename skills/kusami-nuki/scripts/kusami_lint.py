#!/usr/bin/env python3
"""kusami_lint.py — 校閲前の候補を、行番号つきで一覧にする。

使い方:
    python3 kusami_lint.py <file> [--json]

検出スクリプト（kusami_detect.py）が本文全体の数値を出すのに対して、
こちらは「どの行の、どこが候補か」を出す。判定はしない。候補を文脈で
読んで直すかどうかを決めるのは、校閲する側の仕事。

本文は「1段落1行、空行は空の行」の形式を前提にする。
"""

import json
import re
import sys
from pathlib import Path


SPEECH_VERBS = (
    r"(?:言った|言っていた|聞いた|答えた|話した|尋ねた|訊いた|叫んだ|呟いた|"
    r"囁いた|怒鳴った|続けた|返した|応じた|呼びかけた|付け加えた|つぶやいた|"
    r"もらした|語った|述べた|書いた|説明した)"
)
SPEECH_AFTER = re.compile(r"^\s*(?:と|って)[^。！？]{0,12}?" + SPEECH_VERBS)
CONCEPT_AFTER = re.compile(
    r"^\s*(?:と|って)\s*(?:いう|いった|いわれる|いわゆる|呼ば|呼ばれ|みな|みなし|考え|捉え)"
)
SPEECH_VERB_BEFORE = re.compile(
    r"(?:言った|言っていた|聞いた|答えた|話した|尋ねた|訊いた|叫んだ|呟いた|"
    r"囁いた|怒鳴った|続けた|返した|応じた|呼びかけた|付け加えた|つぶやいた|"
    r"もらした|語った|述べた|書いた|説明した)[。、]?\s*$"
)


def is_dialogue_quote(text: str, match: re.Match) -> bool:
    """「」が発話かどうかを、行頭と前後の発話動詞から判定する。"""
    if text.lstrip().startswith("「") and text.find("「") == match.start():
        return True
    after = text[match.end():]
    if CONCEPT_AFTER.match(after):
        return False
    if SPEECH_AFTER.match(after):
        return True
    if SPEECH_VERB_BEFORE.search(text[:match.start()]):
        return True
    return False


def mask_quoted(text: str) -> str:
    """鉤括弧・二重鉤括弧・括弧の内側を同じ長さの空白に置き換える。"""
    pairs = {"「": "」", "『": "』", "（": "）", "(": ")"}
    closers = {v: k for k, v in pairs.items()}
    chars = list(text)
    stack: list[tuple[str, int]] = []
    for i, ch in enumerate(text):
        if ch in pairs:
            stack.append((ch, i))
        elif ch in closers and stack and stack[-1][0] == closers[ch]:
            _, start = stack.pop()
            for j in range(start + 1, i):
                chars[j] = "　"
    return "".join(chars)


def _utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


PATTERNS = [
    ("もちろん", re.compile(r"もちろん"), "当たり前を持ち出す構成になっていないか"),
    ("二重否定", re.compile(r"わけでは(ない|ありません)|わけでもない|なくはない|ということではない"), "言い切りの強さが変わらない形に直せるか"),
    ("未来予告", re.compile(r"まだ知らな|知る由もな|ことになるとは"), "置き場（話の途中か、最後か）"),
    ("句点の後の括弧", re.compile(r"。[（(]"), "補足は句点の前、ツッコミは行を分ける"),
    ("地の文の鉤括弧", None, "発話でない「」は概念や隠喩の囲いになっていないか"),  # 特殊処理
    ("三点リーダー", re.compile(r"…{2,}"), "行単位で間が重なっていないか"),
    ("誇張語彙", re.compile(r"革命|最強|チート|次元が違う|ヤバ|実質|民主化|取り残さ|ガチで|マジで"), "誇張と意義づけになっていないか"),
    ("記法(**)", re.compile(r"\*\*"), "平文で反映されない記法は除去"),
    ("記法(行末\\)", None, "行末のバックスラッシュは除去"),  # 特殊処理
    ("接続詞で始まる段落", re.compile(r"^(しかし|だが|そして|すると|だから|でも)[、。]"), "場面を飛ばしていないか"),
    ("反転構文", re.compile(r"出るのは|出てくるのは"), "否定してから限定した肯定で受けていないか"),
    ("姿勢の宣言", re.compile(r"言い訳はしない|結論から言(うと|えば)|正直に言うと"), "内容ではなく書き手の態度を宣言していないか"),
    ("述語のない列挙", re.compile(r"ことと、[^。]*こと。"), "述語のない名詞句の列挙で文を終えていないか"),
    ("未完の文", re.compile(r"(で|が|けど)、$"), "文が途中で切れていないか"),
    ("硬い否定", re.compile(r"問題では(ない|ありません)"), "ふだんの言い方（構わない、よい）にならないか"),
    ("数の宣言", re.compile(r"(ポイント|要点|理由|特徴|魅力)は[0-9０-９一二三四五六七八九]+つ(です|あります)"), "数を宣言する文は中身とまとめるか削れないか"),
    ("比喩動詞", re.compile(r"静かに壊れ|地味に効|じわじわ効|時間を溶か|時間が溶け|(?:仕様|前提|関係|信頼|秩序|空気|議論|計画|方針|文化|組織|プロセス|データ|コード|システム)が[^。]{0,12}(?:壊れ|崩れ|効く|倒れ)|(?:安全|共通|どちらか)側に倒"), "抽象的な主語に身体性の比喩動詞を結びつけていないか"),
    ("直訳調", re.compile(r"することが可能|することができる|という状態にある|という形で|を行うことが|を実施することが"), "直訳調の言い回しを、直接の述語にできないか"),
    ("太字ラベル", re.compile(r"^\s*(?:[-*]\s*)?\*\*[^*]+\*\*\s*[:：]"), "箇条書きの先頭の太字ラベルとコロンを外せないか"),
    ("短い主題の読点", None, "短い主題の後の「は、」は間のためだけの読点になっていないか"),  # 特殊処理
]


def lint_lines(lines):
    findings = []
    for i, line in enumerate(lines, 1):
        text = line.strip()
        if not text:
            continue
        for name, pat, note in PATTERNS:
            if name == "地の文の鉤括弧":
                for m in re.finditer(r"「[^」]{1,40}」", text):
                    if is_dialogue_quote(text, m):
                        continue
                    findings.append({"line": i, "kind": name, "match": m.group(0), "note": note})
            elif name == "短い主題の読点":
                continue
            elif name == "記法(行末\\)":
                if text.endswith("\\"):
                    findings.append({"line": i, "kind": name, "match": "\\", "note": note})
            else:
                for m in pat.finditer(text):
                    findings.append({"line": i, "kind": name, "match": m.group(0), "note": note})
        masked = mask_quoted(text)
        # 引用内は除いて、否定対比を見る
        for m in re.finditer(r"ではなく", masked):
            findings.append({"line": i, "kind": "否定対比", "match": m.group(0), "note": "否定してから肯定する対比が連続していないか"})
        # 否定と肯定を2文に分けた対比（Aではない。むしろBだ。など）
        sents = [s for s in re.split(r"(?<=[。！？])", masked) if s.strip()]
        for first, second in zip(sents, sents[1:]):
            if (
                re.search(r"(ない|ません|ではない|ではありません)[。！？]?$", first)
                and re.search(r"(だ|です|である|します|する)[。！？]?$", second)
                and re.match(r"^\s*(むしろ|逆に|本当は|実は|要は|つまり|ただ|ただし)", second)
            ):
                findings.append(
                    {
                        "line": i,
                        "kind": "否定と肯定の対比",
                        "match": (first + second)[:60],
                        "note": "否定と肯定を2文に分けず、1文にまとめられないか",
                    }
                )
        # 短い主題の「は、」「が、」「も、」は特殊処理（主題の長さを測る）
        body = re.sub(r"^[-*0-9.\s]+", "", masked)
        for m in re.finditer(r"[はがも]、", body):
            if m.start() > 0 and body[m.start() - 1] in "」』）)":
                continue
            start = max(body.rfind("。", 0, m.start()), body.rfind("、", 0, m.start()), body.rfind("「", 0, m.start()), body.rfind("『", 0, m.start()), body.rfind("（", 0, m.start()), body.rfind("：", 0, m.start()))
            topic = body[start + 1:m.start()]
            limit = 10 if m.group(0).startswith("も") else 6
            if 1 <= len(topic) <= limit and "　" not in topic and "（" not in topic and "）" not in topic and not re.search(r"(こそ|しか|さえ|に|へ|と|から|まで|より|て)$", topic):
                findings.append({"line": i, "kind": "短い主題の読点", "match": topic + m.group(0), "note": "短い主題の後の読点は間のためだけの読点になっていないか"})
        # 読み仮名風の括弧と補足の括弧の混在は行単位でも拾う
        readings = re.findall(r"（[ぁ-んー]{1,12}）", text)
        if readings and re.search(r"（[^（）ぁ-んー][^（）]{0,29}）", text):
            findings.append({"line": i, "kind": "括弧の混在", "match": readings[0], "note": "読み仮名・補足・内心を同じ括弧で済ませていないか"})
    return findings


def tail_sentences(lines):
    """見出しの節ごとに、最後の文を返す。末尾文の削除テスト用。"""
    sections = []
    title = "（冒頭）"
    buf = []
    def flush():
        text = "".join(buf).strip()
        sents = [s for s in re.split(r"(?<=[。！？])", text) if s.strip()]
        if sents:
            sections.append((title, sents[-1].strip()))
    for line in lines:
        if line.startswith("#"):
            flush()
            title = line.lstrip("# ").strip()
            buf = []
        elif line.strip() and not line.startswith(("-", "|", "```", ">", "![")):
            buf.append(line.strip())
    flush()
    return sections


def main() -> int:
    _utf8_stdio()
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    as_json = "--json" in sys.argv
    if "--tail" in sys.argv:
        lines = Path(args[0]).read_text(encoding="utf-8").split("\n")
        for title, sent in tail_sentences(lines):
            print(f"[{title}] {sent}")
        return 0
    if not args:
        print("usage: kusami_lint.py <file> [--json]", file=sys.stderr)
        return 2
    raw = Path(args[0]).read_text(encoding="utf-8")
    if raw.startswith("---"):
        end = raw.find("\n---", 3)
        if end != -1:
            raw = raw[end + 4:]
    lines = raw.split("\n")
    findings = lint_lines(lines)
    if as_json:
        print(json.dumps(findings, ensure_ascii=False, indent=2))
    else:
        if not findings:
            print("候補: なし")
        for f in findings:
            print(f'{f["line"]}行目 [{f["kind"]}] {f["match"]} — {f["note"]}')
        print(f"\n候補: {len(findings)}件")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
