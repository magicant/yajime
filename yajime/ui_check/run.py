#!/usr/bin/env python3
"""インストール済みの Yajime を実際に操作して確かめ、画面を撮影する。

使ひ方: python run.py 出力先のディレクトリ [確認手順]...

確認手順は、checks/ にあるファイルの名前から .py を除いたもの。省略すると、
すべてを実行する。一つでも失敗すると、終了コードは 1 になる。
"""

import importlib
import pathlib
import sys
import traceback

import desktop

CHECKS_DIR = pathlib.Path(__file__).parent / 'checks'


def run(name, output):
    """確認手順を一つ実行し、成功したかどうかを返す。"""
    print(f'== {name}', flush=True)
    directory = output / name
    directory.mkdir(parents=True)
    screen = desktop.Desktop(directory)
    try:
        importlib.import_module(f'checks.{name}').check(screen)
        print('成功')
        return True
    except Exception:  # 残りの確認手順も実行するため、すべての例外を受け止める
        traceback.print_exc(file=sys.stdout)
        try:
            screen.screenshot('failure')
        except Exception:  # 撮影できなくても、残りの確認手順は実行する
            traceback.print_exc(file=sys.stdout)
        return False
    finally:
        screen.close_all()


def main():
    available = sorted(path.stem for path in CHECKS_DIR.glob('*.py'))
    output = pathlib.Path(sys.argv[1])
    names = ' '.join(sys.argv[2:]).split() or available
    unknown = set(names) - set(available)
    if unknown:
        sys.exit(f'確認手順がありません: {" ".join(sorted(unknown))}')

    failed = [name for name in dict.fromkeys(names) if not run(name, output)]
    if failed:
        sys.exit(f'失敗: {" ".join(failed)}')


if __name__ == '__main__':
    main()
