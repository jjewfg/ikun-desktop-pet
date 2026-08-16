"""IKUN Desktop Pet 卸载器：删除 Skill、Hook 配置、桌面快捷方式、桌宠进程"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path.home() / ".zcode" / "skills" / "ikun-notify"
CONFIG_FILE = Path.home() / ".zcode" / "cli" / "config.json"
DESKTOP = Path.home() / "Desktop"


def kill_pet():
    subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*ikun_pet.py*' } | "
         "ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"],
        capture_output=True,
    )
    print("[1/4] 已结束桌宠进程")


def remove_skill():
    if SKILL_DIR.exists():
        shutil.rmtree(SKILL_DIR)
    print(f"[2/4] 已删除 {SKILL_DIR}")


def remove_hook():
    if CONFIG_FILE.exists():
        try:
            config = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            events = config.get("hooks", {}).get("events", {})
            if "Stop" in events:
                # 只移除指向本项目的 Stop hook
                kept = [
                    entry for entry in events["Stop"]
                    if not any("ikun_hook_stop" in h.get("command", "")
                               for h in entry.get("hooks", []))
                ]
                if kept:
                    events["Stop"] = kept
                else:
                    del events["Stop"]
                CONFIG_FILE.write_text(
                    json.dumps(config, indent=2, ensure_ascii=False),
                    encoding="utf-8",
                )
        except (json.JSONDecodeError, OSError):
            pass
    print("[3/4] 已移除 Stop Hook 配置")


def remove_shortcuts():
    for name in ("启动IKUN桌宠.bat", "关闭IKUN桌宠.bat"):
        p = DESKTOP / name
        if p.exists():
            p.unlink()
    print("[4/4] 已删除桌面快捷方式")
    print("\n[Done] 卸载完成")


if __name__ == "__main__":
    kill_pet()
    remove_skill()
    remove_hook()
    remove_shortcuts()
