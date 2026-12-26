#!/usr/bin/env python3
"""青空文庫の作品から、evaluate.py で使う例文を作る。

使い方: make_sentences.py <作品のディレクトリ> <UniDic のディレクトリ> <出力先>

次のものが必要である。

- dictionary/aozora.py で取得した作品
- MeCab の Python 用ライブラリ (pip install mecab-python3)
- 国立国語研究所の旧仮名口語 UniDic
  https://clrd.ninjal.ac.jp/unidic/download_all.html

UniDic のライセンスは CC BY-NC-SA 4.0 である。このリポジトリには UniDic も、
UniDic で読みを付けた例文も含めない。
"""

import collections
import csv
import pathlib
import random
import re
import sys

import MeCab

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / 'dictionary'))
import aozora  # noqa: E402
from build_dictionary import Readings  # noqa: E402
from kana import hiragana, modernize, normalize_modern, shrink  # noqa: E402

# UniDic の素性の番号
CONJUGATION, ORIGIN, KANA, FORM = 4, 12, 20, 22
KANJI = re.compile('([㐀-鿿々〆ヶ]+)')
# 歴史的仮名遣では別の仮名になるかもしれない読み
AMBIGUOUS = re.compile('^[いえおじず]|.[わいうえおじず]')
BOUNDARY = re.compile('[、。，．「」『』（）()！？!?…―—\n　・：；\\s]+')


def read_word(surface, feature, readings):
    """形態素の (読み, 表記) を返す。確かな読みがわからなければ None。

    readings を渡すと、歴史的仮名遣の読みを返す。漢語の読みは現代仮名遣にする。
    """
    kana, form = hiragana(feature[KANA]), hiragana(feature[FORM])
    if not KANJI.search(surface):
        surface = shrink(surface, form)
        return hiragana(surface), surface
    parts = [p for p in KANJI.split(surface) if p]

    def part_pattern(p):
        if KANJI.fullmatch(p):
            return '(.+?)'
        p = hiragana(p)
        return f"(?:{re.escape(p)}|{re.escape(modernize('ん' + p)[1:])})"

    pattern = ''.join(map(part_pattern, parts))
    match = re.fullmatch(pattern, kana) or re.fullmatch(pattern, form)
    if not match:
        return None
    keys = iter(match.groups())
    key = value = ''
    for p in parts:
        if not KANJI.fullmatch(p):
            if surface.endswith(p) and p.endswith('つ') and form.endswith('っ'):
                p = p[:-1] + 'っ'
            key += hiragana(p)
            value += p
            continue
        k = next(keys)
        if readings and feature[ORIGIN] != '漢':
            found = (readings.table.get((p, normalize_modern(modernize(k))))
                     or readings.table.get((p, normalize_modern(k))))
            if found:
                best, n = found.most_common(1)[0]
                if n < sum(found.values()) * 0.6:
                    return None
                k = best
            elif AMBIGUOUS.search(k):
                return None
        elif len(parts) == 1 and re.fullmatch(pattern, form):
            k = form
        key += k
        value += p
    return key, value


def read_clause(tagger, clause, readings):
    key = value = ''
    node = tagger.parseToNode(clause)
    while node:
        if node.surface:
            f = next(csv.reader([node.feature]))
            # 未知語、文語、固有名詞、記号を含むものは使わない
            if (len(f) <= FORM or f[CONJUGATION].startswith('文語')
                    or f[1] == '固有名詞' or f[0] == '補助記号'):
                return None
            word = read_word(node.surface, f, readings)
            if not word:
                return None
            key += word[0]
            value += word[1]
        node = node.next
    return (key, value) if re.fullmatch('[ぁ-んー]+', key) else None


def usable(clause):
    return (5 <= len(clause) <= 22 and re.search('[ぁ-ん]', clause)
            and re.search('[㐀-鿿]', clause)
            and not re.search('[〓A-Za-z0-9０-９Ａ-ｚ／＼ゝゞァ-ヶ]', clause))


def make(tagger, texts, readings, size, per_work):
    rng = random.Random(1)
    texts = rng.sample(texts, len(texts))
    per_author = collections.Counter()
    result = []
    for author, _, text in texts:
        clauses = [c for c in BOUNDARY.split(text) if usable(c)]
        rng.shuffle(clauses)
        n = 0
        for clause in clauses:
            if n >= per_work or per_author[author] >= per_work * 3:
                break
            pair = read_clause(tagger, clause, readings)
            if pair:
                result.append(pair)
                n += 1
                per_author[author] += 1
        if len(result) >= size:
            break
    return result[:size]


def main(works, unidic, output):
    # mecab-python3 は設定ファイルの指定が必要なので、空のファイルを指定する
    rc = pathlib.Path(output) / 'mecabrc'
    rc.parent.mkdir(parents=True, exist_ok=True)
    rc.touch()
    tagger = MeCab.Tagger(f'-r "{rc}" -d "{unidic}"')
    ruby, texts = aozora.load(works)
    # 例文の読みは正しさを優先し、評価用の作品も含むすべてのふりがなから決める
    readings = Readings(ruby['辞書'] + ruby['調整'] + ruby['評価'])
    for name, kind, r, size, per_work in (
            ('historical_dev', '調整', readings, 1000, 20),
            ('historical_test', '評価', readings, 1000, 20),
            ('modern', '新仮名', None, 3000, 30)):
        with open(rc.parent / f'{name}.tsv', 'w', encoding='utf-8', newline='\n') as f:
            f.write('読み\t正しい変換結果\n')
            for key, value in make(tagger, texts[kind], r, size, per_work):
                f.write(f'{key}\t{value}\n')


if __name__ == '__main__':
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
