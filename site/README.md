# オンライン A/B

保存済みの AI 生成文を、Cloudflare Workers 上で左右ランダム・ブラインドに読み比べるためのページです。生成はしません。ペアは `../evals/ab/pairs.example.json` から `build_pairs.py` で `src/pairs.ts` に埋め込みます。

デモ: <https://aoiro-labo.com/kusami-ab/>

A/B 画面の着想は [nanaism/yomiyasu](https://github.com/nanaism/yomiyasu) の A/B 比較ツール（MIT）。文言・レイアウト・実装は独自です。詳細は [CREDITS.md](../CREDITS.md)。

## 画面

- 左右はページを開くたびにランダムです（seed）。片側に偏らないよう、ペア全体でシャッフルします。元の版名は記録後に表示します。
- A と B で違う文字は色付きで表示します。「差分を色付け」で切り替えられます。
- 理由は「選んだ側がよい理由」と「選ばなかった側がダメな理由」の2つを書けます。
- タグは固定の候補に加えて、自由入力で追加できます。
- 左の `問01`… は回答状況です。押すとそのペアに戻れます。

## 構成

- `src/index.ts`: ページ、管理画面、`/api/pairs`、`/api/vote`、`/api/summary`、`/api/admin/generate`
- `src/pairs.ts`: 埋め込んだペアと差分の範囲（`build_pairs.py` の生成物）
- `schema.sql`: D1 のテーブル
- `cloudflare.config.ts`: Worker、D1、Turnstile、秘密値の設定
- `build_pairs.py`: ペアの再生成
- `build_skill.py`: `SKILL.md` を `src/skill.ts` に埋め込む
- `generate_pairs.py`: OpenAI 互換 API で生成し、kusami-nuki を適用する
- `src/skill.ts`: 埋め込んだ `SKILL.md`（`build_skill.py` の生成物）

## デプロイ

```bash
cd site
npm install
python build_pairs.py
python build_skill.py

# D1 を作る（cf deploy の自動 provision に任せる場合は飛ばせる）
cf d1 create kusami-ab

# schema.sql を流す。DATABASE_ID は cf d1 create の出力
cf d1 raw "$DATABASE_ID" --sql "$(cat schema.sql)"
```

既存の D1 に `other_reason` 列がない場合は、次を流します。

```sql
ALTER TABLE votes ADD COLUMN other_reason TEXT NOT NULL DEFAULT '';
```

Turnstile を使う場合は、ウィジェットを作って site key と secret を控えます。

```bash
cf turnstile widgets create --name kusami-ab --domains <公開するホスト> --widget-mode managed
```

`cloudflare.config.ts` の `TURNSTILE_SITE_KEY` に site key を入れます。secret は `.dev.vars` に置きます。

```dotenv
SESSION_SECRET=長いランダム文字列
ADMIN_TOKEN=集計用の長いランダム文字列
TURNSTILE_SECRET=Turnstile の secret
```

```bash
cf deploy --secrets-file .dev.vars
```

`cf deploy` は `bindings.d1({ name: "kusami-ab" })` から D1 を自動で用意できます。既存の D1 を使う場合は `cloudflare.config.ts` の `bindings.d1` に `id` を足してください。

### 既存ドメインの下に出す

`cloudflare.config.ts` の `worker.triggers` に route を置くと、既存ドメインの下で動きます。このリポジトリでは `aoiro-labo.com/kusami-ab/` に置いています。

```ts
triggers: [
  triggers.fetch({ pattern: "aoiro-labo.com/kusami-ab*", zone: "aoiro-labo.com" }),
],
```

Worker は `/kusami-ab` を `/kusami-ab/` にリダイレクトし、`/kusami-ab/` 配下を `/` として扱います。Turnstile の `--domains` には `aoiro-labo.com` を入れてください。

`workers.dev` も使う場合は `worker` に `workersDev: true` を足します。既定では route だけのデプロイになり、`workers.dev` は無効です。

サブドメインに出す場合は `worker.domains` を使います。

```ts
domains: ["ab.example.com"],
```

## スパム対策

- Turnstile: `TURNSTILE_SECRET` が設定されていれば、`/api/vote` で必ず検証します。未設定のプレビューでは検証を飛ばします。
- レート制限: IP のハッシュごとに 1 分 30 票まで。超えたら 429。
- 1 セッション 1 ペア 1 票: `session_hash` と `pair_id` の一意索引で重複を防ぎます。
- Origin 確認: `ALLOWED_ORIGIN` か同じオリジン以外からの POST を拒否します。
- IP は生のまま保存せず、`SESSION_SECRET` をつけて SHA-256 にしたハッシュだけを保存します。
- 本文は 8 KB、理由は 500 文字、タグは 8 個まで。

## 集計

`ADMIN_TOKEN` を持つ人だけが集計できます。

```bash
curl -H "Authorization: Bearer $ADMIN_TOKEN" https://<ホスト>/api/summary
```

返るのは、全体の A/B/引き分け、位置の偏り、ペア別、タグの回数、最近の理由です。点数や合否は出しません。

## 管理画面

`https://aoiro-labo.com/kusami-ab/admin` に `ADMIN_TOKEN` を入れると、集計と生成ができます。トークンはブラウザに保存しません。再読み込みすると再入力が必要です。

### 生成（Workers AI）

外部 API キーは不要です。管理画面でモデル・ジャンル・長さ・プロンプトを入れて「Workers AI で生成」を押すと、Worker が生成し、kusami-nuki を適用して D1 の `pairs` に追加します。追加したペアは公開ページにすぐ出ます。適用しても本文が変わらない場合は保存せず、プロンプトの変更を促します。

使えるモデルは `site/src/index.ts` の `ALLOWED_MODELS` にあります。

- `@cf/deepseek-ai/deepseek-v4.1-flash-1017`
- `@cf/qwen/qwen3.8-27b`
- `@cf/meta/llama-3.3-70b-instruct-fp8-fast`

### 生成（GitHub Actions）

複数モデルをまとめて回す場合は、`generate-pairs.yml` を起動できます。こちらは GitHub とモデル API の設定が必要です。

Worker の環境:

- `GITHUB_REPO`（例: `aoiro-labo/kusami-nuki`）
- `GITHUB_WORKFLOW`（既定: `generate-pairs.yml`）
- `GITHUB_TOKEN`（Actions: write を持つ fine-grained PAT。Worker の secret）

GitHub の Secrets:

- `MODEL_API_BASE`（OpenAI 互換 API のベース。空なら OpenAI）
- `MODEL_API_KEY`
- `CLOUDFLARE_API_TOKEN`（生成後にデプロイも行う場合）
- `SESSION_SECRET`、`ADMIN_TOKEN`、`TURNSTILE_SECRET`
- `KUSAMI_GITHUB_TOKEN`（Worker に入れる PAT）

生成の流れ: 管理画面 → GitHub Actions → `site/generate_pairs.py` → `site/build_pairs.py` → `site/src/pairs.ts` をコミット → `cf deploy`。モデルの API キーは GitHub Secrets にだけ置きます。

## ローカル

```bash
cf dev
```

D1 のローカル状態は `.cloudflare/state` に置かれます。schema をローカルへ流すときは `cf d1 raw <id> --local --sql "..."` を使います。

## ペアの更新

`../evals/ab/pairs.example.json` を変えたら、次を実行して `src/pairs.ts` を作り直します。

```bash
python build_pairs.py
```

生成済みの文章からペアを作る場合は、リポジトリ直下で `python evals/ab/make_pairs.py` を使い、その JSON を `build_pairs.py` の `MANIFEST` に向けます。
