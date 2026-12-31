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
from typing import Optional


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
    opener = match.group(0)[0]
    if text.lstrip().startswith(opener) and text.find(opener) == match.start():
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
    pairs = {"「": "」", "『": "』", "（": "）", "(": ")", "｢": "｣"}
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
    ("節参照記号", re.compile(r"§\d"), "節を記号と番号で指していないか"),
    ("コピュラ回避", re.compile(r"として位置づけられ|役割を果たし"), "言い切りを回りくどくしていないか"),
    ("結論回避の定型", re.compile(r"ケースバイケース|一概には言えない|場合によ(る|ります)"), "判断を示さずに締めていないか"),
    ("煽りラベル", re.compile(r"【(有益|保存版|必見|衝撃|朗報|速報|完全版|決定版|永久保存版)】"), "評価ラベルで中身の代わりにしていないか"),
    ("記号箇条書き", re.compile(r"^◆"), "記号で項目を並べる紹介文の形になっていないか"),
    ("AI語彙の比喩名詞", re.compile(r"正本|台帳|棚卸し|仕掛かり|手触り|肌感|粒度|温度感|空気感"), "物の名前を比喩で持ち込んで概念を指していないか"),
    ("自問の反復", re.compile(r"(でしょうか|んでしょうか)[。？]|かって？"), "問いを置いて自分で答える形が続いていないか"),
    ("論点の切り分け宣言", re.compile(r"(問題にしているのは|問題なのは|今回の話は)[^。]{0,40}ではありません"), "扱わない範囲の宣言を繰り返していないか"),
    ("対比の決めゼリフ", re.compile(r"同じ[^、。]{1,15}、同じ[^、。]{1,15}、同じ[^、。]{1,15}|同じ[^。]{0,25}[。、][^。]{0,10}違うのは[^。]{1,20}だけ|^違うのは[^。]{1,20}だけ"), "条件をそろえて差を1つに絞る決めゼリフになっていないか"),
    ("半角引用符", re.compile(r"(?<![\[\|])\"[^\"\n]*[ぁ-んァ-ヶ一-龠][^\"\n]*\"(?![\]\|])"), "地の文の語句を半角引用符で囲んでいないか"),
    ("煽りの問い", re.compile(r"(?:は|が)何を[^。\n]{0,10}のか。|一体何[^。\n]{0,10}なのか|なぜ今[^。\n]{0,15}なのか|とは一体[^。\n]{0,15}なのか"), "答えを出さず次へ引く問いかけになっていないか"),
    ("誘導の矢印", re.compile(r"^\s*↓|↓\s*$"), "行頭や行末の矢印で誘導していないか"),
    ("誤認と真犯人の物語", re.compile(r"犯人は|真犯人|と思い込んでいた|調べたら[^。\n]{0,12}違った|こっそり(?:働|動|増)"), "調査や不具合を探偵物の筋で語っていないか"),
    ("句読点の重複", re.compile(r"、、|。。"), "句読点を重ねて間を作っていないか"),
    ("他言語の混入", re.compile(r"[가-힣纯热构试听谱违这们个为时现实现发过还进远运边达选适遗邮邻释针钉铁铃铅银铜铝铭镇锁锣锤锦键锯锻镀镁镰镶门问闯闲间闷闸闹闻闰阀阁阅阐阔阕阖阜队阳阴阵阶阻]"), "日本語の文に他言語の文字が混ざっていないか"),
    ("選択肢提示の締め", re.compile(r"(どれ|どちら|どっち)から?(やる|します|進めます|始めます)?[？?]|どうしますか[？?]"), "選択肢を並べて相手に選ばせる締めになっていないか"),
    ("自己評価の冒頭", re.compile(r"^(良い指摘|その通り|おっしゃる通り|ご指摘の通り|完全に甘かった)"), "相手への迎合や自己反省を冒頭に置いていないか"),
    ("前置フィラーと定型の結び", re.compile(r"いかがでした(でしょうか)?[？?。]?$|(参考になれ|お役に立て)ば幸いです|に(他|ほか)なりません|過言ではありません|見落とされがち|ぜひ試してみてください"), "中身の前置きや定型の結びになっていないか"),
    ("チャット応答の名残", re.compile(r"^ご質問ありがとうございます|^(必要なら|ご希望があれば)、?(次に|続けて)|^おっしゃる通りです"), "チャット応答の言い回しが本文に残っていないか"),
    ("判断主体のない言い回し", re.compile(r"(という|との)見立て(です|だ)。$|(問題|課題|危険|罠)が潜|今や[^。]*欠かせない存在|多岐に(わた|渡)|が求められて(いる|おり)"), "誰の判断か書かずに言い回しで済ませていないか"),
    ("仮置きの残り", re.compile(r"〇〇|XXX|\[ここに|【要確認】"), "仮置きの表示が残っていないか"),
    ("もちろん", re.compile(r"もちろん"), "当たり前を持ち出す構成になっていないか"),
    ("事実と考察の境界の宣言", re.compile(r"ここからは[^。]{0,20}(考察|推察|独自検証)です|(考察|推察)を含みます|あくまで[^。]{0,12}(考察|推察)です"), "事実と考察の境界を宣言する文が重なっていないか"),
    ("次回予告と問いかけの締め", re.compile(r"次回[^。]{0,8}では|あなたは[^。？?]{0,20}どう(考え|思い)ますか"), "次回予告と視聴者への問いかけで締めていないか"),
    ("構成の予告", re.compile(r"後半では|前半では|そして最後に"), "冒頭で構成を予告する文が重なっていないか"),
    ("段取り宣言", re.compile(r"説明はここまで|それでは[^。]{0,10}みましょう|見比べてみましょう|ご覧いただきありがとうございました|(?:聴いて|聞いて|見て)(?:みましょう|ください)"), "中身ではなく進行を告げる文になっていないか"),
    ("弁護の着地", re.compile(r"と矛盾(しない|しません|はない)|を否定するものではない|に反するものではない"), "結論を直接言わず、間違っていないことだけを言って締めていないか"),
    ("二重否定", re.compile(r"わけでは(ない|ありません)|わけでもない|なくはない|ということではない"), "言い切りの強さが変わらない形に直せるか"),
    ("未来予告", re.compile(r"まだ知らな|知る由もな|ことになるとは"), "置き場（話の途中か、最後か）"),
    ("句点の後の括弧", re.compile(r"。[（(]"), "補足は句点の前、ツッコミは行を分ける"),
    ("地の文の鉤括弧", None, "発話でない「」は概念や隠喩の囲いになっていないか"),  # 特殊処理
    ("三点リーダー（単独）", re.compile(r"(?<!…)…(?!…)"), "Web小説では「……」を最小単位にすることが多い"),
    ("三点リーダー（過剰）", re.compile(r"…{3,}"), "同じ間が続いていないか"),
    ("疑問符・感嘆符の後の空白", re.compile(r"[？！!?](?=[^\s」』）)、。…])"), "疑問符・感嘆符の後に空白を入れる慣習がある"),
    ("誇張語彙", re.compile(r"革命|最強|チート|次元が違う|ヤバ|実質|民主化|取り残さ|ガチで|マジで|劇的|想像以上|圧倒的|爆速|革命的|神(?:機能|ツール|拡張|プロンプト|ワザ|テク|アプリ)"), "誇張と意義づけになっていないか"),
    ("記法(**)", re.compile(r"\*\*"), "平文で反映されない記法は除去"),
    ("記法(行末\\)", None, "行末のバックスラッシュは除去"),  # 特殊処理
    ("接続詞で始まる段落", re.compile(r"^(しかし|だが|そして|すると|だから|でも)[、。]"), "場面を飛ばしていないか"),
    ("反転構文", re.compile(r"出るのは|出てくるのは"), "否定してから限定した肯定で受けていないか"),
    ("姿勢の宣言", re.compile(r"言い訳はしない|結論から言(うと|えば)|正直に言うと"), "内容ではなく書き手の態度を宣言していないか"),
    ("述語のない列挙", re.compile(r"ことと、[^。]*こと。"), "述語のない名詞句の列挙で文を終えていないか"),
    ("未完の文", re.compile(r"(で|が|けど)、$"), "文が途中で切れていないか"),
    ("硬い否定", re.compile(r"問題では(ない|ありません)"), "ふだんの言い方（構わない、よい）にならないか"),
    ("数の宣言", re.compile(r"(ポイント|要点|理由|特徴|魅力)は[0-9０-９一二三四五六七八九]+つ(です|あります)"), "数を宣言する文は中身とまとめるか削れないか"),
    ("比喩動詞", re.compile(r"静かに壊れ|地味に効|じわじわ効|(?:対策|設定|手順|方法|工夫|これ|それ)が[^。]{0,8}効(?:く|いて|いた)|時間を溶か|時間が溶け|(?:仕様|前提|関係|信頼|秩序|空気|議論|計画|方針|文化|組織|プロセス|データ|コード|システム)が[^。]{0,12}(?:壊れ|崩れ|効く|倒れ)|(?:安全|共通|どちらか)側に倒|(?:物語|日常|人生|歴史|記憶|時間|心)を[^。]{0,10}(?:刻み|刻む|紡ぎ|彩り|照らし|包み|動かし)"), "抽象的な主語や目的語に身体性の比喩動詞を結びつけていないか"),
    ("比喩の定型", re.compile(r"迷路のように|かのように|ような気がした|ような感覚を覚えた|のような(?:顔|表情|目|声|態度)"), "比喩や感覚の定型に頼っていないか"),
    ("動作の定型", re.compile(r"ぽつりと言った|ため息をついた|肩を落とした|目を逸らした|視線を逸らした|息を呑んだ|拳を握った|唇を噛んだ|頬を緩めた|頭を下げ|息を吐|目を細め|口元を緩め"), "仕草や表情の定型に頼っていないか"),
    ("文末の説明調", re.compile(r"(?:のである|のだった)[。！？]?$"), "説明調の文末が続いていないか"),
    ("心理の説明", re.compile(r"(?:怒り|悲しみ|喜び|不安|恐怖|戸惑い|驚き|寂しさ|虚無感|焦り|悔しさ)(?:と|や)[^。]{0,20}(?:入り混じ|混ざ|渦巻|込み上げ|押し寄せ|支配)"), "感情を名前で説明せず、仕草や行動で示せないか"),
    ("まとめの定型", re.compile(r"こうして[^。]{0,30}(?:ことになった|道を歩|一歩を踏)|この経験が後に|まだ誰も知らなかった|大きな意味を持つ|(?:新たな|新しい)(?:物語|一歩|章|扉|日常)を[^。]{0,15}(?:刻み|開き|歩み|始め)|そう思えた|そう思った朝|教えてくれたのは"), "場面の終わりに総括を足していないか"),
    ("反転の断定", re.compile(r"(?:追われていた|変わった|救われた|気づいた|動いていた)のは、[^。]{1,20}(?:のほう|私|こちら)だった"), "断定を反転させて印象づけていないか"),
    ("静かな結び", re.compile(r"(?:それでいい|これでいい)[、。]?と思(?:う|った)|ただ、[^。]{1,25}(?:しておこう|ていよう)|誰かが来るかもしれないから[。]?$"), "余韻で締める型に頼っていないか"),
    ("教訓の定型", re.compile(r"だからこそ[^。]{0,50}(?:思った|しよう|伝えて)|とは限らない[。、]?だから|今日のうちに[^。]{0,30}(?:伝え|しよう)|今度は[^。]{0,30}(?:しない|ない)ように"), "場面の終わりに教訓を足していないか"),
    ("帰結の定型", re.compile(r"(?:ことになった|ことになる|運びとなった)[。！？]?$"), "帰結のまとめになっていないか"),
    ("区切り記号", re.compile(r"^\s*[◇◆□■●○＊*※](?:[\s◇◆□■●○＊*※]+)\s*$|^\s*[═━]{3,}\s*$|^\s*━{2,}[^━]{1,40}━{2,}\s*$"), "記号だけの区切り行は、作品の型か入力の残りか"),
    ("見出し内の太字", re.compile(r"^#{1,6}\s*\*\*"), "見出しの中で太字を重ねていないか"),
    ("構成ラベル", re.compile(r"^(?:#{1,6}\s*)?\**\s*(起|承|転|結)\s*\**\s*$"), "構成のラベルを見出しに残していないか"),
    ("本文外の注記", re.compile(r"^(?:（|\()?\s*(?:約[\d,，]+字|以下、?約[\d,，]+文?字|構成の意図|構成[：:]\s*起|段落は起[・、]?承|起は[、，].{0,80}結は)|（本文[\d,，]+字|（[\d,，]+字）"), "作品の外に字数や構成の説明を残していないか"),
    ("直訳調", re.compile(r"することが可能|することができる|という状態にある|という形で|を行うことが|を実施することが"), "直訳調の言い回しを、直接の述語にできないか"),
    ("太字ラベル", re.compile(r"^\s*(?:[-*]\s*|\d+[.．]\s*)?\*\*[^*]+\*\*\s*[:：]"), "箇条書きの先頭の太字ラベルとコロンを外せないか"),
    ("スロップ語彙", re.compile(r"手触り|肌感|温度感|熱量|解像度|腹落ち|本質的|等身大|営み|土台|羅針盤|起爆剤|触媒|虚飾|境地|美学|深淵|宿命|不可欠|核心的|鍵となる|包括的|多角的|総合的|欠かせない|最重要|本源的|別物"), "抽象的な評価語や比喩名詞で、具体物を言い換えていないか"),
    ("読みで意味が変わる語", re.compile(r"正本"), "「しょうほん（判断の基準）」と「せいほん（複製に対する原本）」で読みと意味が分かれる。基準・よりどころ・原本など一通りに取れる言葉に言い換えられないか"),
    ("中身のない動詞", re.compile(r"掘り下げる|深掘りする|言語化する|言及する|触れていく|見ていきます|整理していきます|解説していきます"), "何をするのか言わない動詞で、内容をぼかしていないか"),
    ("抽象名詞の言い回し", re.compile(r"(?:作り|仕組み|状態|形|流れ)(?:そのもの|自体)?(?:には|に|では|は|が|を)?(?:なっていない|になっている|なっており|である|だった|のため|の帰結|で組み立て|の中で配ら)|余地があ|責任がある|判断材料|レベルの話だ|経路は[^。]{0,20}消え|データを抱え|たどり着け"), "抽象名詞に汎用の述語を付けず、主語と動詞を具体的に書けないか"),
    ("留保・免責", re.compile(r"公式[^。]{0,16}では(?:ない|なく)|実際の利用経験|(?:利用)?環境によって[^。]{0,20}(?:異なる|変わる)場合|確定した(?:原因|情報|事実)ではなく|考えられる原因である|(?:証明|保証|検証|一般化できる|置き換える)ものではありません|あくまで(?:参考|一例|個人の感想)"), "留保を本文に重ねず、※やalert記法へ分けて1回にまとめられないか"),
    ("節末の接続定型", re.compile(r"を見るのは|を見る根拠|を見る材料|観点として残|を見るためです"), "節ごとに同じ接続と着地を繰り返していないか"),
    ("ハウツーの否定・準備形", re.compile(r"はしない|はしません|ておく(?!と)|ておいてください|ておきましょう|ておけば"), "手順を否定と準備形で重ねず、やることを肯定形で書けないか"),
    ("ぼかしの接続", re.compile(r"において|の観点から|という側面から|という文脈で|という意味では"), "範囲や立場をぼかす接続で、内容を曖昧にしていないか"),
    ("構成の予告", re.compile(r"(?:この記事では|本記事では|以下では|この章では)[^。]{0,50}(?:まず|最初に|はじめに)|先に結論(?:を)?書きます|結論から書くと|最初に結論|この記事のポイント|この記事で分かること|この記事のまとめ|今回の記事で分かること|この記事を読むと[^。]{0,20}分か"), "本文の中身ではなく、構成の予告を書いていないか"),
    ("読者への問いかけ", re.compile(r"あなたも[^。]{0,40}(?:だろうか|でしょうか)|と思ったことは(?:ありません|ない)か|(?:いませんか|ありませんか)[。？]?$|ご存知でしょうか|ご存じでしょうか|(?:ないですか|じゃないですか|ではないですか)[？?]"), "読者に同意を促す問いかけで、内容を進めていないか"),
    ("宣伝の締め", re.compile(r"登録者[\d,，]+人|[\d,，]+人以上が(?:読ん|登録|参加)|ニュースレター|無料特典|LINEオープンチャット|受け取りはこちら|無料で読めます|登録は無料|フォロー(?:して)?(?:ください|お願い)|リプ欄にまとめ|プロフィール(?:の固定ポスト)?に(?:まとめ|置)|保存しておいてください|ブックマーク|【保存】|保存推奨|ブクマして|コメント欄で教えて|コメントで教えてください|フォローもよろしく|いいね・リポスト|【\d+(?:時間|日)限定】|プロフの固定|先着(?:です|順)"), "記事の締めが宣伝や実績の提示になっていないか"),
    ("不安の訴求", re.compile(r"知らないと損|気づいてない人(?:が)?多い|人の9割が|性能の半分も引き出せ|知らないまま使うと|(?:日給|月給)[\d,，]+万円|月\d+万(?:円)?目指"), "根拠のない欠落や収益で読者を動かしていないか"),
    ("手軽さの誇張", re.compile(r"コピペ\d+秒|たった(?:ひと言|一言|\d+分)|丸投げ(?:で|して)|1ミリも要ら|絵心[^。]{0,8}要ら|秒で(?:作れ|作る|完成|でき)|一瞬で完成"), "手間や条件を落として手軽さだけを売っていないか"),
    ("フィクション事例", re.compile(r"【事例（フィクション）】|事例はフィクション|フィクションであり、実在の人物"), "実例の代わりに、作った事例で説明を済ませていないか"),
    ("絵文字見出し", re.compile(r"^#{1,6}\s*(?:✅|🎯|📖|🚀|📝|🔍|⚠️|💡|📌|✨)"), "見出しの絵文字が、内容ではなく目印の装飾になっていないか"),
    ("種明かし", re.compile(r"種明かし|白状します|この記事も[^。]{0,30}(?:書きました|使いました)|この記事自体"), "種明かしや自己言及で、内容の検証を置き換えていないか"),
    ("言い切りを避ける", re.compile(r"と言えるでしょう|といえるでしょう|と言えましょう|と思われます|と言わざるを得ません|のかもしれない|のではないか|のだろうか"), "言い切れる内容を、含みのある言い方で逃げていないか"),
    ("行末のコロン", re.compile(r"[：:]$"), "行末のコロンで受けず、文として書けないか"),
    ("ダッシュの演出", None, "長音・ハイフン・ダッシュ・罫線などの演出や輸入記法が残っていないか"),  # 特殊処理
    ("比喩の見出し", None, "短い見出しが、本文の語ではなく比喩のラベルになっていないか"),  # 特殊処理
    ("文末の同型反復", None, "同じ文末が3文以上続いていないか"),  # 特殊処理
    ("短い主題の読点", None, "短い主題の後の「は、」は間のためだけの読点になっていないか"),  # 特殊処理
]

DASH_DECORATION = re.compile(
    r"ー{2,}|[—―─－–]+|"
    r"(?<![A-Za-z0-9_`])-{2,}(?![A-Za-z0-9_`])|"
    r"(?<=[ぁ-んァ-ヴー一-龥])-(?=[ぁ-んァ-ヴー一-龥])"
)


def is_table_or_rule(text: str) -> bool:
    """Markdownの表の区切り行と水平線は、演出のダッシュとして扱わない。"""
    stripped = text.strip()
    if "|" in stripped and re.fullmatch(r"\|?[\s:|-]+\|?", stripped):
        return True
    return bool(re.fullmatch(r"[-*_]{3,}", stripped))


METAPHOR_HEADING = re.compile(
    r"^#{1,6}\s*(?:.{0,10}の(?:正体|壁|入り口|入口|地図|羅針盤|土台|温度|余白|芯|重力|輪郭|静けさ|向こう側|裏側|処方箋|レシピ|設計図)|"
    r"深淵|羅針盤|処方箋|レシピ|設計図|土台|エンジン|燃料|エッセンス|酵母|触媒)\s*$"
)
def hook_categories(text: str) -> set:
    cats = set()
    if re.search(r"【[^】]+】", text):
        cats.add("bracket")
    for inner in re.findall(r"【([^】]+)】", text):
        if re.search(r"衝撃|速報|悲報|神|保存版|完全|最新|必見|大全", inner):
            cats.add("bracket_hook")
    if re.search(r"完全保存版|完全版|保存版|最新版|最新|大全", text):
        cats.add("complete")
    if re.search(r"最強|チート|神(?:機能|ツール|拡張|プロンプト|ワザ|テク|アプリ)", text):
        cats.add("power")
    if re.search(r"\d+\s*(?:選|種|パターン|手順|ステップ)", text):
        cats.add("listnum")
    if "非エンジニア" in text or "コピペ" in text:
        cats.add("audience")
    if "｜" in text:
        cats.add("bar")
    if re.search(r"必見|あなたへ|裏側", text):
        cats.add("hook")
    if "【【" in text:
        cats.add("double_bracket")
    if re.search(r"限定|配布|無料特典", text):
        cats.add("limited")
    if re.search(r"(?:日給|月給)[\d,，]+万円|稼げる", text):
        cats.add("money")
    if re.search(r"衝撃|速報|ヤバ", text):
        cats.add("hype")
    if re.search(r"(?:する|している|したい|悩む|迷う)人(?:は|へ|向け)|してください", text):
        cats.add("imperative")
    return cats
SENTENCE_ENDINGS = ("でしょう", "だろう", "でした", "ました", "ですね", "ます", "です", "である", "だ")


def sentence_end_group(sentence: str) -> Optional[str]:
    stripped = sentence.strip().rstrip("。！？!? 　")
    for name in SENTENCE_ENDINGS:
        if stripped.endswith(name):
            return name
    return None


def list_item_ending(body: str) -> str:
    """箇条書き項目の文末の形を、混在の検出に要る粒度で分ける。"""
    s = body.strip().rstrip("。！？!?").strip()
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    if re.search(r"(です|ます|でした|ました|ください|ましょう)$", s):
        return "敬体・依頼"
    if s.endswith("こと"):
        return "こと止め"
    if re.search(r"(する|しない|できる|なる|ある|いる|だ|である|たい|ない|れる|せる|[うくぐすつぬぶむる])$", s):
        return "述語止め"
    return "体言止め"


def lint_lines(lines):
    findings = []
    in_fence = False
    for i, line in enumerate(lines, 1):
        text = line.strip()
        if text.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or not text:
            continue
        if METAPHOR_HEADING.match(text):
            findings.append({"line": i, "kind": "比喩の見出し", "match": text, "note": "短い見出しが、本文の語ではなく比喩のラベルになっていないか"})
        if text.startswith("#") or i == 1 or (len(text) <= 60 and not text.endswith("。")):
            if len(hook_categories(text)) >= 2:
                findings.append({"line": i, "kind": "釣り見出し", "match": text[:60], "note": "【】・数字・最強・完全保存版などの記号が重なった見出しになっていないか"})
        masked_line = mask_quoted(text)
        run = 0
        previous = None
        reported = False
        for sentence in re.split(r"(?<=[。！？])", masked_line):
            if not sentence.strip():
                continue
            group = sentence_end_group(sentence)
            if group and group == previous:
                run += 1
            else:
                run = 1 if group else 0
            previous = group
            if run >= 3 and not reported:
                findings.append({"line": i, "kind": "文末の同型反復", "match": sentence.strip()[-24:], "note": "同じ文末が3文以上続いていないか"})
                reported = True
        sentence_starts = [
            sentence.strip()[:10]
            for sentence in re.split(r"(?<=[。！？])", masked_line)
            if re.match(r"^(そして|そうして|こうして|だから|しかし|でも|すると|つまり|また|一方|さらに|加えて)[、。]", sentence.strip())
        ]
        if sentence_starts:
            findings.append({"line": i, "kind": "文頭の接続詞", "match": " / ".join(sentence_starts[:3]), "note": "文頭の接続詞が続いていないか"})
        for name, pat, note in PATTERNS:
            if name == "地の文の鉤括弧":
                for m in re.finditer(r"(?:「[^」]{1,200}」|｢[^｣]{1,200}｣)", text):
                    if is_dialogue_quote(text, m):
                        if m.group(0)[:-1].endswith("。"):
                            findings.append({"line": i, "kind": "会話の末尾の句点", "match": m.group(0)[-8:], "note": "カギ括弧内の会話の末尾に句点を打たない慣習がある"})
                        continue
                    findings.append({"line": i, "kind": name, "match": m.group(0), "note": note})
            elif name == "ダッシュの演出":
                if not is_table_or_rule(text):
                    for m in DASH_DECORATION.finditer(mask_quoted(text)):
                        findings.append({"line": i, "kind": name, "match": m.group(0), "note": note})
            elif name in ("短い主題の読点", "比喩の見出し", "文末の同型反復"):
                continue
            elif name == "記法(行末\\)":
                if text.endswith("\\"):
                    findings.append({"line": i, "kind": name, "match": "\\", "note": note})
            else:
                if name == "留保・免責" and text.startswith(("※", ">")):
                    continue
                for m in pat.finditer(text):
                    findings.append({"line": i, "kind": name, "match": m.group(0), "note": note})
        masked = mask_quoted(text)
        # 引用内は除いて、否定対比を見る
        for m in re.finditer(r"ではなく", masked):
            findings.append({"line": i, "kind": "否定対比", "match": m.group(0), "note": "否定してから肯定する対比が連続していないか"})
        # 引用内の「AではなくB」は、言及か使用かを人が見分けられるよう別に出す
        for m in re.finditer(r"「[^」]{0,80}ではなく[^」]{0,80}」", text):
            findings.append({"line": i, "kind": "引用内の否定対比", "match": m.group(0)[:40], "note": "引用した型を、説明の言及として残すか、使用として直すか"})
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
            limit = 14 if m.group(0).startswith(("も", "が")) else 18
            if 1 <= len(topic) <= limit and "　" not in topic and "（" not in topic and "）" not in topic and not re.search(r"(こそ|しか|さえ|に|へ|と|から|まで|より|て)$", topic):
                findings.append({"line": i, "kind": "短い主題の読点", "match": topic + m.group(0), "note": "短い主題の後の読点は間のためだけの読点になっていないか"})
        # 読み仮名風の括弧と補足の括弧の混在は行単位でも拾う
        readings = re.findall(r"（[ぁ-んー]{1,12}）", text)
        if readings and re.search(r"（[^（）ぁ-んー][^（）]{0,29}）", text):
            findings.append({"line": i, "kind": "括弧の混在", "match": readings[0], "note": "読み仮名・補足・内心を同じ括弧で済ませていないか"})
        # 地の文で述語を落とした体言止めの断片（見出し・項目名・表は除く）
        if (
            not text.startswith(("#", "-", "*", "|", ">", "※"))
            and not re.match(r"^\d+[.．]\s", text)
            and 6 <= len(text) <= 60
            and not re.search(r"[。！？!?]$", text)
            and re.search(r"[一-龥ァ-ヴーA-Za-z0-9]$", text)
            and re.search(r"[はがをにへと]", text)
        ):
            findings.append({"line": i, "kind": "体言止めの断片", "match": text[:40], "note": "地の文や手順の説明で述語を落としていないか"})
    # 同じリストの中で文末の形が3種類以上混ざる形
    block: list[tuple[int, str]] = []
    in_fence = False

    def flush_block() -> None:
        items = [body for _, body in block if not re.match(r"^[^：:]{1,24}[：:]", body)]
        if len(items) >= 3:
            kinds = {list_item_ending(body) for body in items}
            if len(kinds) >= 3:
                findings.append({
                    "line": block[0][0],
                    "kind": "箇条書きの文体混在",
                    "match": "・".join(sorted(kinds)),
                    "note": "同じリストの項目で文末の形をそろえられないか",
                })

    for i, line in enumerate(lines, 1):
        text = line.strip()
        if text.startswith("```"):
            in_fence = not in_fence
            flush_block()
            block = []
            continue
        m = None if in_fence else re.match(r"^(?:[-*]|\d+[.．])\s+(.*)$", text)
        if m:
            block.append((i, m.group(1)))
        elif text:
            flush_block()
            block = []
    flush_block()
    findings.sort(key=lambda f: f["line"])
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
            prefix = raw[: end + 4]
            raw = "\n" * prefix.count("\n") + raw[end + 4:]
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
