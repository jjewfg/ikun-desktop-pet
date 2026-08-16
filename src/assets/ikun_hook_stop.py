"""
ZCode Stop Hook 入口脚本
每次模型回复结束时被 ZCode 原生调用（无需模型记忆）。
立即分离一个后台进程播放音效，hook 本身秒退不阻塞会话。
"""

import subprocess
import sys
import os

DETACHED_PROCESS = 0x00000008
CREATE_NO_WINDOW = 0x08000000

NOTIFY_SCRIPT = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "ikun_notify.py"
)


def main():
    if not os.path.exists(NOTIFY_SCRIPT):
        sys.exit(1)
    # 分离进程播放：hook 立即返回，音效后台播放
    subprocess.Popen(
        [sys.executable, NOTIFY_SCRIPT],
        creationflags=DETACHED_PROCESS | CREATE_NO_WINDOW,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        close_fds=True,
    )
    sys.exit(0)


if __name__ == "__main__":
    main()
