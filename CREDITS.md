# 参考にした資料とクレジット

## A/B 画面

A/B画面の着想は[nanaism/yomiyasu](https://github.com/nanaism/yomiyasu)のA/B比較ツール（MIT）から得ています。差分の色付け、回答状況、理由とタグの控え、終了後の集計はkusami-nuki側で実装しました。

## 参考元

- [nanaism/yomiyasu](https://github.com/nanaism/yomiyasu)：リポジトリ構成（スキル定義を`skills/<name>/SKILL.md`に置く形）と検証の進め方を参考にしました。Before→Afterの例、推敲前後を比べて意味の変化を点検するevals、意味保持を最優先にする手順と照合、A/B画面の着想も同リポジトリからです。非生物主語・比喩動詞、述語の消失、直訳調も取り込みました。スロップ語彙の一覧はyomiyasuの語彙リストを参考に、このスキルで扱う語だけに絞りました
- [AnIT012/nihongo](https://github.com/AnIT012/nihongo)：推敲の前後を比べ、数値・否定・確かさ・強さ・程度の言葉が変わった文を見つける方法を参考にしました。意味のズレを機械的に候補にし、本人の確認を挟む運用も参考にしています
- [coji/natural-japanese](https://github.com/coji/natural-japanese)：読者に応じた編集と、専門用語や条件を残す判断を参考にしました
- [blader/humanizer](https://github.com/blader/humanizer)：「XではなくY」「一行の決めゼリフで締める」など、AIっぽさの兆候の分け方を取り入れました
- minorun365 氏の [Qiita 記事「手書きをやめた途端、ブログが全部AI臭くなったあなたへ！ マシにする方法教えます」](https://qiita.com/minorun365/items/faa50b7662b86e1df29c)：言い回しを具体的な値や事実に置き換える判断に使いました
- veltrea 氏の [note 記事「ブログ界隈に広がるAIスロップ」](https://note.com/veltrea/n/n13bfdc877924)：「できる」と「できそう」を混ぜないことと、前提条件の明示に使いました
- st43 氏の [Zenn 記事「ドキュメントのAI Slopを抑止するためのSkillつくってあんま意味なかったので消した」](https://zenn.dev/st43/articles/a4eaee738d4626)と、記事が引く論文 [Measuring AI "Slop" in Text (2025)](https://arxiv.org/abs/2509.19163)：長さに対して中身が薄い段落と本題から外れた堆積の見方と、LLMの自己判定はスロップを過小評価するという前提を、判定に使っています
- watany 氏の [Qiita 記事「AIエージェントがあれば技術書なんてすぐ書けるでしょ、と思ったが無理だった」](https://qiita.com/watany/items/11358e8e8966d5e48a09)：輸入された記法（emダッシュ、コロン付き箇条書き）の見方と、型を機械的に刈り取ると別の偏りの単調な文章になるという注意を、削り方の上限に使いました
- よしむら氏の [note 記事「AI SLOPに苦言する私が自分のnoteを調べてみた」](https://note.com/datamanagement/n/n9469a562b169)：文の長さの均質化（変動係数）、読点間隔、段落冒頭の接続詞の増加を、検出の数値にしました
- [iKora128/stop-ai-slop-jp](https://github.com/iKora128/stop-ai-slop-jp)：全段落が同じ長さ・同じ着地になる均質化は、文長CVの検出で見ています
- ttaniguchi 氏の [Zenn 記事「AIが書く量を増やすより、AIスロップを減らしたい」](https://zenn.dev/ttaniguchi/articles/ai-prompting-next)：内容が正しくても読み手の判断に使いにくい成果物はスロップだという分け方を、薄さの判定に使いました
- inukai-masanori 氏の [Qiita 記事「AIを介したやり取りは、放っておくとAI Slopを加速させるかも」](https://qiita.com/inukai-masanori/items/141e960b0bab8015bdae)：全部が同じ調子で並んで本題が埋もれる形を、語調と着地の均一さとして判定に入れました
- peryton 氏の [note 記事「AIが書いた文章は、ほんとうにゴミなのか？」](https://note.com/nice_loris4267/n/nfa3f4e08a8ae)：スロップは主張が薄いまま補足だけが増えた文章だという分け方を、薄さの判定に使いました。補足が主張を支えているかを見ます
- 大西夢氏の卒業論文「AI生成文からみた「自然な日本語」についての研究」（広島大学文学部, 2025年度）：読点・文長・段落・接続詞・文末・TTR・表現態度の比較と、読み手の認識と統計的特徴のずれを、判定と限界の説明に使いました
- coji 氏の [Zenn 記事「AI臭は語彙よりリズムに出る」](https://zenn.dev/coji/articles/natural-japanese-ai-smell-lint)：文長バースト性、段落構造の均質さ、体言止めの欠如、文頭反復の逆転、否定対比の比率を、検出と限界の説明に使いました
- similarmetal 氏の [Qiita 記事「AIは日本語が苦手？トークンとデータで見る言語格差の現実」](https://qiita.com/similarmetal/items/c964b64f79fd1d3ecb75)：日本語の学習データ比率とトークン効率の差を、限界の説明に使いました
- KURIeIGHT 氏の [Qiita 記事「『言語化のきっかけ』を言語化する」](https://qiita.com/KURIeIGHT/items/1d169d1a47cf27ddbc57)：小さな違和感を評価にせず1行で残し、繰り返しから規則や価値観を作る方法を、文体プロファイルの材料集めに使いました
- maudie 氏の [AIの言語と人間の言語](https://zenn.dev/maudie/articles/29b0e423423e46)、[AIの日本語は、文法的に間違っている](https://zenn.dev/maudie/articles/93020664b71913)、[AI共通語辞書をつくる](https://zenn.dev/maudie/articles/9206736907b49f)：生成原理の違いから見た癖、文法では測れない部分、条件付き命令文の書き方を、判定と限界の説明に使いました
- カクヨムの[推奨タグ案内](https://kakuyomu.jp/info/entry/geneai_tag)、アルファポリスの[AI生成作品への対応](https://www.alphapolis.co.jp/topic/important/25)、AIBookCraftの[なろうAIルールまとめ](https://aibookcraft.app/ja/blog/narou-ai)、Textfallの[投稿サイトAI規約まとめ](https://note.com/textfall_app/n/n203365e4be18)：Web小説のAI利用作品の探し方、投稿サイトのAI表示、著作権の注意は[docs/web-novel-research.md](docs/web-novel-research.md)にまとめました

- manju_summoner氏の[X投稿（ClaudeのOutputStyle）](https://x.com/manju_summoner/status/2133237609812156785)：術語の言い直し、意味の広い言葉の使い回し、擬人化、複合語の区切りを、判定の説明に使いました
- tetumemo氏の[X投稿（Museのトークン消費の調査）](https://x.com/tetumemo/status/2135888239412347217)：誤認と真犯人の物語、一行ごとの改行、句読点の重複、同意確認の問いかけを、判定の説明に使いました
- midzsupi氏の[X投稿（AI4体の予想）](https://x.com/midzsupi/status/2136952817483124915)：対比の決めゼリフと対比の後の流れと半角引用符と煽りの問いと誘導の矢印を判定の説明に使いました
- tackmix9393氏の[YouTube動画（Behind the Maskのデモ検証）](https://www.youtube.com/watch?v=n4-t-HvfSp0)：自問の反復と論点の切り分け宣言と説明調の文末と提示の宣言を判定の説明に使いました
- AnIT氏の[X投稿（Nihongoの更新）](https://x.com/sincostansinhk/status/2137913049168359440)：AI語彙の比喩名詞を判定の説明に使いました
- なゆえんじん氏の[X投稿（脱臭スキルの紹介）](https://x.com/nayuengin/status/2138062521848451305)：煽りラベルと記号箇条書きを判定の説明に使いました
- ピジェ氏の[Qiita記事（AIくささの指摘まとめ）](https://qiita.com/piijey/items/5e60a15028b305d2f285)：節参照記号とコピュラ回避と結論回避の定型を判定の説明に使いました

学術論文、日本語処理・テキスト平易化の研究、評価方法の参考文献は[docs/research.md](docs/research.md)にあります。
