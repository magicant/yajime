# 歴史的仮名遣の辞書

Yajime が Mozc に加えている歴史的仮名遣の辞書は、
[`dictionary_hist.txt`](../src/data/dictionary_oss/dictionary_hist.txt) です。
この文書では、この辞書の作り方と、変換の精度の測り方を説明します。

## 辞書の作り方

辞書は手で編集せず、[`build_dictionary.py`](dictionary/build_dictionary.py) で
作ります。Mozc にある現代仮名遣の項目を元に、品詞とコスト (語の優先度) を
引き継ぎ、読みと表記だけを歴史的仮名遣に直します。直し方には次の三つがあります。

- 活用の規則。例えば、五段・ワ行の動詞をハ行の活用に直します。
- 語の表。[`words.tsv`](dictionary/words.tsv) に書いた語を直します。
- 青空文庫の用例。旧仮名の作品のふりがなと本文を数え、実際に使われている
  仮名遣に直します。対象の作品は [`works.tsv`](dictionary/works.tsv) にあります。

最後に、現代仮名遣の文に影響しにくくするため、助詞と紛れやすい短い語の優先度を
下げます。

辞書を作り直すには、Python 3 で次のように実行します。`aozora` は作品の保存先で、
どこでも構いません。

```sh
python3 yajime/dictionary/aozora.py aozora
python3 yajime/dictionary/build_dictionary.py aozora
```

語を追加したいときは、`words.tsv` に行を加えて辞書を作り直します。1 列目が「前方」の
行は、活用する語のように、読みと表記の先頭が一致する項目をすべて直します。「完全」の
行は、全体が一致する項目だけを直します。元になる項目が Mozc にない語は追加できません。

## 精度の測り方

まず、変換を試すためのプログラムと辞書のデータを `src` ディレクトリでビルドします。

```sh
bazelisk build -c opt //converter:converter_main //data_manager/oss:mozc_dataset_for_oss
```

次に、リポジトリの最上位のディレクトリで
[`evaluate.py`](evaluation/evaluate.py) を実行します。

```sh
python3 yajime/evaluation/evaluate.py \
    src/bazel-bin/converter/converter_main \
    src/bazel-bin/data_manager/oss/mozc.data \
    yajime/evaluation/historical.tsv yajime/evaluation/modern.tsv
```

[`historical.tsv`](evaluation/historical.tsv) と
[`modern.tsv`](evaluation/modern.tsv) は、辞書の問題を見つけるために書いた短い例文です。
よく使う語や、間違えやすい並びに偏っているため、実際の文章での精度はわかりません。

実際の文章での精度を測るための例文は、
[`make_sentences.py`](evaluation/make_sentences.py) で青空文庫の作品から作ります。
読みを付けるために UniDic を使います。UniDic のライセンスは CC BY-NC-SA 4.0 なので、
UniDic で読みを付けた例文はこのリポジトリに含めていません。
