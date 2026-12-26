"""現代仮名遣と歴史的仮名遣の変換に使う関数。"""

import re

KANJI = '㐀-鿿々ヶ'

_IU = {'い': 'ゆ', 'き': 'きゅ', 'ぎ': 'ぎゅ', 'し': 'しゅ', 'じ': 'じゅ', 'ち': 'ちゅ',
       'に': 'にゅ', 'ひ': 'ひゅ', 'び': 'びゅ', 'み': 'みゅ', 'り': 'りゅ'}
_EU = {'え': 'よ', 'け': 'きょ', 'げ': 'ぎょ', 'せ': 'しょ', 'ぜ': 'じょ', 'て': 'ちょ',
       'で': 'じょ', 'ね': 'にょ', 'へ': 'ひょ', 'べ': 'びょ', 'め': 'みょ', 'れ': 'りょ'}
_AU = dict(zip('あかがさざただなはばぱまやらわゃ', 'おこごそぞとどのほぼぽもよろおょ'))


def hiragana(s):
    """片仮名を平仮名に直す。"""
    return ''.join(chr(ord(c) - 96) if 'ァ' <= c <= 'ヶ' else c for c in s)


def modernize(s):
    """歴史的仮名遣の読みを現代仮名遣に直す。

    語の境界は判断できないので、先頭以外のハ行はすべてワ行とみなす。
    """
    s = s.replace('くわ', 'か').replace('ぐわ', 'が')
    s = s[:1] + s[1:].translate(str.maketrans('はひふへほ', 'わいうえお'))
    s = s.translate(str.maketrans('ゐゑぢづ', 'いえじず'))
    s = re.sub('([きぎしじちにひびみりい])う', lambda m: _IU[m[1]] + 'う', s)
    s = re.sub('([けげせぜてでねべめれえ])う', lambda m: _EU[m[1]] + 'う', s)
    s = re.sub('([あかがさざただなはばぱまやらわゃ])う', lambda m: _AU[m[1]] + 'う', s)
    return s.replace('を', 'お')


def normalize_modern(s):
    """現代仮名遣にも残る「ぢ・づ・を」を「じ・ず・お」にそろえる。比較に使う。"""
    return s.translate(str.maketrans('ぢづを', 'じずお'))


def enlarge(s):
    """小書きの仮名を大書きに直す。"""
    return s.translate(str.maketrans('っゃゅょぁぃぅぇぉ', 'つやゆよあいうえお'))


def shrink(kana, modern):
    """現代語形で小書きになっている促音・拗音を、大書きから小書きに直す。"""
    if len(kana) != len(modern):
        return kana
    small = {'つ': 'っ', 'や': 'ゃ', 'ゆ': 'ゅ', 'よ': 'ょ'}
    return ''.join(small[a] if small.get(a) == b else a for a, b in zip(kana, modern))
