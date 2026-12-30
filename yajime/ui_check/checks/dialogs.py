"""設定画面のすべてのタブと、辞書ツール、単語登録、バージョン情報の画面を撮影する。"""

import win32con

from desktop import press

CONFIG_TABS = 6


def check(desktop):
    window = desktop.open_tool('config_dialog')
    for number in range(1, CONFIG_TABS + 1):
        desktop.screenshot(f'config-tab{number}', window)
        press(win32con.VK_CONTROL, win32con.VK_TAB)
    desktop.close_all()

    for mode in ('dictionary_tool', 'word_register_dialog', 'about_dialog'):
        window = desktop.open_tool(mode)
        desktop.screenshot(mode, window)
        desktop.close_all()
