#!/usr/bin/env python3
"""青空文庫の作品を取得し、本文とふりがなを取り出す。

使い方: aozora.py <保存先のディレクトリ>

works.tsv に載っている作品を取得する。すべて著作権の保護期間が満了している。
"""

import collections
import concurrent.futures
import csv
import pathlib
import random
import re
import sys
import time
import urllib.request
import zipfile

WORKS = pathlib.Path(__file__).with_name('works.tsv')


def works():
    with open(WORKS, encoding='utf-8') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


def _path(directory, work):
    return pathlib.Path(directory) / f"{work['作品ID']}.zip"


def fetch(directory):
    pathlib.Path(directory).mkdir(parents=True, exist_ok=True)

    def get(work):
        path = _path(directory, work)
        if not path.exists():
            data = urllib.request.urlopen(work['URL'], timeout=30).read()
            path.write_bytes(data)
            time.sleep(0.1)

    # 青空文庫に負荷をかけないように、同時接続数を抑える。
    with concurrent.futures.ThreadPoolExecutor(4) as executor:
        list(executor.map(get, works()))


def _split_authors(rows):
    """旧仮名の作品を、著者ごとに「評価」「調整」「辞書」の三つに分ける。

    同じ著者の文章が辞書の作成と評価の両方に使われないようにするため。
    """
    authors = sorted({w['著者'] for w in rows if w['区分'] == '旧仮名'})
    random.Random(7).shuffle(authors)
    n = len(authors)
    return set(authors[:n // 6]), set(authors[n // 6:n // 3])


def load(directory):
    """{区分: ふりがなの Counter} と {区分: [(著者, 作品名, 本文)]} を返す。

    区分は、辞書・調整・評価 (以上は旧仮名) と新仮名の四つ。ふりがなは、
    (漢字, 読み) ごとの出現回数を数えたもの。
    """
    rows = works()
    test, dev = _split_authors(rows)
    ruby = collections.defaultdict(collections.Counter)
    texts = collections.defaultdict(list)
    for w in rows:
        with zipfile.ZipFile(_path(directory, w)) as z:
            name = next(n for n in z.namelist() if n.lower().endswith('.txt'))
            s = z.read(name).decode('cp932', 'replace').replace('\r\n', '\n')
        parts = re.split(r'-{30,}\n', s)  # 冒頭の記号の説明を除く
        if len(parts) >= 3:
            s = parts[2]
        s = re.split(r'\n底本[：:]', s)[0]
        s = re.sub(r'※?［＃[^］]*］', lambda m: '〓' if m[0][0] == '※' else '', s)
        author = w['著者']
        kind = ('新仮名' if w['区分'] == '新仮名' else
                '評価' if author in test else '調整' if author in dev else '辞書')
        pattern = r'(?:｜([^《｜\n]+)|([㐀-鿿豈-﫿々〆ヶ]+))《([ぁ-ん]+)》'
        for m in re.finditer(pattern, s):
            ruby[kind][(m[1] or m[2], m[3])] += 1
        texts[kind].append((author, w['作品名'], re.sub(r'《[^》]*》|｜', '', s)))
    return ruby, texts


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    fetch(sys.argv[1])
