# 開発の手引き

Yajime は、[Mozc](https://github.com/google/mozc) のフォークとして開発してゐる、
歴史的仮名遣と現代仮名遣の両方に対応した日本語 IME です。入力した読みと変換結果の
仮名遣を常に一致させることを目的としてゐます。概要は [README.md](README.md) を
参照してください。

この文書には、AI エージェントを含む開発者が、コードを読むだけでは気付きにくい
決まりと注意点を書きます。

## Mozc から引き継いだ部分

- 今後も Mozc の更新を取り込めるやうに、Mozc から引き継いだファイルの変更は
  必要な範囲にとどめます。Yajime だけで使ふスクリプトなどは `yajime` に置きます。
- 実行ファイル名の `mozc_*.exe` や、コードの中の `Mozc` といふ名前は、意図して
  残してゐます。Yajime に書き換へないでください。

## 文章の書き方

- Yajime で加へる日本語の文書、コメント、画面の文言と、pull request の説明は、
  歴史的仮名遣で書きます。漢字は新字体を使ひ、促音と拗音は小書きに
  します (例: 「使ってゐる」「でせう」)。
- Mozc から引き継いだ画面の文言と、記号の候補に付く説明も、歴史的仮名遣に直します。
  入力に使ふ読みは変へません。
- Mozc から引き継いだ英語の文書とコメントは、英語のままにします。

## テスト

`src` ディレクトリで実行します。準備については、
[Linux でのビルド方法](docs/build_mozc_for_linux.md)を参照してください。

```sh
bazelisk test ... --build_tests_only -c dbg    # すべてのテスト
bazelisk test base:util_test -c dbg            # 一つのテスト
```

- Windows 専用のコードは Linux ではビルドされません。pull request を作ると、Linux と
  Windows の両方でテストが実行されます。
- Windows での入力や画面の表示は、手動で実行する
  [動作確認の仕組み](yajime/ui_check/README.md)で確かめられます。
- `BUILD.bazel` などの Bazel のファイルは、`buildifier -r .` で書式を整へます。書式は
  pull request でも検査されます。

## 変更するときの注意

- 歴史的仮名遣の辞書 `src/data/dictionary_oss/dictionary_hist.txt` は手で編集せず、
  [辞書の作り方](yajime/README.md)に従って作り直します。Mozc の更新で、
  同じディレクトリの `id.def` や `dictionary00.txt` などが変はったときも作り直します。
- 辞書を作り直したら、`src` ディレクトリで
  `bazelisk test data/dictionary_oss:evaluation_diff_test -c dbg` を実行します。変換結果に
  差が出たら内容を確かめ、問題がなければ `evaluation.tsv` を更新します。
- UniDic で読みを付けた例文は、ライセンスの都合でリポジトリに含めません。
- 画面の訳のファイル (`.qtts`) を直したら、`lrelease` で `.qm` も作り直します。
  ビルドでは自動で作られません。手順は
  [config_dialog の README](src/gui/config_dialog/README.md) にあります。
- `src/data/emoji/emoji_data.tsv` は Mozc のツールが生成したファイルなので、
  編集しません。
- `yajime/set_version.py` を実行すると `src/version.bzl` が書き換はります。この変更は
  コミットしません。
- Windows に登録する IME の識別子 (CLSID) は、`src/win32/base/tsf_profile.cc`、
  `src/base/system_util.cc`、`yajime/ui_check/setup.ps1` の三か所に書かれてゐます。
  変へるときは必ず揃へます。

## Pull request

- 外部からの issue と pull request は受け付けてゐません。意見や報告は
  [Discussions](https://github.com/magicant/yajime/discussions) にお寄せください。
- 宛先は `magicant/yajime` の `master` です。フォーク元の `google/mozc` に送らないやうに
  注意します。
- 作る前に、変更をサブエージェントにレビューさせます。
- 説明は[テンプレート](.github/pull_request_template.md)に沿って書きます。冒頭では、
  個々の事実を並べるだけでなく、問題の背景を端的に伝へます。
