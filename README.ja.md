# Otto

[English](README.md) · [プロジェクト](https://agent-frontier.github.io/otto/)
· [Wiki](https://agent-frontier.github.io/otto/wiki/) · [用語集（英語）](docs/glossary.md)

やり直すたびに、うまくいった方法まで忘れる必要はありません。
目標を決めるのはあなたです。モデルは [Bash](https://www.gnu.org/software/bash/) でコマンドを実行し、会話履歴を編集できます。
どの手順を選び、何を覚えておくかはモデルに任せます。

## Otto を作る理由

たとえば、売上データをまとめるときに、二つのファイルに同じ注文が入っていたとします。
最初の試行で二重に計上しても、合計を検証すれば誤りがわかります。
前の作業を壊さずに別のエージェントが別解を試し、採用する結果をあなたが選べるようにしたいのです。

| 状態 | 機能 |
|---|---|
| 利用可能 | ターミナル、ブラウザー、履歴の編集、使用量表示、チェックポイント |
| 試験的 | Python 3.11 以降の追加ライブラリを使う [GitHub Copilot](docs/copilot.md) |
| 計画中 | [ネイティブアプリ](docs/architecture.md)、分離した環境での並列実行、検証した知見の共有 |

## 始める

Linux または macOS のターミナルを使います。Windows では
[WSL2](https://learn.microsoft.com/ja-jp/windows/wsl/install) の Linux ターミナルを開いてください。
[Git](https://git-scm.com/downloads) でプロジェクトを取得し、[uv](https://docs.astral.sh/uv/) で Python を設定します。

**現在の Otto はサンドボックスではありません。** コマンドは確認なしで、あなたの権限で実行されます。
信頼できないプロジェクトには使い捨ての環境を用意してください。

```sh
git clone https://github.com/agent-frontier/otto.git
cd otto
uv sync --locked --python 3.12 --extra dev
uv run --no-sync otto --version
```

最後のコマンドはモデルを呼び出さずに `otto` とバージョンを表示します。
PyPI の同名パッケージは別のプロジェクトです。

[接続先](docs/usage.md#providers) を選ぶか、[Copilot の手順](docs/copilot.md) に従ってください。
ターミナルでは `uv run --no-sync otto`、ブラウザーでは `uv run --no-sync otto web` を実行します。
データは `~/.otto` に保存します。既存のアカウントやセッションは取り込みません。

## 詳細

[設定](docs/config.md) · [安全性](docs/security.md) · [作業画面](docs/workbench.md) ·
[デスクトップ版](desktop/README.md) (Node 22.12+)

Otto は [Microsoft FreeHand](https://github.com/microsoft/FreeHand) から派生した独立プロジェクトです。
[MIT ライセンス](LICENSE) · [第三者の権利表示](THIRD_PARTY_NOTICES.md)
