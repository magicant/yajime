# Yajime

Yajime (yet another Japanese input method editor) は、歴史的仮名遣と現代仮名遣の
両方で入力できる日本語 IME です。
[Mozc](https://github.com/google/mozc) に歴史的仮名遣の辞書を加へて作ってゐます。

入力した読みの仮名遣が、そのまま変換結果の仮名遣になります。入力モードを
切り替へる必要はありません。

| 入力 | 変換結果 |
|---|---|
| おもう | 思う |
| おもふ | 思ふ |
| きょうはいいてんきでしょう | 今日はいい天気でしょう |
| けふはいいてんきでせう | 今日はいい天気でせう |

現在開発中です。作者が Windows で試用してゐる段階で、完成したインストーラーはまだ
公開してゐません。

## 設定ファイルの置き場所

Windows では、設定、ユーザー辞書、学習内容を次のフォルダーに保存します。

```
%USERPROFILE%\AppData\LocalLow\Yajime
```

本家の Mozc とは別の IME として扱はれるため、設定や学習内容は共有されません。

## 更新方法

新しい `Yajime64.msi` を実行すると、今入ってゐる版に上書きされます。アンインストールは
不要で、設定や学習内容は残ります。再起動を求められたら再起動してください。

バージョン番号は「年.月.通し番号」の形です。例へば 26.12.3 は、2026 年 12 月に
ビルドした通算 3 番目の版です。

## 制限

- 促音と拗音は小書きだけに対応してゐます。「思って」は入力できますが、「思つて」は
  正しく変換できないことがあります。
- 漢語の字音仮名遣 (「くわんけい」など) は、一部の語だけに対応してゐます。
- 旧字体には対応してゐません。

## 意見や提案

Yajime は、作者が自分で使ふことを主な目的として作ってゐます。そのため、外部からの
issue と pull request は受け付けてゐません。

意見や提案、不具合や誤変換の報告は、
[Discussions](https://github.com/magicant/yajime/discussions) にお寄せください。
ただし、脆弱性は公開の場に書かず、
[非公開の報告フォーム](https://github.com/magicant/yajime/security/advisories/new)から
お知らせください。

## 文書

- [辞書の作り方と精度の測り方](yajime/README.md)
- [Windows での動作確認](yajime/ui_check/README.md)
- [Windows でのビルド方法](docs/build_mozc_in_windows.md) (英語)

## ライセンス

Mozc と同じ [3 条項 BSD ライセンス](LICENSE)です。ただし、第三者が作った次の部分には、
それぞれのライセンスが適用されます。

- [src/data/dictionary_oss](src/data/dictionary_oss): 辞書。複数のライセンスが混在。
  詳細は [README.txt](src/data/dictionary_oss/README.txt) を参照。
- [src/data/test/dictionary](src/data/test/dictionary): テスト用の辞書。上の辞書と同じ。
- [src/data/test/stress_test](src/data/test/stress_test): テスト用の文章。パブリックドメイン。
  詳細は [sentences.txt](src/data/test/stress_test/sentences.txt) を参照。

Yajime は Google の製品ではなく、Google とは関係ありません。
