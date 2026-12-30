"""メモ帳で文を入力し、読みと同じ仮名遣に変換されることを確かめる。"""

import win32con

from desktop import CheckError, VK_IME_ON, press, type_keys, wait_until, window_text

SENTENCES = [
    ('historical', 'watashihasauomofu', '私はさう思ふ'),
    ('modern', 'watashihasouomou', '私はそう思う'),
]


def check(desktop):
    edit = desktop.open_notepad()
    press(VK_IME_ON)
    desktop.screenshot('ime-on')

    expected = ''
    for name, keys, converted in SENTENCES:
        type_keys(keys)
        desktop.screenshot(f'{name}-typed')
        press(win32con.VK_SPACE)
        desktop.screenshot(f'{name}-converted')
        press(win32con.VK_SPACE)
        desktop.screenshot(f'{name}-candidates')
        press(win32con.VK_ESCAPE)  # 変換前の状態に戻し、第 1 候補で確定し直す
        press(win32con.VK_SPACE)
        press(win32con.VK_RETURN)
        expected += converted
        try:
            wait_until(lambda: window_text(edit) == expected, '変換結果が入力されません')
        except CheckError:
            raise CheckError(
                f'期待した文: {expected}、入力された文: {window_text(edit)}') from None
