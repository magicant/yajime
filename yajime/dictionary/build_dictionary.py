#!/usr/bin/env python3
"""Mozc の辞書と青空文庫の用例から、歴史的仮名遣の辞書を作る。

使い方: build_dictionary.py <青空文庫の作品を保存したディレクトリ>

作品は先に aozora.py で取得しておく。結果は
src/data/dictionary_oss/dictionary_hist.txt に書き込む。

どの項目も、Mozc にある現代仮名遣の項目から品詞番号とコストを引き継ぎ、読みと
表記だけを歴史的仮名遣に直したものである。直し方には次の三つがある。

1. 活用の規則 (add_by_rules)。「思う」の「う」を「ふ」に直すなど。
2. 語の表 (words.tsv)。
3. 青空文庫のふりがなと用例 (add_by_corpus)。
"""

import collections
import csv
import itertools
import pathlib
import re
import sys

import aozora
from kana import KANJI, enlarge, modernize, normalize_modern

HERE = pathlib.Path(__file__).parent
MOZC = HERE.parents[1] / 'src/data/dictionary_oss'
OUTPUT = MOZC / 'dictionary_hist.txt'

# 辞書の 1 項目。lid と rid は左右の品詞番号、value は表記。
Entry = collections.namedtuple('Entry', 'key lid rid cost value')


def read_mozc():
    with open(MOZC / 'id.def', encoding='utf-8') as f:
        pos = dict(line.rstrip('\n').split(' ', 1) for line in f)
    entries = []
    for path in sorted(MOZC.glob('dictionary0[0-9].txt')):
        with open(path, encoding='utf-8') as f:
            for line in f:
                key, lid, rid, cost, value = line.rstrip('\n').split('\t')[:5]
                entries.append(Entry(key, lid, rid, int(cost), value))
    return entries, pos


class Dictionary:
    """歴史的仮名遣の項目の集まり。同じ項目が重なったら、小さいコストを残す。"""

    def __init__(self):
        self.costs = {}

    def add(self, source, key, value):
        if (key, value) == (source.key, source.value):
            return
        k = (key, source.lid, source.rid, value)
        self.costs[k] = min(source.cost, self.costs.get(k, source.cost))


# ---------------------------------------------------------------------------
# 1. 活用の規則と語の表

# 五段・ワ行の活用語尾を、四段・ハ行の活用語尾に直す規則
HA_ENDINGS = [
    ('未然ウ接続', 'おう', 'はう'), ('未然ウ接続', 'お', 'は'), ('未然形', 'わ', 'は'),
    ('連用形', 'い', 'ひ'), ('基本形', 'う', 'ふ'), ('仮定形', 'え', 'へ'), ('命令', 'え', 'へ')]
# 語幹の仮名遣も変わる五段・ワ行の動詞
HA_STEMS = {'にお': 'にほ', 'おお': 'おほ', 'よそお': 'よそほ', 'うるお': 'うるほ'}
O_TO_A = dict(zip('おこごそぞとどのほぼぽもよろ', 'あかがさざただなはばぱまやら'))
AUXILIARIES = {
    'だろ': 'だら', 'だろう': 'だらう', 'でしょ': 'でせ', 'でしょう': 'でせう',
    'ましょ': 'ませ', 'ましょう': 'ませう', 'たろ': 'たら', 'たろう': 'たらう'}
PARTICLES = {'ずつ': 'づつ', 'じゃ': 'ぢゃ', 'じゃあ': 'ぢゃあ', 'じゃん': 'ぢゃん', 'ほう': 'はう'}


def convert_ha_stem(stem):
    """五段・ワ行の動詞の語幹を直す。仮名遣が変わるかもしれない語幹には None を返す。"""
    if stem in HA_STEMS:
        return HA_STEMS[stem]
    return None if re.search('.[あいうえおわ]', stem) else stem


def has_inner_kana(value):
    """「言い合う」のように、漢字の間に仮名があるかどうか。"""
    return bool(re.search('[ぁ-ん][^ぁ-ん]', value)) and bool(re.search('[^ぁ-ん]', value))


def convert_ha(entry, old, new):
    """五段・ワ行の活用語尾 old を new に直した (読み, 表記) を返す。"""
    if not (entry.key.endswith(old) and entry.value.endswith(old)):
        return None
    if has_inner_kana(entry.value):
        return None
    stem = entry.key[:-len(old)]
    new_stem = convert_ha_stem(stem)
    if new_stem is None:
        return None
    key = new_stem + new
    return key, key if entry.value == entry.key else entry.value[:-len(old)] + new


def read_words():
    exact, prefix = {}, collections.defaultdict(list)
    with open(HERE / 'words.tsv', encoding='utf-8') as f:
        rows = csv.reader(f, delimiter='\t')
        next(rows)
        for kind, key, value, new_key, new_value in rows:
            if kind == '完全':
                exact[(key, value)] = (new_key, new_value)
            else:
                prefix[key].append((value, new_key, new_value))
    return exact, prefix


def add_by_rules(entries, pos, out):
    # 五段・ワ行の動詞 (思う → 思ふ)
    nouns, stems = set(), set()
    for e in entries:
        p = pos[e.lid]
        if '五段・ワ行' not in p:
            continue
        form = p.split(',')[5]
        for name, old, new in HA_ENDINGS:
            converted = convert_ha(e, old, new) if name in form else None
            if converted:
                out.add(e, *converted)
                if name == '連用形':
                    nouns.add((e.key, e.value))
                if name == '基本形':
                    stems.add((e.key[:-1], e.value[:-1]))
                break

    exact, prefix = read_words()
    for e in entries:
        p = pos[e.lid]
        # 連用形から転じた名詞 (思い → 思ひ)
        if p.startswith('名詞') and '固有' not in p and (e.key, e.value) in nouns:
            out.add(e, *convert_ha(e, 'い', 'ひ'))
        # 可能動詞 (思える → 思へる)
        if '一段' in p and 'え' in e.key:
            i, j = e.key.rfind('え'), e.value.rfind('え')
            if j > 0 and (e.key[:i], e.value[:j]) in stems:
                stem = convert_ha_stem(e.key[:i])
                if stem:
                    value_stem = stem if e.value[:j] == e.key[:i] else e.value[:j]
                    out.add(e, stem + 'へ' + e.key[i + 1:], value_stem + 'へ' + e.value[j + 1:])
        # 意志・推量の「う」に続く形 (行こう → 行かう)
        if '未然ウ接続' in p and not re.search('五段・ワ行|一段|サ変|カ変', p):
            u = 'う' if e.key.endswith('う') and e.value.endswith('う') else ''
            key, value = (e.key[:-1], e.value[:-1]) if u else (e.key, e.value)
            if key and value and key[-1] == value[-1] and key[-1] in O_TO_A:
                a = O_TO_A[key[-1]] + u
                out.add(e, key[:-1] + a, value[:-1] + a)
        # 助動詞など
        if e.key == e.value and p.startswith('助動詞') and e.key in AUXILIARIES:
            out.add(e, AUXILIARIES[e.key], AUXILIARIES[e.key])
        if (e.key in ('よう', 'ようだ', 'ような', 'ように') and '名詞' in p
                and (e.value == e.key or e.value[0] == '様')):
            key = 'や' + e.key[1:]
            out.add(e, key, key if e.value == e.key else e.value)
        if (e.key == e.value and e.key in ('そう', 'こう')
                and not p.startswith('動詞') and '固有' not in p):
            key = {'そう': 'さう', 'こう': 'かう'}[e.key]
            out.add(e, key, key)
        if (e.key == e.value and e.key in PARTICLES
                and not p.startswith('動詞') and '固有' not in p):
            out.add(e, PARTICLES[e.key], PARTICLES[e.key])
        if e.key == 'ほう' and e.value == '方' and '固有' not in p:
            out.add(e, 'はう', '方')
        # 居る (いる → ゐる、おる → をる)
        if ('一段' in p and '動詞' in p and e.key[0] == 'い' and e.value[0] in 'い居'
                and e.key[1:] in ('', 'る', 'れ', 'ろ', 'よ')
                and (p.endswith('いる') or e.value[0] == '居' or '非自立' in p)):
            out.add(e, 'ゐ' + e.key[1:], ('ゐ' if e.value[0] == 'い' else '居') + e.value[1:])
        if ('五段・ラ行' in p and p.startswith('動詞,非自立')
                and re.fullmatch('お[りるれろらっ]', e.key)
                and (e.value == e.key or e.value[0] == '居')):
            out.add(e, 'を' + e.key[1:], ('を' if e.value == e.key else '居') + e.value[1:])
        # 語の表
        if (e.key, e.value) in exact and '固有' not in p:
            out.add(e, *exact[(e.key, e.value)])
        if p.startswith(('動詞', '形容詞', '名詞,サ変', '名詞,一般')) and '五段・ワ行' not in p:
            for n in range(1, min(6, len(e.key)) + 1):
                for value, new_key, new_value in prefix.get(e.key[:n], ()):
                    rest = e.key[n:]
                    if e.value == value + rest and not has_inner_kana(e.value):
                        out.add(e, new_key + rest, new_value + rest)


# ---------------------------------------------------------------------------
# 2. 青空文庫のふりがなと用例

# 大書きのふりがなで拗音を表すとみなす仮名の並び
YOON = [a + b for a, b in (
    ('し', 'よ'), ('し', 'や'), ('し', 'ゆ'), ('ち', 'よ'), ('ち', 'や'), ('ち', 'ゆ'),
    ('き', 'よ'), ('き', 'や'), ('り', 'よ'), ('じ', 'よ'), ('じ', 'や'), ('じ', 'ゆ'),
    ('ひ', 'よ'), ('に', 'よ'))]


class Readings:
    """ふりがなから作った、漢字の歴史的仮名遣の読みの表。"""

    def __init__(self, ruby):
        self.table = collections.defaultdict(collections.Counter)
        for (kanji, key), n in ruby.items():
            self._add(kanji, key, n)
            # 古い作品のふりがなは促音・拗音も大書きなので、小書きの読みも加える。
            for yoon in YOON:
                if yoon in key:
                    small = yoon[0] + yoon[1].translate(str.maketrans('やゆよ', 'ゃゅょ'))
                    self._add(kanji, key.replace(yoon, small), n * 0.5)
            if 'つ' in key[1:-1]:
                i = key.index('つ', 1)
                if key[i + 1] in 'かきくけこさしすせそたちつてとぱぴぷぺぽ':
                    self._add(kanji, key[:i] + 'っ' + key[i + 1:], n * 0.5)

    def _add(self, kanji, key, n):
        self.table[(kanji, normalize_modern(modernize(key)))][key] += n

    def _get(self, kanji, modern):
        return self.table.get((kanji, normalize_modern(modern)))

    def find(self, kanji, modern):
        """現代仮名遣の読み modern に当たる歴史的仮名遣の読み。根拠がなければ None。"""
        small = re.search('[っゃゅょ]', modern)
        found = self._get(kanji, modern)
        if found:
            if small:  # 小書きの仮名を含む読みは、小書きの候補からだけ選ぶ
                found = {k: n for k, n in found.items() if re.search('[っゃゅょ]', k)}
                if not found:
                    return None
            best, total = max(found, key=found.get), sum(found.values())
            if found[best] >= total * 0.5 and (total >= 2 or len(kanji) > 1):
                return best
        # 漢字 2 字の語は、1 字ずつの読みをつなげてみる
        if len(kanji) == 2 and not small:
            for i in range(1, len(modern)):
                a, b = self._get(kanji[0], modern[:i]), self._get(kanji[1], modern[i:])
                if a and b and sum(a.values()) >= 3 and sum(b.values()) >= 3:
                    x, y = max(a, key=a.get), max(b, key=b.get)
                    if ((modernize(x) != x or modernize(y) != y)
                            and not x.endswith('う') and not y.endswith('う')):
                        return x + y
        return None


# 現代仮名遣の仮名に対応し得る歴史的仮名遣の仮名 (先頭以外、先頭)
INNER = {'わ': 'わは', 'い': 'いひゐ', 'う': 'うふ', 'え': 'えへゑ', 'お': 'おほを',
         'じ': 'じぢ', 'ず': 'ずづ'}
INITIAL = {'い': 'いゐ', 'え': 'えゑ', 'お': 'おを', 'じ': 'じぢ', 'ず': 'ずづ'}
LONG_O = dict(zip('おこごそぞとどのほぼもよろ', 'あかがさざただなはばまやら'))
LONG_YO = {'しょ': ['せ', 'しゃ'], 'ちょ': ['て', 'ちゃ'], 'きょ': ['け', 'きゃ'],
           'じょ': ['ぜ', 'じゃ', 'ぢゃ'], 'りょ': ['れ', 'りゃ'], 'ひょ': ['へ', 'ひゃ'],
           'よ': ['え', 'や'], 'しゅ': ['し'], 'じゅ': ['じ'], 'ゆ': ['い']}
MAX_VARIANTS = 600


def spellings(s, initial):
    """現代仮名遣の仮名の列 s に対応し得る、歴史的仮名遣の列をすべて挙げる。"""
    choices = []
    i = 0
    while i < len(s):
        for n in (2, 1):  # 長音 (「しょう」「こう」など)
            c = s[i:i + n]
            if len(c) < n or s[i + n:i + n + 1] != 'う':
                continue
            if c in LONG_YO:
                options = [x + 'う' for x in LONG_YO[c]]
            elif c in LONG_O:
                options = [LONG_O[c] + 'う', LONG_O[c] + 'ふ', c + 'ふ', c + 'ほ']
                if c == 'お':
                    options.append('はう')
            else:
                continue
            choices.append([c + 'う', c + 'ふ'] + options)
            i += n + 1
            break
        else:
            choices.append(list((INITIAL if initial and i == 0 else INNER).get(s[i], s[i])))
            i += 1
        if len(choices) > 12:
            return []
    total = 1
    for c in choices:
        total *= len(c)
    return [''.join(x) for x in itertools.product(*choices)] if total <= MAX_VARIANTS else []


def count_strings(text, strings):
    """text に現れる strings の各文字列の回数を数える。長さは 10 文字まで。"""
    by_length = collections.defaultdict(set)
    for s in strings:
        by_length[len(s)].add(s)
    counts = collections.Counter()
    for n, group in by_length.items():
        if n <= 10:
            windows = (text[i:i + n] for i in range(len(text) - n + 1))
            counts.update(w for w in windows if w in group)
    return counts


def add_by_corpus(entries, pos, ruby, text, out):
    readings = Readings(ruby)
    ambiguous = re.compile('^[いえお]|[じずう]|.[わいえお]')
    splitter = re.compile(f'([{KANJI}]+)')

    # 表記を漢字と仮名の部分に分け、仮名の部分のあり得る仮名遣を挙げる
    work, strings = [], set()
    for e in entries:
        if ('固有名詞' in pos[e.lid] or not ambiguous.search(e.key)
                or not re.fullmatch(f'[{KANJI}ぁ-ん]+', e.value)):
            continue
        parts = [p for p in splitter.split(e.value) if p]
        if len(parts) > 5:
            continue
        is_kanji = [bool(splitter.fullmatch(p)) for p in parts]
        m = re.fullmatch(''.join('(.+?)' if k else f'({re.escape(p)})'
                                 for p, k in zip(parts, is_kanji)), e.key)
        if not m:
            continue
        candidates = []
        if not all(is_kanji):
            options = [[p] if k else spellings(p, i == 0)
                       for i, (p, k) in enumerate(zip(parts, is_kanji))]
            total = 1
            for o in options:
                total *= len(o)
            # 仮名だけの短い語は、別の語の一部と区別できないので扱わない
            if not 0 < total <= MAX_VARIANTS or (len(parts) == 1 and len(e.value) < 3):
                continue
            candidates = list(itertools.product(*options))
            strings.update(enlarge(''.join(c)) for c in candidates)
        work.append((e, parts, is_kanji, m.groups(), candidates))

    counts = count_strings(text, strings)
    for e, parts, is_kanji, keys, candidates in work:
        best = parts
        if candidates:
            scores = [counts[enlarge(''.join(c))] for c in candidates]
            top = max(scores)
            candidate = candidates[scores.index(top)]
            enough = top >= (2 if len(parts) > 1 else 5) and top >= sum(scores) * 0.6
            if enough and top > counts[enlarge(e.value)] * 1.5:
                best = candidate
        key = ''.join((readings.find(p, k) or k) if kanji else b
                      for p, k, b, kanji in zip(parts, keys, best, is_kanji))
        out.add(e, key, ''.join(best))


# ---------------------------------------------------------------------------
# 3. 語の優先度

def adjust_cost(key, cost):
    """助詞と紛れやすい語のコストを上げ、現代仮名遣の文に現れにくくする。"""
    # 「には」「かは」「いへ」など、助詞の「は」「へ」と同じ仮名を含む短い語
    if len(key) <= 3 and re.search('.[はへ]', key):
        cost += 1000 if len(key) == 2 or key[-1] in 'はへ' else 500
    # 「をかす」など、助詞の「を」と同じ仮名で始まる語。よく使う語は除く
    if (key[0] == 'を' and key != 'を'
            and not re.match('をんな|をとこ|をぢ|をば|をり|をる|をれ|をら|をさな', key)):
        cost += 2000
    return cost


def main(directory):
    entries, pos = read_mozc()
    ruby, texts = aozora.load(directory)
    out = Dictionary()
    add_by_rules(entries, pos, out)
    text = '\n'.join(t[2] for t in texts['辞書'])
    add_by_corpus(entries, pos, ruby['辞書'], text, out)

    existing = {(e.key, e.lid, e.rid, e.value) for e in entries}
    rows = sorted((k, c) for k, c in out.costs.items() if k not in existing)
    with open(OUTPUT, 'w', encoding='utf-8', newline='\n') as f:
        for (key, lid, rid, value), cost in rows:
            f.write(f'{key}\t{lid}\t{rid}\t{adjust_cost(key, cost)}\t{value}\n')
    print(f'{len(rows)} 項目を {OUTPUT} に書き込みました。')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
