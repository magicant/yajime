"""Windows の画面を操作し、撮影するための部品。確認手順 (checks/) から使ふ。"""

import ctypes
import pathlib
import subprocess
import time

from PIL import ImageGrab
import win32api
import win32con
import win32gui
import win32process

INSTALL_DIR = pathlib.Path(r'C:\Program Files (x86)\Yajime')

# pywin32 に定義のない仮想キーコード。
VK_IME_ON = 0x16
VK_IME_OFF = 0x1A

WM_GETTEXT = 0x000D
SMTO_ABORTIFHUNG = 0x0002


class CheckError(Exception):
    """画面が期待どほりにならなかった。"""


def wait_until(condition, message, timeout=20):
    """condition() が真になるまで待ち、その値を返す。"""
    deadline = time.monotonic() + timeout
    while True:
        value = condition()
        if value:
            return value
        if time.monotonic() > deadline:
            raise CheckError(f'{timeout} 秒待っても{message}')
        time.sleep(0.2)


def press(*keys):
    """キーを順に押し、逆の順に離す。一つなら単独の、二つ以上なら同時の打鍵になる。"""
    for key in keys:
        win32api.keybd_event(key, win32api.MapVirtualKey(key, 0), 0, 0)
    for key in reversed(keys):
        win32api.keybd_event(
            key, win32api.MapVirtualKey(key, 0), win32con.KEYEVENTF_KEYUP, 0)
    time.sleep(0.05)


def type_keys(text):
    """英小文字、数字、スペースを、キーボードから打つやうに入力する。"""
    for char in text:
        press(ord(char.upper()))


def windows_of(process_id):
    """プロセスが表示してゐるウィンドウの一覧を返す。"""
    windows = []

    def add(window, _):
        _, owner = win32process.GetWindowThreadProcessId(window)
        if (owner == process_id and win32gui.IsWindowVisible(window)
                and win32gui.GetWindowText(window)):
            windows.append(window)

    win32gui.EnumWindows(add, None)
    return windows


def window_text(window):
    """ほかのプロセスの入力欄の内容を返す。"""
    buffer = ctypes.create_unicode_buffer(4096)
    result = ctypes.c_size_t()
    if not ctypes.windll.user32.SendMessageTimeoutW(
            ctypes.c_void_p(window), WM_GETTEXT, ctypes.c_size_t(len(buffer)),
            buffer, SMTO_ABORTIFHUNG, 5000, ctypes.byref(result)):
        raise CheckError('入力欄の内容を読み取れません')
    return buffer.value


def activate(window):
    """ウィンドウのタイトルバーをクリックし、前面に出す。"""
    left, top, right, _ = win32gui.GetWindowRect(window)
    win32api.SetCursorPos(((left + right) // 2, top + 15))
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0)
    wait_until(lambda: win32gui.GetForegroundWindow() == window,
               'ウィンドウが前面に出ません')


def find_child(window, class_name):
    """直下にある、指定したクラスのウィンドウを返す。なければ 0 を返す。"""
    try:
        return win32gui.FindWindowEx(window, 0, class_name, None)
    except win32gui.error:
        return 0


class Desktop:
    """一つの確認手順が使ふ画面。撮影した画像は output に保存する。"""

    def __init__(self, output):
        self._output = output
        self._processes = []
        self._count = 0

    def screenshot(self, name, window=None):
        """画面全体か、window を指定したときはその範囲だけを撮影する。"""
        time.sleep(0.5)  # 描画が終はるのを待つ
        box = win32gui.GetWindowRect(window) if window else None
        self._count += 1
        path = self._output / f'{self._count:02}-{name}.png'
        ImageGrab.grab(box).save(path)
        print(f'撮影: {path.name}')

    def open(self, *command):
        """プログラムを起動し、最初に開いたウィンドウを前面に出して返す。"""
        process = subprocess.Popen([str(part) for part in command])
        self._processes.append(process)

        def find_windows():
            if process.poll() is not None:
                raise CheckError(
                    f'ウィンドウを開かずに終了しました (終了コード {process.returncode}): {command}')
            return windows_of(process.pid)

        window = wait_until(find_windows, f'ウィンドウが開きません: {command}')[0]
        print(f'ウィンドウ: {win32gui.GetWindowText(window)}')
        # 最初の表示が終はる前にクリックしても、受け付けられないことがある。
        time.sleep(1)
        activate(window)
        return window

    def open_tool(self, mode):
        """設定画面など、mozc_tool.exe の画面を開く。"""
        window = self.open(INSTALL_DIR / 'mozc_tool.exe', f'--mode={mode}')
        if win32gui.GetWindowText(window).isascii():
            raise CheckError('画面が日本語で表示されてゐません')
        return window

    def open_notepad(self):
        """メモ帳を開いて入力できる状態にし、入力欄のウィンドウを返す。"""
        window = self.open('notepad.exe')
        return wait_until(
            lambda: find_child(window, 'Edit'), 'メモ帳の入力欄が見つかりません')

    def close_all(self):
        """起動したプログラムを終了する。"""
        for process in self._processes:
            process.kill()
            process.wait()
        self._processes.clear()
