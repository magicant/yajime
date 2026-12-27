#!/usr/bin/env python3
"""ビルドするインストーラーのバージョン番号を決める。

番号は「年.月.通し番号」の形にする (例: 26.12.3)。Windows のインストーラーは、
番号が同じか古いファイルを置き換へないので、ビルドするたびに番号を増やす必要が
ある。Mozc の環境変数 MOZC_VERSION を使はないのは、値を変へるたびに Bazel が
すべてのファイルをコンパイルし直すためである。

使ひ方: python3 yajime/set_version.py 通し番号
"""

import datetime
import pathlib
import re
import sys

VERSION_FILE = pathlib.Path(__file__).parents[1] / 'src' / 'version.bzl'
JST = datetime.timezone(datetime.timedelta(hours=9))
# インストーラーのバージョン番号の 3 番目は 16 ビットに収まる必要がある。
MAX_BUILD = 65535


def main():
    number = int(sys.argv[1])
    if not 0 < number <= MAX_BUILD:
        sys.exit(f'通し番号が範囲外です: {number}')
    today = datetime.datetime.now(JST)
    values = {'MAJOR': today.year % 100, 'MINOR': today.month, 'BUILD': number}

    text = VERSION_FILE.read_text(encoding='utf-8')
    for name, value in values.items():
        text, count = re.subn(
            rf'^{name} = \w+', f'{name} = {value}', text, flags=re.MULTILINE)
        if count != 1:
            sys.exit(f'{VERSION_FILE} の {name} を書き換へられません')
    VERSION_FILE.write_text(text, encoding='utf-8')
    print('.'.join(str(value) for value in values.values()))


if __name__ == '__main__':
    main()
