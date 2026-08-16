---
name: ikun-notify
description: >
  IKUN desktop pet management skill. Launch, stop, or customize the IKUN pixel-art
  desktop pet (walking sprite, click-to-speak audio, tray icon). Task-completion
  sound is handled natively by the Stop hook in config.json — no model action needed.
  Use when the user mentions IKUN, 小黑子, 桌宠, 桌面宠物, 语音提示, 音效, or asks
  to start/stop the pet.
---

# IKUN Notify — 桌宠管理

## 音效自动播放（已由 Hook 原生处理）

任务完成音效通过 `~/.zcode/cli/config.json` 的 **Stop Hook** 自动播放，
每次模型回复结束时 ZCode 原生触发，**无需模型记忆或手动执行**。
本 Skill 只负责桌宠的管理。

## 桌宠管理命令

启动（独立常驻进程）：

```bash
cmd /c start "" wscript.exe "$HOME/.zcode/skills/ikun-notify/assets/ikun_run.vbs"
```

关闭：

```bash
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*ikun_pet.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"
```

状态检查：

```bash
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*ikun_pet.py*' } | Select-Object ProcessId, Name"
```

## 桌宠功能

- 单击 → 播放音频 + 对话气泡
- 拖拽 → 移动位置（走动自动暂停）
- 右键 → 菜单（说话/暂停走动/继续走动/退出）
- 托盘图标 → 显示/隐藏/说话/退出
- 单实例保护，pythonw 常驻无窗口

## 自定义素材

替换以下文件即可换形象/声音（保持文件名不变）：
- `$HOME/.zcode/skills/ikun-notify/assets/ikun_pixel.png` — 像素风形象
- `$HOME/.zcode/skills/ikun-notify/assets/ikun_voice.mp3` — 音效
