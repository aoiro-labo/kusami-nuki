# 参考にした資料とクレジット

## A/B 画面

A/B 画面の着想は [nanaism/yomiyasu](https://github.com/nanaism/yomiyasu) の A/B 比較ツール（MIT）から得ている。文言・レイアウト・実装は独自。差分の色付け、回答状況、理由とタグの記録、終了後の集計は kusami-nuki 側の実装。

## 参考元

- [nanaism/yomiyasu](https://github.com/nanaism/yomiyasu)：リポジトリ構成と検証の進め方を参考にした。スキル定義を `skills/<name>/SKILL.md` に置く構成、Before → After の例で示す方法、推敲前後を比べて意味の変化を点検する検証（evals）の考え方と、意味保持を最優先にする手順・照合の進め方を取り入れた。A/B 画面の着想も同リポジトリの A/B 比較から。実装と文言は独自。非生物主語・比喩動詞、述語の消失、直訳調の観点も取り込んだ。スロップ語彙の一覧は、yomiyasu の語彙リストを参考に、このリポジトリで扱う語だけへ絞って独自に作った
- [AnIT012/nihongo](https://github.com/AnIT012/nihongo)：推敲の前と後を比べ、数値・否定・確かさ・強さ・程度の言葉が変わった文を見つける考え方を参考にした。意味のズレを機械的に候補にする検査と、本人の確認を挟む運用の参考にしている
- [coji/natural-japanese](https://github.com/coji/natural-japanese)：読者に応じた編集、専門用語や条件の保持の観点を参考にした
- [blader/humanizer](https://github.com/blader/humanizer)：「XではなくY」「一行の決めゼリフで締める」など、AIっぽさの兆候の整理を取り入れた
- minorun365 氏の [Qiita 記事「手書きをやめた途端、ブログが全部AI臭くなったあなたへ！ マシにする方法教えます」](https://qiita.com/minorun365/items/faa50b7662b86e1df29c)：言い回しを具体的な値や事実に置き換える観点を取り入れた
- veltrea 氏の [note 記事「ブログ界隈に広がるAIスロップ」](https://note.com/veltrea/n/n13bfdc877924)：「できる」と「できそう」を混ぜない、前提条件を明示する観点を取り入れた
- st43 氏の [Zenn 記事「ドキュメントのAI Slopを抑止するためのSkillつくってあんま意味なかったので消した」](https://zenn.dev/st43/articles/a4eaee738d4626)と、記事が引く論文 [Measuring AI "Slop" in Text (2025)](https://arxiv.org/abs/2509.19163)：長さに対して中身が薄い段落と本題から外れた堆積の観点と、LLM の自己判定はスロップを過小評価するという前提を取り入れた
- watany 氏の [Qiita 記事「AIエージェントがあれば技術書なんてすぐ書けるでしょ、と思ったが無理だった」](https://qiita.com/watany/items/11358e8e8966d5e48a09)：輸入された記法（emダッシュ、コロン付き箇条書き）の観点と、型を機械的に刈り取ると別の偏りの単調な文章になるという注意を取り入れた
- よしむら氏の [note 記事「AI SLOPに苦言する私が自分のnoteを調べてみた」](https://note.com/datamanagement/n/n9469a562b169)：文の長さの均質化（変動係数）、読点間隔、段落冒頭の接続詞の増加という、形態素解析で測れる変化を取り入れた
- [iKora128/stop-ai-slop-jp](https://github.com/iKora128/stop-ai-slop-jp)：全段落が同じ長さ・同じ着地になる均質化の観点が、文長CV の検出と重なることを確認した
- ttaniguchi 氏の [Zenn 記事「AIが書く量を増やすより、AIスロップを減らしたい」](https://zenn.dev/ttaniguchi/articles/ai-prompting-next)：内容が正しくても読み手の判断に使いにくい成果物はスロップだという観点を、薄さの判定に取り入れた
- inukai-masanori 氏の [Qiita 記事「AIを介したやり取りは、放っておくとAI Slopを加速させるかも」](https://qiita.com/inukai-masanori/items/141e960b0bab8015bdae)：全部が同じ調子で並んで本題が埋もれるという観点を、語調と着地の均一さとして取り入れた
- peryton 氏の [note 記事「AIが書いた文章は、ほんとうにゴミなのか？」](https://note.com/nice_loris4267/n/nfa3f4e08a8ae)：スロップは理路が薄いまま補助線だけが増えた文章だという整理を取り入れた。薄さの判定で、補助線が理路を支えているかを見る
- 大西夢氏の卒業論文「AI生成文からみた「自然な日本語」についての研究」（広島大学文学部, 2025年度）：読点・文長・段落・接続詞・文末・TTR・表現態度の比較と、読み手の認識と統計的特徴のずれを、判定の考え方と限界の記述に取り入れた
- coji 氏の [Zenn 記事「AI臭は語彙よりリズムに出る」](https://zenn.dev/coji/articles/natural-japanese-ai-smell-lint)：文長バースト性、段落構造の均質さ、体言止めの欠如、文頭反復の逆転、否定対比の比率という観点を、検出と限界の記述に取り入れた
- similarmetal 氏の [Qiita 記事「AIは日本語が苦手？トークンとデータで見る言語格差の現実」](https://qiita.com/similarmetal/items/c964b64f79fd1d3ecb75)：日本語の学習データ比率とトークン効率の差を、限界の記述に取り入れた
- KURIeIGHT 氏の [Qiita 記事「『言語化のきっかけ』を言語化する」](https://qiita.com/KURIeIGHT/items/1d169d1a47cf27ddbc57)：小さな違和感を評価にせず1行で残し、繰り返しから規則や価値観を作る考え方を、文体プロファイルの材料集めに取り入れた
- maudie 氏の [AIの言語と人間の言語](https://zenn.dev/maudie/articles/29b0e423423e46)、[AIの日本語は、文法的に間違っている](https://zenn.dev/maudie/articles/93020664b71913)、[AI共通語辞書をつくる](https://zenn.dev/maudie/articles/9206736907b49f)：生成原理の違いから見た癖の整理、文法の層の限界、条件付き命令文の書き方を、判定の考え方と限界の記述に取り入れた
- カクヨムの[推奨タグ案内](https://kakuyomu.jp/info/entry/geneai_tag)、アルファポリスの[AI生成作品への対応](https://www.alphapolis.co.jp/topic/important/25)、AIBookCraftの[なろうAIルールまとめ](https://aibookcraft.app/ja/blog/narou-ai)、Textfallの[投稿サイトAI規約まとめ](https://note.com/textfall_app/n/n203365e4be18)：Web小説のAI利用作品の探し方、投稿サイトのAI表示、著作権の注意を [docs/web-novel-research.md](docs/web-novel-research.md) に整理した

学術論文、日本語処理・テキスト平易化の研究、評価方法の参考文献は [docs/research.md](docs/research.md) にまとめている。
