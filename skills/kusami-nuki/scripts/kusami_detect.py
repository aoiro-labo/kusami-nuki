#!/usr/bin/env python3
"""kusami-nuki 検出スクリプト。

テキストファイル（1段落1行、空行は空の行）を読み、キモさの指標を機械的に数える。
数えられるものはここで数え、閾値を超えた項目を候補として出す。
意味の判定はしない。候補の採否は SKILL.md の手順と文体プロファイルで決める。

使い方: kusami_detect.py <file> [--json]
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


def narrative_quote_count(para: str) -> int:
    return sum(
        1
        for m in re.finditer(r"(?:「[^」]{1,40}」|｢[^｣]{1,40}｣)", para)
        if not is_dialogue_quote(para, m)
    )


def _utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def split_sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[。！？])", text) if len(s.strip()) >= 2]


def core(s: str) -> str:
    return s.rstrip("」』）)")


def is_ta_ending(s: str) -> bool:
    return core(s).endswith(("た。", "だった。"))


def list_item_ending(body: str) -> str:
    s = body.strip().rstrip("。！？!?").strip()
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    if re.search(r"(です|ます|でした|ました|ください|ましょう)$", s):
        return "敬体・依頼"
    if s.endswith("こと"):
        return "こと止め"
    if re.search(r"(する|しない|できる|なる|ある|いる|だ|である|たい|ない|れる|せる|[うくぐすつぬぶむる])$", s):
        return "述語止め"
    return "体言止め"


def analyze(text: str) -> dict:
    lines = text.split("\n")
    paras = [l.strip() for l in lines if l.strip()]
    blanks = sum(1 for l in lines if not l.strip())
    joined = "".join(paras)
    n_chars = len(joined)
    sents = split_sentences(joined)
    n_sents = max(len(sents), 1)

    # 文末（率と密度は全文、連続は地の文の段落単位で数える。
    # 全文を連結すると会話や場面転換をまたいで数えてしまうため）
    ta_flags = [is_ta_ending(s) for s in sents]
    ta_count = sum(ta_flags)
    # 連続の単位は「場面ブロック」：地の文の段落の連なり。
    # 会話段落と場面転換の行でブロックを区切る。原文は1段落1文が多く、
    # 段落単位では連続が見えず、全文連結では場面をまたいでしまうため。
    max_run = 0
    runs3 = 0
    run = 0
    for para in paras:
        if para.startswith("「") or re.fullmatch(r"[◇＊*…・\s]+", para):
            run = 0
            continue
        for s in split_sentences(para):
            if is_ta_ending(s):
                run += 1
                if run == 3:
                    runs3 += 1
                max_run = max(max_run, run)
            else:
                run = 0
    # 文末2文字の多様性
    tails = {core(s)[-3:] for s in sents if len(core(s)) >= 3}

    # 近接反復：8グラムが300字以内に再出現
    grams: dict[str, list[int]] = {}
    for i in range(len(joined) - 7):
        g = joined[i : i + 8]
        if any(c in g for c in "、。・「」『』（）"):
            continue
        grams.setdefault(g, []).append(i)
    near_repeats = 0
    seen_pairs = set()
    repeat_phrases: dict[str, int] = {}
    for g, positions in grams.items():
        for a, b in zip(positions, positions[1:]):
            if b - a > 300:
                continue
            # 同じ反復を8グラムの窓ずれで二重に数えないよう、左右へ最大一致まで伸ばす
            left = 0
            while a - left - 1 >= 0 and b - left - 1 >= 0 and joined[a - left - 1] == joined[b - left - 1]:
                left += 1
            right = 8
            while a + right < len(joined) and b + right < len(joined) and joined[a + right] == joined[b + right]:
                right += 1
            key = (a - left, b - left, left + right)
            if key in seen_pairs:
                continue
            seen_pairs.add(key)
            near_repeats += 1
            phrase = joined[a - left:a - left + left + right][:40]
            repeat_phrases[phrase] = repeat_phrases.get(phrase, 0) + 1

    # 三連候補：読点2つ以上で要素が並ぶ文
    triple_candidates = sum(
        1 for s in sents if s.count("、") >= 2 and len(s) <= 60
    )

    # 決め台詞・格言候補：短い断定の単独段落
    aphorism = sum(
        1
        for p in paras
        if len(p) <= 25 and core(p).endswith(("だ。", "である。", "ある。")) and "「" not in p
    )

    # 接続詞で始まる段落
    conj_start = sum(
        1
        for p in paras
        if re.match(r"^(しかし|だが|そして|すると|だから|でも)[、。]", p)
    )

    # 文の長さの均質化（変動係数 CV：小さいほど文の長さがそろっている）
    import statistics

    sent_lens = [len(x) for x in sents]
    cv = (
        statistics.pstdev(sent_lens) / statistics.mean(sent_lens)
        if len(sent_lens) > 2 and statistics.mean(sent_lens) > 0
        else 0.0
    )
    para_lens = [len(p) for p in paras]
    para_cv = (
        statistics.pstdev(para_lens) / statistics.mean(para_lens)
        if len(para_lens) > 3 and statistics.mean(para_lens) > 0
        else 0.0
    )
    sent_mean = statistics.mean(sent_lens) if sent_lens else 0.0
    sent_sd = statistics.pstdev(sent_lens) if len(sent_lens) > 1 else 0.0
    burstiness = (sent_sd - sent_mean) / (sent_sd + sent_mean) if sent_mean > 0 else 0.0
    para_sent_counts = [len(split_sentences(p)) for p in paras]
    para_sent_cv = (
        statistics.pstdev(para_sent_counts) / statistics.mean(para_sent_counts)
        if len(para_sent_counts) > 3 and statistics.mean(para_sent_counts) > 0
        else 0.0
    )
    plain_text = re.sub(r"「[^」]*」", "", joined)
    contrast_ratio = 100 * len(re.findall(r"ではなく", plain_text)) / max(n_sents, 1)
    connectives = re.findall(
        r"しかし|だが|そして|すると|だから|でも|また|一方|つまり|例えば|なお|ただし|"
        r"あるいは|ただ|しかも|それで|そこで|ところが|ゆえに|したがって",
        joined,
    )
    comma_interval = n_chars / joined.count("、") if joined.count("、") else 0
    conj_paras = sum(
        1
        for para in paras
        if re.match(r"^(しかし|だが|そして|すると|だから|でも|また|一方|つまり|例えば|なお)[、。]", para)
    )

    _num_items = [ln.strip() for ln in text.split("\n") if re.match(r"^\d+[.．、] ", ln)]
    head_long_items = 0
    for it in _num_items:
        body = re.sub(r"^\d+[.．、] ", "", it)
        first = re.split(r"。(?![^「（]*[」）])", body)[0]
        if len(body) >= 80 and len(first) <= 20:
            head_long_items += 1

    _items = [ln.strip() for ln in text.split("\n") if re.match(r"^\s*[-・*] ", ln)]
    list_style_mix = 0
    _block: list[str] = []
    _in_code = False
    for ln in lines + [""]:
        stripped = ln.strip()
        if stripped.startswith("```"):
            _in_code = not _in_code
            stripped = ""
        m = None if _in_code else re.match(r"^(?:[-*]|\d+[.．])\s+(.*)$", stripped)
        if m:
            _block.append(m.group(1))
        elif stripped or ln == "":
            _items2 = [x for x in _block if not re.match(r"^[^：:]{1,24}[：:]", x)]
            if len(_items2) >= 3 and len({list_item_ending(x) for x in _items2}) >= 3:
                list_style_mix += 1
            _block = []
    longest_item = max((len(x) for x in _items), default=0)
    two_sent_items = sum(1 for x in _items if x.count("。") >= 2)
    prose_lines = 0
    in_code = False
    for ln in lines:
        stripped = ln.strip()
        if stripped.startswith("```"):
            in_code = not in_code
            continue
        if in_code or not stripped:
            continue
        if stripped.startswith(("#", "|", ">")):
            continue
        prose_lines += 1
    list_ratio = len(_items) / max(prose_lines, 1)
    bold_spans = len(re.findall(r"\*\*[^*]+\*\*", joined))
    katakana_runs = len(re.findall(r"[ァ-ヴー]{4,}", joined))
    one_sent_paras = sum(1 for p in paras if len(split_sentences(p)) <= 1)
    repeat_runs = 0
    for para in paras:
        end_groups = []
        for sentence in split_sentences(para):
            stripped = sentence.strip().rstrip("。！？!? 　")
            group = ""
            for name in ("でしょう", "だろう", "でした", "ました", "ですね", "ます", "です", "である", "だ"):
                if stripped.endswith(name):
                    group = name
                    break
            end_groups.append(group)
        run = 1
        for prev, cur in zip(end_groups, end_groups[1:]):
            if cur and cur == prev:
                run += 1
                if run == 3:
                    repeat_runs += 1
            else:
                run = 1

    # 短い文（30字以下）が3つ以上続き、文末が全部ます形だと単調さが立つ
    masu_short_runs = 0
    _run = 0
    for x in sents:
        if re.search(r"(ます|ました|です|でした|ています|でしょう)。$", x.strip()) and len(x) <= 30:
            _run += 1
        else:
            if _run >= 3:
                masu_short_runs += 1
            _run = 0
    if _run >= 3:
        masu_short_runs += 1

    metrics = {
        "段落数": len(paras),
        "文数": n_sents,
        "一文段落の比率%": round(100 * one_sent_paras / max(len(paras), 1), 1),
        "文長CV": round(cv, 2),
        "文長バースト性": round(burstiness, 2),
        "段落長CV": round(para_cv, 2),
        "段落文数CV": round(para_sent_cv, 2),
        "否定対比率%": round(contrast_ratio, 1),
        "接続詞の種類数": len(set(connectives)),
        "接続詞の合計": len(connectives),
        "読点間隔": round(comma_interval, 1),
        "段落冒頭の接続詞率": round(conj_paras / max(len(paras), 1), 2),
        "空行率%": round(100 * blanks / max(len(lines), 1), 1),
        "平均段落長": round(sum(len(p) for p in paras) / max(len(paras), 1), 1),
        "平均文長": round(n_chars / n_sents, 1),
        "読点/100字": round(100 * joined.count("、") / max(n_chars, 1), 2),
        "た終わり率%": round(100 * ta_count / n_sents, 1),
        "た終わり密度/1000字": round(1000 * ta_count / max(n_chars, 1), 1),
        "た最大連続": max_run,
        "た3連続以上の箇所": runs3,
        "文末の種類数": len(tails),
        "節参照記号": len(re.findall(r"§\d", joined, re.M)),
        "コピュラ回避": len(re.findall(r"として位置づけられ|役割を果たし", joined, re.M)),
        "結論回避の定型": len(re.findall(r"ケースバイケース|一概には言えない|場合によ(る|ります)", joined, re.M)),
        "煽りラベル": len(re.findall(r"【(有益|保存版|必見|衝撃|朗報|速報|完全版|決定版|永久保存版)】", text, re.M)),
        "記号箇条書き": len(re.findall(r"^◆", text, re.M)),
        "AI語彙の比喩名詞": len(re.findall(r"正本|台帳|棚卸し|仕掛かり|手触り|肌感|粒度|温度感|空気感", joined, re.M)),
        "自問の反復": len(re.findall(r"(でしょうか|んでしょうか)[。？]|かって？", joined, re.M)),
        "論点の切り分け宣言": len(re.findall(r"(問題にしているのは|問題なのは|今回の話は)[^。]{0,40}ではありません", joined, re.M)),
        "説明調の文末/1000字": round(1000 * len(re.findall(r"(んです|わけです|わけなんです|ということです)。", joined)) / max(n_chars, 1), 2),
        "対比の決めゼリフ": len(re.findall(r"同じ[^。]{0,25}(?:。|、)[^。]{0,10}違うのは[^。\n]{1,20}だけ", joined, re.M)),
        "半角引用符": len(re.findall(r"(?<![\[\|])\"[^\"\n]*[ぁ-んァ-ヶ一-龠][^\"\n]*\"(?![\]\|])", joined, re.M)),
        "煽りの問い": len(re.findall(r"(?:は|が)何を[^。\n]{0,10}のか。|一体何[^。\n]{0,10}なのか|なぜ今[^。\n]{0,15}なのか|とは一体[^。\n]{0,15}なのか", joined, re.M)),
        "誘導の矢印": len(re.findall(r"^\s*↓|↓\s*$", text, re.M)),
        "誤認と真犯人の物語": len(re.findall(r"犯人は|真犯人|と思い込んでいた|調べたら[^。\n]{0,12}違った|こっそり(?:働|動|増)", joined, re.M)),
        "句読点の重複": len(re.findall(r"、、|。。", joined)),
        "他言語の混入": len(re.findall(r"[가-힣纯热构试听谱违这们个为时现实现发过还进远运边达选适遗邮邻释针钉铁铃铅银铜铝铭镇锁锣锤锦键锯锻镀镁镰镶门问闯闲间闷闸闹闻闰阀阁阅阐阔阕阖阜队阳阴阵阶阻]", joined, re.M)),
        "選択肢提示の締め": len(re.findall(r"(どれ|どちら|どっち)から?(やる|します|進めます|始めます)?[？?]|どうしますか[？?]", joined, re.M)),
        "自己評価の冒頭": len(re.findall(r"^(良い指摘|その通り|おっしゃる通り|ご指摘の通り|完全に甘かった)", joined, re.M)),
        "矢印/1000字": round(1000 * joined.count("→") / max(n_chars, 1), 2),
        "前置フィラーと定型の結び": len(re.findall(r"いかがでした(でしょうか)?[？?。]?$|(参考になれ|お役に立て)ば幸いです|に(他|ほか)なりません|過言ではありません|見落とされがち|ぜひ試してみてください", joined, re.M)),
        "チャット応答の名残": len(re.findall(r"^ご質問ありがとうございます|^(必要なら|ご希望があれば)、?(次に|続けて)|^おっしゃる通りです", joined, re.M)),
        "判断主体のない言い回し": len(re.findall(r"(という|との)見立て(です|だ)。$|(問題|課題|危険|罠)が潜|今や[^。]*欠かせない存在|多岐に(わた|渡)|が求められて(いる|おり)", joined, re.M)),
        "仮置きの残り": len(re.findall(r"〇〇|XXX|\[ここに|【要確認】", joined, re.M)),
        "もちろん": joined.count("もちろん"),
        "二重否定": len(re.findall(r"わけでは(ない|ありません)|わけでもない|なくはない|ということではない", joined)),
        "未来予告": len(re.findall(r"まだ知らな|知る由もな|ことになるとは", joined)),
        "近接反復候補": near_repeats,
        "近接反復/1000字": round(1000 * near_repeats / max(n_chars, 1), 1),
        "反復フレーズ上位": sorted(repeat_phrases, key=lambda g: -repeat_phrases[g])[:5],
        "三連候補": triple_candidates,
        "格言・決め台詞候補": aphorism,
        "接続詞で始まる段落": conj_start,
        "句点の後の括弧": len(re.findall(r"。（", joined)),
        "地の文の鉤括弧/1000字": round(1000 * sum(narrative_quote_count(para) for para in paras) / max(n_chars, 1), 1),
        "三点リーダー/1000字": round(1000 * joined.count("…") / max(n_chars, 1), 1),
        "括弧補足/1000字": round(1000 * len(re.findall(r"（[^（）]{1,40}）", joined)) / max(n_chars, 1), 1),
        "隣接文長差": round(statistics.mean([abs(a - b) for a, b in zip(sent_lens, sent_lens[1:])]) if len(sent_lens) > 1 else 0, 1),
        "定型表現/1000字": round(1000 * len(re.findall(r"思わず|息を呑|目を見開|背筋|静寂|のだった|というものだ|他ならない|紛れもなく|言葉を失|かけがえのない|忘れられない|のである|かのように|迷路のように", joined)) / max(n_chars, 1), 1),
        "定番の小道具": len(re.findall(r"忘れ物|落とし物|遺失物|懐中時計|時計|手紙|写真|トランク|駅|喫茶店", joined)),
        "1文あたり読点": round(joined.count("、") / max(n_sents, 1), 2),
        "事務文書系の語彙/1000字": round(1000 * len(re.findall(r"記録|調査レポート|調査|レポート|議事録|企画書|報告書|徹底解説|確認|検証|照合|精査|突き合わせ", joined)) / max(n_chars, 1), 1),
        "断片の着地": len([x for x in sents if re.search(r"(向け|調べ|下|どうぞ)。$", x.strip())]),
        "丁寧語の文の割合%": round(100 * len([x for x in sents if re.search(r"(です|ます|でした|ました)[。！？]?$", x.strip())]) / max(n_sents, 1), 1),
        "参照ラベル": len(re.findall(r"添付[0-9０-９]|図[0-9０-９]|表[0-9０-９]|[①-⑳]", joined)),
        "ました最大連続": max((len(list(g)) for k, g in __import__("itertools").groupby([bool(re.search(r"(ました|でした)。$", x.strip())) for x in sents]) if k), default=0),
        "ます形短文3連続": masu_short_runs,
        "否定形/1000字": round(1000 * len(re.findall(r"ない|ません|ではない|ずに", text)) / max(n_chars, 1), 1),
        "主語の明示/1000字": round(1000 * len(re.findall(r"彼は|彼女は|彼らは|それらは", joined)) / max(n_chars, 1), 1),
        "ではなく回数": len(re.findall(r"ではなく", plain_text)),
        "同一文末の最大連続": max((len(list(g)) for k, g in __import__("itertools").groupby([re.search(r"(ます|です|ました|でした|た|だ|である)。$", x.strip()).group(1) if re.search(r"(ます|です|ました|でした|た|だ|である)。$", x.strip()) else "" for x in sents]) if k), default=0),
        "箇条書きの最長項目": longest_item,
        "箇条書きの2文以上の項目": two_sent_items,
        "見出し化した冒頭の長い項目": head_long_items,
        "読み仮名風の括弧": len(re.findall(r"（[ぁ-んー]{1,12}）", joined)),
        "補足の括弧": len([x for x in re.findall(r"（[^（）]{1,30}）", joined) if not re.fullmatch(r"[ぁ-んー]{1,12}", x)]),
        "ていく/てゆく": f"{len(re.findall(r'ていく', joined))}/{len(re.findall(r'てゆく', joined))}",
        "感嘆符": joined.count("！") + joined.count("!"),
        "絵文字": sum(1 for ch in joined if ord(ch) >= 0x1F000 or ch in "🚨🔥✨"),
        "誇張語彙": len(re.findall(r"革命|最強|チート|次元が違う|ヤバ|実質|民主化|取り残さ|ガチで|マジで", joined)),
        "比喩動詞": len(re.findall(r"静かに壊れ|地味に効|じわじわ効|(?:対策|設定|手順|方法|工夫|これ|それ)が[^。]{0,8}効(?:く|いて|いた)|時間を溶か|時間が溶け|(?:仕様|前提|関係|信頼|秩序|空気|議論|計画|方針|文化|組織|プロセス|データ|コード|システム)が[^。]{0,12}(?:壊れ|崩れ|効く|倒れ)|(?:安全|共通|どちらか)側に倒", joined)),
        "直訳調": len(re.findall(r"することが可能|することができる|という状態にある|という形で|を行うことが|を実施することが", joined)),
        "太字ラベル": len(re.findall(r"^\s*(?:[-*]\s*)?\*\*[^*]+\*\*\s*[:：]", joined, re.MULTILINE)),
        "留保・免責": len(re.findall(r"公式[^。]{0,16}では(?:ない|なく)|実際の利用経験|(?:利用)?環境によって[^。]{0,20}(?:異なる|変わる)場合|確定した(?:原因|情報|事実)ではなく|考えられる原因である|(?:証明|保証|検証|一般化できる|置き換える)ものではありません|あくまで(?:参考|一例|個人の感想)", joined)),
        "事実と考察の境界の宣言": len(re.findall(r"ここからは[^。]{0,20}(考察|推察|独自検証)です|(考察|推察)を含みます|あくまで[^。]{0,12}(考察|推察)です", joined)),
        "次回予告と問いかけの締め": len(re.findall(r"次回[^。]{0,8}では|あなたは[^。？?]{0,20}どう(考え|思い)ますか", joined)),
        "構成の予告": len(re.findall(r"後半では|前半では|そして最後に", joined)),
        "段取り宣言": len(re.findall(r"説明はここまで|それでは[^。]{0,10}みましょう|見比べてみましょう|ご覧いただきありがとうございました|(?:聴いて|聞いて|見て)(?:みましょう|ください)", joined)),
        "弁護の着地": len(re.findall(r"と矛盾(しない|しません|はない)|を否定するものではない|に反するものではない", joined)),
        "節末の接続定型": len(re.findall(r"を見るのは|を見る根拠|を見る材料|観点として残|を見るためです", joined)),
        "ハウツーの否定・準備形": len(re.findall(r"はしない|はしません|ておく(?!と)|ておいてください|ておきましょう|ておけば", joined)),
        "箇条書きの文体混在": list_style_mix,
        "否定と肯定の対比": len(re.findall(r"(?:ない|ません|ではない|ではありません)[。！？]\s*(?:むしろ|逆に|本当は|実は|要は|つまり|ただ|ただし)[^。]{1,60}(?:だ|です|である|します|する)[。！？]", joined)),
        "箇条書き比率%": round(100 * list_ratio, 1),
        "太字/1000字": round(1000 * bold_spans / max(n_chars, 1), 1),
        "カタカナ語/1000字": round(1000 * katakana_runs / max(n_chars, 1), 1),
        "スロップ語彙": len(re.findall(r"手触り|肌感|温度感|熱量|解像度|腹落ち|本質的|等身大|営み|土台|羅針盤|起爆剤|触媒|虚飾|境地|美学|深淵|宿命|正本|別物", joined)),
        "文末の同型反復": repeat_runs,
        "行末のコロン": sum(1 for ln in lines if re.search(r"[：:]\s*$", ln)),
        "比喩の見出し": sum(1 for ln in lines if re.match(r"^#{1,6}\s*(?:.{0,10}の(?:正体|壁|入り口|入口|地図|羅針盤|土台|温度|余白|芯|重力|輪郭|静けさ|向こう側|裏側|処方箋|レシピ|設計図)|深淵|羅針盤|処方箋|レシピ|設計図|土台|エンジン|燃料|エッセンス|酵母|触媒)\s*$", ln)),
        "記法(**)": joined.count("**"),
        "記法(行末\\)": sum(1 for l in lines if l.rstrip().endswith("\\")),
    }
    hook_kinds = ("対比の決めゼリフ", "煽りの問い", "誘導の矢印", "半角引用符", "誤認と真犯人の物語", "句読点の重複", "選択肢提示の締め", "自己評価の冒頭")
    metrics["煽りの型の種類数"] = sum(1 for k in hook_kinds if metrics.get(k, 0) >= 1)
    return metrics


# 閾値は、キモさが確認された実例と、通常の小説の実測の比較から置いた目安。
# 率ではなく密度と連続で見る項目が多いのは、短文では率が同じでも密度が上がるため。
THRESHOLDS = {
    "空行率%": (">=45 かつ 平均段落長<25 なら過剰候補", lambda v, r: v >= 45 and r["平均段落長"] < 25),
    "一文段落の比率%": (">=70% かつ平均文長<=25字・空行率>=45% は短文・空行型の候補", lambda v, r: v >= 70 and r["平均文長"] <= 25 and r["空行率%"] >= 45),
    "た終わり密度/1000字": (">=13 で文末の単調さと合わせて確認", lambda v, r: v >= 13),
    "た最大連続": (">=4 は候補（場面・段落単位で数え直す）", lambda v, r: v >= 4),
    "た3連続以上の箇所": (">=3 は候補", lambda v, r: v >= 3),
    "煽りの型の種類数": (">=3 は煽りの型が重なる候補", lambda v, r: v >= 3),
    "節参照記号": (">=1 は節参照記号の候補", lambda v, r: v >= 1),
    "コピュラ回避": (">=2 はコピュラ回避の候補", lambda v, r: v >= 2),
    "結論回避の定型": (">=1 は結論回避の定型の候補", lambda v, r: v >= 1),
    "煽りラベル": (">=1 は煽りラベルの候補", lambda v, r: v >= 1),
    "記号箇条書き": (">=3 は記号箇条書きが重なる候補", lambda v, r: v >= 3),
    "AI語彙の比喩名詞": (">=2 はAI語彙の比喩名詞が重なる候補", lambda v, r: v >= 2),
    "自問の反復": (">=3 は自問の反復の候補", lambda v, r: v >= 3),
    "論点の切り分け宣言": (">=2 は論点の切り分け宣言の候補", lambda v, r: v >= 2),
    "説明調の文末/1000字": (">2.5 は説明調の文末が重なる候補", lambda v, r: v > 2.5),
    "対比の決めゼリフ": (">=1 は対比の決めゼリフの候補", lambda v, r: v >= 1),
    "半角引用符": (">=1 は半角引用符の候補", lambda v, r: v >= 1),
    "煽りの問い": (">=1 は煽りの問いの候補", lambda v, r: v >= 1),
    "誘導の矢印": (">=1 は誘導の矢印の候補", lambda v, r: v >= 1),
    "誤認と真犯人の物語": (">=2 は誤認と真犯人の物語の候補", lambda v, r: v >= 2),
    "句読点の重複": (">=1 は句読点の重複の候補", lambda v, r: v >= 1),
    "他言語の混入": (">=1 は他言語の文字が混ざる候補", lambda v, r: v >= 1),
    "選択肢提示の締め": (">=1 は選択肢提示の締めの候補", lambda v, r: v >= 1),
    "自己評価の冒頭": (">=1 は自己評価の冒頭の候補", lambda v, r: v >= 1),
    "矢印/1000字": (">2 は因果や手順を矢印でつなぐ候補", lambda v, r: v > 2),
    "前置フィラーと定型の結び": (">=2 は前置きと定型の結びが重なる候補", lambda v, r: v >= 2),
    "チャット応答の名残": (">=1 はチャット応答の名残の候補", lambda v, r: v >= 1),
    "判断主体のない言い回し": (">=2 は判断主体のない言い回しが重なる候補", lambda v, r: v >= 2),
    "仮置きの残り": (">=1 は仮置きが残る候補", lambda v, r: v >= 1),
    "もちろん": (">=2 は構成を確認", lambda v, r: v >= 2),
    "二重否定": (">=3 は候補", lambda v, r: v >= 3),
    "未来予告": (">=1 は置き場を確認（話末か、途中か）", lambda v, r: v >= 1),
    "近接反復/1000字": (">=2.5 は候補（フレーズ一覧を目視確認）", lambda v, r: v >= 2.5),
    "格言・決め台詞候補": (">=3 は候補", lambda v, r: v >= 3),
    "文長CV": ("<0.50 は均質化の候補（手書きの文章では0.6前後が観測されている）", lambda v, r: 0 < v < 0.50),
    "文長バースト性": ("<-0.24 は文長のメリハリの乏しさの候補", lambda v, r: r["文数"] >= 8 and r["箇条書き比率%"] < 40 and v < -0.24),
    "段落長CV": ("<0.35 は段落長の均一化の候補", lambda v, r: v < 0.35 and r["段落数"] >= 4),
    "段落文数CV": ("<0.20 は段落の文数がそろいすぎている候補", lambda v, r: v < 0.20 and r["段落数"] >= 4 and r["箇条書き比率%"] < 40),
    "否定対比率%": (">=3.0% かつ2回以上で否定肯定対比の比率の候補", lambda v, r: r["文数"] >= 8 and r["ではなく回数"] >= 2 and v >= 3.0),
    "接続詞の種類数": ("接続詞が4回以上で種類が3以下なら偏りの候補", lambda v, r: r["接続詞の合計"] >= 4 and v <= 3),
    "段落冒頭の接続詞率": (">=0.15 は候補（会話の多い文章では薄まる）", lambda v, r: v >= 0.15),
    "句点の後の括弧": (">=2 は置き場の候補", lambda v, r: v >= 2),
    "地の文の鉤括弧/1000字": (">=1.5 は多用の候補", lambda v, r: v >= 1.5),
    "三点リーダー/1000字": (">=12 は多用の候補", lambda v, r: v >= 12),
    "括弧補足/1000字": (">=1.5 は多用の候補", lambda v, r: v >= 1.5),
    "隣接文長差": ("<10字 はリズムの均一さ候補", lambda v, r: 0 < v < 10),
    "定型表現/1000字": (">=2.0 は既視感の候補", lambda v, r: v >= 2.0),
    "定番の小道具": (">=5 は定番の小道具の組み合わせの候補", lambda v, r: v >= 5),
    "事務文書系の語彙/1000字": (">=2.0 は語彙の寄りの候補", lambda v, r: v >= 2.0),
    "断片の着地": (">=2 は未完の文の候補", lambda v, r: v >= 2),
    "丁寧語の文の割合%": ("5〜45% は文体の混入候補（どちらが base かは文脈で見る）", lambda v, r: 5 <= v <= 45),
    "参照ラベル": (">=1 は参照の漏れ候補（実物があるか確認）", lambda v, r: v >= 1),
    "ました最大連続": (">=3 は文末の単調な連続の候補", lambda v, r: v >= 3),
    "ます形短文3連続": (">=1 は短文区切りでの文末の単調な連続の候補", lambda v, r: v >= 1),
    "否定形/1000字": ("参考値。規則書は性質上高くなる。肯定で言い直せる箇所がないか読む", lambda v, r: False),
    "主語の明示/1000字": (">=8 は主語の明示の候補", lambda v, r: v >= 8),
    "箇条書きの最長項目": (">=120字 は項目の長すぎる候補", lambda v, r: v >= 120),
    "箇条書きの2文以上の項目": (">=2 は項目が文になっている候補", lambda v, r: v >= 2),
    "見出し化した冒頭の長い項目": (">=1 は項目の形と中身のずれの候補", lambda v, r: v >= 1),
    "読み仮名風の括弧": ("補足の括弧と混在していたら、ルビ記法との取り違え候補", lambda v, r: v >= 2 and r.get("補足の括弧", 0) >= 2),
    "誇張語彙": (">=3 は誇張と意義づけの候補", lambda v, r: v >= 3),
    "比喩動詞": (">=2 は非生物主語と比喩動詞の候補", lambda v, r: v >= 2),
    "直訳調": (">=2 は直訳調の候補", lambda v, r: v >= 2),
    "太字ラベル": (">=1 は箇条書きのラベルとコロンの候補", lambda v, r: v >= 1),
    "留保・免責": (">=2 は留保を言い換えて重ねている候補（※やalertへ分けた分は除いて読む）", lambda v, r: v >= 2),
    "事実と考察の境界の宣言": (">=2 は境界の宣言が重なる候補", lambda v, r: v >= 2),
    "次回予告と問いかけの締め": (">=1 は次回予告と問いかけの締めの候補", lambda v, r: v >= 1),
    "構成の予告": (">=2 は冒頭の構成予告が重なる候補", lambda v, r: v >= 2),
    "段取り宣言": (">=2 は進行の宣言が重なる候補", lambda v, r: v >= 2),
    "弁護の着地": (">=2 は結論を直接言わず弁護で締める候補", lambda v, r: v >= 2),
    "節末の接続定型": (">=3 は節ごとに同じ接続と着地を繰り返す候補", lambda v, r: v >= 3),
    "ハウツーの否定・準備形": (">=3 は手順を否定と準備形で重ねている候補", lambda v, r: v >= 3),
    "箇条書きの文体混在": (">=1 は同じリストで文末の形が3種類以上混ざる候補", lambda v, r: v >= 1),
    "否定と肯定の対比": (">=1 は2文対比の候補", lambda v, r: v >= 1),
    "箇条書き比率%": (">=15% は箇条書きへの寄りの候補", lambda v, r: v >= 15),
    "太字/1000字": (">=10 は太字への寄りの候補", lambda v, r: v >= 10),
    "カタカナ語/1000字": (">=20 はカタカナ語への寄りの候補", lambda v, r: v >= 20),
    "スロップ語彙": (">=2 は抽象語・比喩名詞の候補", lambda v, r: v >= 2),
    "文末の同型反復": (">=1 は文末の単調さの候補", lambda v, r: v >= 1),
    "行末のコロン": (">=1 は行末のコロンの候補", lambda v, r: v >= 1),
    "比喩の見出し": (">=1 は見出しの比喩の候補", lambda v, r: v >= 1),
    "感嘆符": (">=5 は温度の候補", lambda v, r: v >= 5),
    "絵文字": (">=1 は絵文字の候補", lambda v, r: v >= 1),
    "記法(**)": ("1以上は除去", lambda v, r: v >= 1),
    "記法(行末\\)": ("1以上は除去", lambda v, r: v >= 1),
}


def main() -> int:
    _utf8_stdio()
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    as_json = "--json" in sys.argv
    if not args:
        print("usage: kusami_detect.py <file> [--json]", file=sys.stderr)
        return 2
    text = Path(args[0]).read_text(encoding="utf-8")
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            text = text[end + 4:]
    result = analyze(text)
    flags = [
        f"{k}: {result[k]}（{desc}）"
        for k, (desc, fn) in THRESHOLDS.items()
        if fn(result[k], result)
    ]
    result["候補カテゴリ数"] = len(flags)
    if as_json:
        print(json.dumps({"metrics": result, "flags": flags}, ensure_ascii=False, indent=2))
    else:
        for k, v in result.items():
            print(f"{k}: {v}")
        print("\n候補:")
        for f in flags:
            print(f"- {f}")
        if not flags:
            print("- なし")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
