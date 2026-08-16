"""
ZCode Stop Hook 入口脚本 v2
每次模型回复结束时由 ZCode 引擎原生调用：
1. 读取 hook 输入（stdin JSON）提取本次回复摘要
2. 弹出 Windows 原生 Toast 通知（显示完成内容摘要）
3. 分离进程播放音效（hook 秒回不阻塞会话）
"""

import json
import os
import re
import subprocess
import sys

DETACHED_PROCESS = 0x00000008
CREATE_NO_WINDOW = 0x08000000

ASSETS_DIR = os.path.dirname(os.path.abspath(__file__))
NOTIFY_SCRIPT = os.path.join(ASSETS_DIR, "..", "scripts", "ikun_notify.py")
DEBUG_LOG = os.path.join(ASSETS_DIR, "hook_input_debug.json")


def extract_summary(raw: str) -> str:
    """从 hook 输入 JSON 中提取本次回复的摘要"""
    data = {}
    try:
        data = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        pass

    # 兼容多种字段名（last_message / message / response 等）
    msg = None
    for key in ("last_message", "message", "response", "last_assistant_message"):
        val = data.get(key)
        if val:
            if isinstance(val, dict):
                val = val.get("content") or val.get("text") or ""
            if isinstance(val, list):
                val = " ".join(
                    v.get("text", "") for v in val if isinstance(v, dict)
                )
            msg = str(val)
            break

    if not msg:
        return "本次对话任务已完成"

    # 取第一段有意义的文本行
    lines = [ln.strip() for ln in msg.splitlines() if ln.strip()]
    # 跳过代码块开头，优先找普通文本行
    text_lines = [
        ln for ln in lines
        if not ln.startswith(("```", "---", "|", "==="))
    ]
    first = (text_lines[0] if text_lines else (lines[0] if lines else ""))

    # 去掉 Markdown 装饰
    first = re.sub(r"^#{1,6}\s*", "", first)          # 标题符号
    first = re.sub(r"[*_`>#\[\]]+", "", first)         # 粗体/斜体/行内代码
    first = first.strip(" -–—")

    if not first:
        return "本次对话任务已完成"

    # 截断到 60 字符
    return first[:57] + "…" if len(first) > 60 else first


def show_toast(summary: str):
    """Windows 原生 Toast 通知（Unicode 无乱码，自动消失）"""
    try:
        from winotify import Notification
        toast = Notification(
            app_id="ZCode IKUN 桌宠",
            title="🔊 对话完成",
            msg=summary,
            duration="short",
        )
        toast.show()
    except Exception as e:
        print(f"toast 失败: {e}", file=sys.stderr)


def main():
    # 读取 hook 输入
    raw = ""
    try:
        raw = sys.stdin.read()
    except Exception:
        pass

    # 调试日志（排查字段名用，可手动删除）
    try:
        with open(DEBUG_LOG, "w", encoding="utf-8") as f:
            f.write(raw or "")
    except OSError:
        pass

    summary = extract_summary(raw)
    show_toast(summary)

    # 分离进程播放音效：hook 立即返回，音效后台播放
    if os.path.exists(NOTIFY_SCRIPT):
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
