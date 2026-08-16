"""
IKUN Desktop Pet 一键安装器
1. 复制 Skill 到 ~/.zcode/skills/ikun-notify/
2. 配置 Stop Hook（对话结束自动播报音效）到 ~/.zcode/cli/config.json
3. 创建桌面快捷启动/关闭脚本
"""

import json
import os
import shutil
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
SKILL_DIR = Path.home() / ".zcode" / "skills" / "ikun-notify"
CONFIG_FILE = Path.home() / ".zcode" / "cli" / "config.json"
DESKTOP = Path.home() / "Desktop"


def install_skill():
    print("[1/3] 安装 Skill 文件...")
    if SKILL_DIR.exists():
        shutil.rmtree(SKILL_DIR)
    SKILL_DIR.mkdir(parents=True)
    (SKILL_DIR / "scripts").mkdir()
    (SKILL_DIR / "assets").mkdir()
    (SKILL_DIR / "tools").mkdir()

    shutil.copy2(SRC_DIR / "SKILL.md", SKILL_DIR / "SKILL.md")
    for f in (SRC_DIR / "scripts").glob("*"):
        shutil.copy2(f, SKILL_DIR / "scripts" / f.name)
    for f in (SRC_DIR / "assets").glob("*"):
        shutil.copy2(f, SKILL_DIR / "assets" / f.name)
    for f in (SRC_DIR / "tools").glob("*"):
        shutil.copy2(f, SKILL_DIR / "tools" / f.name)
    print(f"    [OK] 已安装到 {SKILL_DIR}")


def install_hook():
    print("[2/3] 配置 Stop Hook（对话结束自动音效）...")
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)

    config = {}
    if CONFIG_FILE.exists():
        try:
            config = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            config = {}

    hook_script = SKILL_DIR / "assets" / "ikun_hook_stop.py"
    command = f'pythonw "{hook_script}"'

    hooks = config.setdefault("hooks", {})
    hooks["enabled"] = True
    events = hooks.setdefault("events", {})

    # 替换或加入 Stop hook（幂等：重复安装不会叠加）
    events["Stop"] = [
        {
            "hooks": [
                {
                    "type": "command",
                    "command": command,
                    "timeout": 10,
                    "statusMessage": "播放 IKUN 提醒音效",
                }
            ]
        }
    ]

    CONFIG_FILE.write_text(
        json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"    [OK] Hook 已配置（{CONFIG_FILE}）")
    print("    [!] 新会话生效；如已开启 ZCode 请重启会话")


def create_shortcuts():
    print("[3/3] 创建桌面快捷方式...")
    pet_vbs = SKILL_DIR / "assets" / "ikun_run.vbs"

    start_bat = DESKTOP / "启动IKUN桌宠.bat"
    start_bat.write_text(
        "@echo off\r\nchcp 65001 >nul\r\n"
        f'start "" wscript.exe "{pet_vbs}"\r\n'
        "exit\r\n",
        encoding="utf-8",
    )

    stop_bat = DESKTOP / "关闭IKUN桌宠.bat"
    stop_bat.write_text(
        "@echo off\r\nchcp 65001 >nul\r\n"
        "powershell -NoProfile -Command \"Get-CimInstance Win32_Process | "
        "Where-Object { $_.CommandLine -like '*ikun_pet.py*' } | "
        "ForEach-Object { Stop-Process -Id $_.ProcessId -Force }\"\r\n"
        "exit\r\n",
        encoding="utf-8",
    )
    print(f"    [OK] {start_bat.name} / {stop_bat.name}")


def main():
    if sys.platform != "win32":
        print("仅支持 Windows")
        sys.exit(1)
    if not SRC_DIR.exists():
        print(f"源目录不存在: {SRC_DIR}")
        sys.exit(1)
    install_skill()
    install_hook()
    create_shortcuts()
    print("\n[Done] 安装完成！")
    print("   - 双击桌面「启动IKUN桌宠.bat」启动桌宠")
    print("   - ZCode 每次回复结束自动播放音效（新会话生效）")


if __name__ == "__main__":
    main()
