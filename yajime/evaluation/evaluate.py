#!/usr/bin/env python3
"""変換の精度を測る。

使い方: evaluate.py <converter_main> <mozc.data> <例文のファイル>...

例文のファイルは、読みと正しい変換結果をタブで区切ったもの。先頭の 1 行は見出し。
文節ごとの第 1 候補をつないだものを変換結果とみなし、正しい変換結果と完全に
一致した割合と、文字単位の一致率を表示する。

--errors を付けると、一致しなかった例文も表示する。
"""

import argparse
import subprocess
import sys
import tempfile


def convert(converter, data, keys):
    """読みのリストを変換し、第 1 候補のリストを返す。"""
    with tempfile.TemporaryDirectory() as profile:  # 学習の影響を受けないようにする
        result = subprocess.run(
            [converter, f'--engine_data_path={data}', f'--user_profile_dir={profile}',
             '--max_candidates_to_show=1'],
            input=''.join(f'start {key}\nreset\n' for key in keys),
            capture_output=True, text=True, encoding='utf-8')
    outputs = []
    for line in result.stdout.splitlines():
        if 'Segment 0/' in line:
            outputs.append('')
        elif line.startswith('  0/'):
            outputs[-1] += line.strip().split(' ', 1)[1]
    if len(outputs) != len(keys):
        sys.exit(f'変換に失敗しました。\n{result.stderr[-2000:]}')
    return outputs


def common_length(a, b):
    """最長共通部分列の長さ。"""
    previous = [0] * (len(b) + 1)
    for x in a:
        current = [0]
        for j, y in enumerate(b):
            current.append(previous[j] + 1 if x == y else max(previous[j + 1], current[j]))
        previous = current
    return previous[-1]


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('converter')
    parser.add_argument('data')
    parser.add_argument('sentences', nargs='+')
    parser.add_argument('--errors', action='store_true')
    args = parser.parse_args()
    for path in args.sentences:
        with open(path, encoding='utf-8') as f:
            rows = [line.rstrip('\n').split('\t')[:2] for line in f][1:]
        outputs = convert(args.converter, args.data, [r[0] for r in rows])
        pairs = [(key, expected, o) for (key, expected), o in zip(rows, outputs)]
        exact = sum(e == o for _, e, o in pairs) / len(pairs)
        total = sum(len(e) + len(o) for _, e, o in pairs)
        characters = 2 * sum(common_length(e, o) for _, e, o in pairs) / total
        print(f'{path}: {len(pairs)} 件  完全一致 {exact:.1%}  文字単位 {characters:.1%}')
        if args.errors:
            for key, expected, o in pairs:
                if expected != o:
                    print(f'  {key}\n    正: {expected}\n    誤: {o}')


if __name__ == '__main__':
    main()
