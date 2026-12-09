---
name: kusami-nuki
description: 日本語記事の校閲・推敲で「AI臭さ・キモさ・不要さ」を判定し、書き手の声を残したまま直すためのスキル。言い回しの型（クッション、着地、対比構文、決めゼリフ、誇張された意義づけ、煽りの問い、三拍子スローガン）、文のリズム（読点、短文の連続、否定の連鎖）、見出し、表、構造・配置の指標と、削りすぎを防ぐ上限（位置と順番を優先する、残存0件をゴールにしない、声は型だけ外して残す）を含む。記事の校閲・推敲を頼まれたときに使う。
license: MIT
---

# Proofread aoiro articles

校閲の基準は、利用者自身の文体プロファイル（文体の好み・過去の指摘・確定した規則をまとめた文書）が正本。このスキルは、その中でも「AI臭さ・キモさ・不要さ」の判定指標と、削り方の上限、作業手順をまとめたもの。編集前に文体プロファイルを通読してから使う。

## 判定の前提

- **本人が抜粋して「キモい／不要」とした行は、その時点でノイズとして確定**。「事実だから残すべき」という弁護はしない。前回保持した分も含め、削除するか、事実だけを隣の文へ平らに統合する。
- ただしキモさの対象は**表現の型・重複・蛇足**であって、書き手の本音・毒・温度そのものではない。ツッコミや皮肉（例：「返金自体はできる体制だった（やればできるんじゃん、と言いたくはなる）」）は声として残し、型だけを外す。
- 推測を事実のように書かない。測れない・確認できないものは推測で埋めず、保留か「公式の説明はない」のような事実だけの短い文にする。

## キモさの指標：言い回しの型

次に当たる形は、事実をそのまま置けば足りる場所では外す。

- クッション・前置き・段取り説明：「要するに」「整理しておくと」「〜すると、こうなる」「ここからは〜の話だ」「確認した範囲を日付で並べると」型の予告だけの文（表・リストへの導入として必要な最小限は除く）
- 着地・まとめの定型：「〜という話だ／という話になる」「〜ことにある」「〜わけだ」「〜とされる／〜と見られる」の反復（不確かさ自体は残し、形を変える。例：可能性が高い、観測と一致する）
- 対比構文の反復：「AではなくB」「〜は別問題」型、「何々と何々は別」という言い回し、二重否定・遠回しな否定（「〜わけではない」）
- 決めゼリフ・説教調：事実リストの間に立つ短い断定文（「土台そのものに穴が空いていた。」類）、対称形の総括（「守る所は守れず、迷惑だけが〜に行く」類）、指南調（「〜する必要がある」「〜は今のうちだ」）
- 誇張された意義づけ：「〜そのものを変えていく」「〜したことを意味します」、深そうに聞こえる言い回し（「突き詰めれば、本当に大切なのは〜」）、もったいぶった前振り（「ここが肝心なところです」）、誰もいない相手への反論（「Xだと言うつもりはありませんが」）
- 煽りの問い：「〜とは一体なんだったのか」、「なぜ今〜なのか？」という演出的な問いかけ（見出しでも本文でも）
- 三拍子のスローガンと数の予告：「速さ・安さ・賢さ」型の三つ並べ、「ポイントは3つです」型
- 硬い言い換え：「〜という状態にある」「閉じた状態にある」は直接の形にする（閉じている、等）。「再生できる形で映像まで到達できる」→「映像を再生できる」のように述語を直接にする
- **「記録」という語は使わない**（AIスロップ系Web小説の決まり文句と重なるため本人が強く嫌う）。文脈に応じて 控え・履歴・保存・残っているもの に置き換える。表の見出しや「記録されていない」「記録が残る範囲では」のような形も対象
- 開発者ツールによる観察の断り書き、制作側の裏事情（焼き直し・移行・作業経緯・残タスク・死にコード）は記事に入れない

## キモさの指標：文のリズム

- 読点は、意味の付き先が曖昧になる箇所と、長い主語・条件の区切りにだけ置く。間を作るだけの読点は置かない
- 読点で文を割る前に、1文で流せるかを見る。因果や継続でつながる2文は統合する
- 短文のブツ切りと「〜だ」「〜である」「〜になっている」の単調な連続を避ける。1文だけの独立段落は、論点として必要な場合を除き前後へ統合するか削る
- 否定の連鎖の後ろに蛇足を足さない。「〜ない。〜ない。」の畳みかけ＋補足・感想・譲歩（「〜ではないが」）は重く見える。肯定で言えることは肯定で書く
- 削った後は必ず、読点の過不足と短文の連続を再点検する（削りすぎ・詰めすぎの反動が出やすい）

## キモさの指標：見出し

- 見出しに句読点（、や。）は基本入れない
- カギ括弧での強調・皮肉・オチ付けをしない。公式文言の引用としてのカギ括弧は可
- 結論や評価を要約した見出しにしない。事実・固有名詞の名詞句にする
- 「AとB」型の総括ペア見出しにしない
- 親見出しと子見出しで同じ単語・趣旨を重ねない。親は枠（時系列・範囲）、子は具体的な中身
- 固有名詞単体に寄せすぎて、節の中身（経緯・判断・論点）を霞ませない

## キモさの指標：表

- セルに本文の文章を入れない。セルは名詞・数値・短い句まで
- 本文で述べた表現を表でそのまま繰り返さない。同じ情報は二か所に置かない
- 情報を表の前後で分断しない。表に入る所見は表の前に寄せ、表の後に同じ内容をぶら下げない
- 表の整理は「セルの肥大化と重複の排除」まで。本文側の説明を削って前後のつながりが切れるなら、本文に必要な事実を残し、表は一覧の役割に絞る

## キモさの指標：構造・配置

- 前半で煽って途中で横道を挟み、後半で前半をひっくり返す構成にしない。主張・例外・比較は順番を揃えるか削る
- 2〜3文で終わる薄いセクションは見出しを立てず、親の節の本文へ統合する。ただし統合で情報が詰まりすぎたら、節立てを戻し、親節にリードを付けてつながりを作る
- コールアウト（重要・警告・ヒント）は流れの途中に割り込ませない。節頭か節末に置く。地の文に溶かすと別の段差が出るので、注意書きはコールアウトのまま位置だけを直す
- リスト形式は1節の中で統一する。箇条書きとチェックボックスを併用しない
- 対象ごとの現状の列挙は、短文を区切って並べず、流れのある文で書くか表にまとめる
- 表・見出し・前段ですでに言っていることの繰り返し（角度を変えた念押し）は削る。繰り返しは後段で論点として必要な箇所にだけ残す

## 削り方の上限

- **「消す」より「位置と順番を直す」を優先する**。分断やねじれは、順番の入れ替えと「同じ情報を二か所に置かない」だけで解消できる部分が多い。戻すときも元の文をそのまま差し戻さず、前後の流れに合う位置へ組み替える
- **特定の言い回し・記法の「残存0件」をゴールにしない**。文脈上自然に残してよい一言や、置き換えて生かせるニュアンスまで一律に削ると、ルール通りに掃除した跡が目立つ
- 統合・圧縮で情報を詰め込みすぎない。一息で読む重さ・硬さが出たら戻す
- 書き手の声・温度は型だけ外して残す。事実の羅列だけの平坦な事務文にしない
- 修正の振れ幅は上下限を意識する。指摘への修正が極端から極端へ振れていないか確認する

## Keep the required optional and situational split

- Read every sentence that states a condition or a step and ask whether it is required, optional, or situational.
- Keep those three kinds apart in the wording and never rewrite a situational step as a required step.
- Check each list and table for the same collapse and fix it at the proofreading stage before the user sees the draft.

## Remove backstory and Amazon links

- Delete production backstory from a public article such as a rewrite, a migration, a work history, a remaining task, or dead code.
- Keep only the facts a reader needs to use or verify the subject.
- Remove every Amazon link and Amazon affiliate link from the draft without exception.
- Check the draft again after a fix because an Amazon card or a backstory sentence can survive inside a figure caption or a link card.

## Name machines and add missing words

- Write a machine name as its formal name plus its model number at first mention and use the model number alone after that.
- Never shorten a machine name into a strange abbreviation.
- Add a subject, an object, or a modifier where the context alone leaves the meaning unclear.
- Keep the added words short and keep the verified facts, numbers, and model numbers exact.

## 手順

1. 利用者の文体プロファイルを通読する
2. 原文を通読し、上の指標で候補を洗い出す。語彙だけでなく構造・配置・順番まで見る
3. 直しは「位置と順番 → 重複の寄せ → 型の除去」の順に検討し、削除は最後の手段にする
4. `yomiyasu` は名前を出して頼まれたときだけ使う（スキル側の発動条件）。使う場合は現行版の手順どおり lint → 1か所ずつ推敲 → check → verify を回す
5. 編集後に全文を通読し、文と文のつながり・語尾・詰めすぎを確認する
6. 数値・固有名詞が編集前後で崩れていないか照合し、Hugoビルドを通す
7. 修正内容を一覧で報告する。報告は「実施内容」「検証結果」「未完了・保留」の3項目のみ、簡潔に

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.
- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Ask the user to confirm a fact you could not verify instead of smoothing over the gap in the article.
- Split a long proofread into a fact check and a wording check when one pass keeps missing errors.
