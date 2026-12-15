# Project LENS 配布版

Project LENSは、AIの回答をブラウザーで表・コード・図として確認できるローカルツールです。表示とレビューはオフラインで利用できます。

## ZIPで使う

[配布用ZIP](https://github.com/masaowatanabe1129/Project-LENS-distribution/releases/latest)を展開し、`Project-LENS` フォルダーを開きます。各版のZIPは [リリース一覧](https://github.com/masaowatanabe1129/Project-LENS-distribution/releases) にあります。

## ソースをコピーして使う

まず以下の4ファイルを開き、内容を同じ名前のUTF-8ファイルとして、同じフォルダーに保存します。

- [index.html](source/index.html) · LENSの画面
- [serve.py](source/serve.py) · ローカルサーバー
- [response.json](source/response.json) · 契約更新の表示サンプル
- [settings.json](source/settings.json) · 表示設定の初期値

AIにLENS用のJSONを作らせるときは、[start.md](source/start.md) の導入プロンプトと [prompt.md](source/prompt.md) を使います。設計書には [design.md](source/design.md)、開発後の変更報告には [development.md](source/development.md) を追加で渡します。

## 起動する

Pythonが使える環境で、配置したファイルと同じフォルダーから `python serve.py` を実行し、ブラウザーで [LENS Workspace](http://127.0.0.1:8001/index.html) を開きます。詳しくは [利用手順](source/README.md) を参照してください。

このリポジトリの直下にある `Project-LENS/` と `LENS/` はGitの管理対象外です。別のプロジェクトに展開して使う場合は、そのプロジェクトのルートからの配置先をそちらの `.gitignore` に記載してください。
