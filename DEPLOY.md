# Render デプロイ手順書

このドキュメントは、JLPT N3 ベトナム語学習アプリを **Render（無料枠）** にデプロイし、外部URLで他の人に共有するまでの手順です。

最終ゴール：`https://jlpt-n3-app-xxxx.onrender.com` のような公開URLが発行され、誰でも登録・学習できる状態。

---

## 全体の流れ

| ステップ | 所要時間 | 概要 |
|---------|---------|------|
| 1. Git のインストール | 5分 | コードをGitHubにアップロードするツール |
| 2. GitHub アカウント作成 | 5分 | コード置き場 |
| 3. ローカル動作確認 | 5分 | デプロイ前にPCで動くことを確認 |
| 4. GitHub にコードを push | 10分 | コードをクラウドへ |
| 5. Render にサインアップ | 5分 | ホスティング先 |
| 6. Render Blueprint で一括デプロイ | 10分 | アプリ + DB を自動構築 |
| 7. OpenAI API キーを設定 | 2分 | 音声機能を使う場合のみ |
| 8. URL の確認・共有 | 1分 | 完了 |

---

## ステップ 1: Git のインストール

すでにダウンロード中の `Git - Install for Windows` を完了させてください。

1. https://git-scm.com/download/win からインストーラーをダウンロード（64-bit Git for Windows Setup）
2. インストーラーを実行。**設定はすべてデフォルトのまま「Next」連打でOK**
3. インストール完了後、PowerShell を開いて確認：
   ```
   git --version
   ```
   `git version 2.xx.x` と表示されれば成功

---

## ステップ 2: GitHub アカウント作成

1. https://github.com/signup にアクセス
2. メールアドレス（`tomo.maeda720@gmail.com` など）でサインアップ
3. ユーザー名を決める（例: `tomomaeda720`）。後で URL に出ます
4. メール認証を完了

すでにアカウントをお持ちの場合はそのままステップ3へ。

---

## ステップ 3: ローカル動作確認

デプロイ前に、変更したコードがPC上でも動くか確認します。

1. PowerShell を開いて driver_app フォルダに移動：
   ```
   cd C:\Users\User\Downloads\driver_app
   ```

2. 必要なライブラリをインストール（追加された gunicorn と psycopg2-binary が入ります）：
   ```
   python -m pip install -r requirements.txt
   ```

3. アプリを起動：
   ```
   python app.py
   ```

4. ブラウザで http://127.0.0.1:5000 を開いて、ログイン画面が出ればOK
   - 管理者: `admin` / `admin123`

5. 確認できたら、PowerShell の画面で `Ctrl+C` を押して停止

---

## ステップ 4: GitHub にコードを push

PowerShell で driver_app フォルダにいる状態で、以下を順番に実行します。

### 4-1. Git の初期設定（初回のみ）

```
git config --global user.name "Tomoyuki Maeda"
git config --global user.email "tomo.maeda720@gmail.com"
```

### 4-2. ローカルリポジトリを作成し、コードを記録

```
git init
git branch -M main
git add .
git commit -m "Initial commit: JLPT N3 vocabulary learning app"
```

### 4-3. GitHub に空のリポジトリを作成

1. https://github.com/new にアクセス
2. **Repository name**: `jlpt-n3-app`（任意）
3. **Public** か **Private** を選択（社内利用のみなら Private 推奨）
4. **README、.gitignore、license は何も追加しない**（既にローカルにあるので衝突する）
5. `Create repository` ボタンをクリック

### 4-4. ローカルのコードを GitHub に push

作成後の画面に表示される `…or push an existing repository from the command line` のコマンドを使います。
PowerShell で以下を実行（USERNAME を自分の GitHub ユーザー名に置き換え）：

```
git remote add origin https://github.com/USERNAME/jlpt-n3-app.git
git push -u origin main
```

初回 push 時にブラウザが立ち上がり、GitHub にログインを求められます。承認すれば完了。

GitHub の自分のリポジトリページをリロードして、`app.py`、`render.yaml` などのファイルが見えればOKです。

---

## ステップ 5: Render にサインアップ

1. https://render.com/ にアクセス
2. **Get Started for Free** をクリック
3. **Sign up with GitHub** を選択 → GitHub アカウントでログイン → 認証承認
4. ダッシュボードが開けばOK

---

## ステップ 6: Render Blueprint で一括デプロイ

`render.yaml` ファイルを置いてあるので、Render は1クリックでアプリ + PostgreSQL を自動構築できます。

1. Render ダッシュボードの右上 **New +** → **Blueprint** をクリック
2. **Connect a repository** で先ほどの `jlpt-n3-app` を選択
   - 初回は `Configure GitHub App` でリポジトリへのアクセスを許可
3. **Blueprint Name**: `jlpt-n3` など好きな名前
4. `Apply` をクリック
5. しばらく（5〜10分）待つと、以下が自動で作られます：
   - Web Service: `jlpt-n3-app`（Flask アプリ）
   - PostgreSQL: `jlpt-n3-db`（無料、90日間有効）

進捗は画面下部のログで確認できます。`Your service is live` と出れば成功。

URL は `https://jlpt-n3-app-xxxx.onrender.com` のような形で発行されます。

---

## ステップ 7: OpenAI API キーを設定（音声機能を使う場合のみ）

音声アップロード→単語抽出機能を使う場合のみ必要です。

1. Render ダッシュボードで `jlpt-n3-app` をクリック
2. 左メニューの **Environment** をクリック
3. `OPENAI_API_KEY` の行で **Edit** をクリック
4. OpenAI のキー（`sk-...`）を入力 → Save
5. アプリが自動で再デプロイされます

OpenAI APIキーは https://platform.openai.com/api-keys から取得できます。

---

## ステップ 8: URL の確認・共有

1. Render ダッシュボード → `jlpt-n3-app` の上部に表示される URL をコピー
2. ブラウザで開いて動作確認
3. その URL を試験運用メンバーに共有

### 学習者の使い方

1. URL にアクセス
2. **新規登録** から自分のアカウントを作成
3. ログイン → 単語学習・クイズ

管理者は `admin / admin123` でログインすれば、全学習者の進捗が見られます。
**初回ログイン後、admin のパスワードは必ず変更してください**（後述）。

---

## 注意事項

### 無料プランの制限

- **アクセスがない時間帯はサーバーが停止**します。最初のアクセスから起動完了まで30〜60秒かかります。常時起動が必要なら Starter プラン（$7/月）にアップグレード可能。
- **PostgreSQL 無料 DB は 90 日で削除されます**。期限が近くなったらデータをエクスポートし、新しい DB を作成してください。
- **ファイルシステムは揮発性**です。アップロードした音声ファイルはリクエスト処理後すぐに削除されるので問題ありません（DBにはデータが残ります）。

### セキュリティ

1. **admin パスワードを必ず変更**してください。現状は `admin123` という弱いパスワードです。コード内 `app.py` の `init_db()` 内、または DB に直接 SQL でパスワードハッシュを書き換える必要があります（要相談）。
2. **GitHub に OpenAI APIキーを絶対に push しない**こと。`.gitignore` で `.env` を除外しています。
3. リポジトリは Private を推奨。

### コード更新時のデプロイ

コードを修正したら：
```
git add .
git commit -m "変更内容の説明"
git push
```

これだけで Render が自動的に再デプロイします。

---

## トラブルシュート

| 症状 | 原因 | 対処 |
|------|------|------|
| Build が失敗する | `requirements.txt` の不備 | Render のビルドログを確認 |
| アプリは起動するが DB エラー | `DATABASE_URL` 未設定 | Render 側で Environment を確認 |
| 音声機能だけ動かない | `OPENAI_API_KEY` 未設定 | ステップ7を実施 |
| `git push` で認証エラー | GitHub のパスワード認証廃止 | Personal Access Token を使うか、GitHub Desktop アプリを利用 |
| アプリが起動しない | logs で `init_db()` のエラー | DB スキーマ初期化失敗。Render のログを確認 |

不明点があれば、Render ダッシュボードの **Logs** タブのスクリーンショットを共有してください。
