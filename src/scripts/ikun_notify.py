"""
IKUN 语音提示脚本
在任务完成时播放自定义音频文件（蔡徐坤——你干嘛）。
使用 Windows MCI API（winmm.dll）—— 比 WMPlayer COM 可靠，无依赖。
"""

import ctypes
import sys
import os

AUDIO_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "ikun_voice.mp3")
ALIAS = "ikun_notify_sfx"

winmm = ctypes.windll.winmm


def play_sound(filepath: str | None = None, block: bool = True) -> bool:
    """播放音频文件。block=True 等待播放完成（确保进程存活期间有声音）"""
    if filepath is None:
        filepath = AUDIO_FILE
    filepath = os.path.abspath(filepath)

    if not os.path.exists(filepath):
        print(f"音频文件不存在: {filepath}", file=sys.stderr)
        return False

    # 清理可能残留的会话
    winmm.mciSendStringW(f"close {ALIAS}", None, 0, None)

    # 打开并播放
    if winmm.mciSendStringW(f'open "{filepath}" type mpegvideo alias {ALIAS}', None, 0, None) != 0:
        print("MCI 打开失败", file=sys.stderr)
        return False

    cmd = f"play {ALIAS} wait" if block else f"play {ALIAS}"
    ok = winmm.mciSendStringW(cmd, None, 0, None) == 0
    winmm.mciSendStringW(f"close {ALIAS}", None, 0, None)
    return ok


def main():
    filepath = sys.argv[1] if len(sys.argv) > 1 else None
    if not play_sound(filepath):
        sys.exit(1)


if __name__ == "__main__":
    main()
