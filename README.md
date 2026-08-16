# 🐔 IKUN Desktop Pet — ZCode 桌面宠物 + 任务完成音效提醒

一个为 [ZCode](https://z.ai) 打造的桌面宠物插件：像素风 IKUN 小鸡在桌面漫步，**ZCode 每次回复结束自动播放音效 + 弹出 Windows 原生通知**（显示本次完成内容摘要，通过原生 Stop Hook 实现，不依赖模型记忆）。

## 📋 更新日志

### v1.1.0
- 🗑️ 移除桌宠点击气泡（PIL 默认字体不支持中文导致乱码）
- 🔔 Stop Hook 新增 **Windows 原生 Toast 通知**，自动显示本次回复摘要（winotify，Unicode 无乱码）
- 🔊 桌宠点击简化为纯音效播放

### v1.0.0
- 初始版本：像素桌宠、MCI 音效、Stop Hook、托盘图标、一键安装

## ✨ 特性

- 🐔 **像素风桌宠** — 用户任意图片经 rembg AI 抠图 + 像素化转换生成（附转换工具）
- 🚶 **常驻漫步** — 独立 `pythonw` 进程，33fps 流畅动画，走动/休息/反弹
- 🔊 **MCI 音效** — Windows 底层 MCI API 播放，即点即响（WMPlayer COM 在无交互环境不可靠，已踩坑）
- 📢 **Stop Hook 自动播报** — ZCode 每次回复结束自动播放音效，原生触发、零依赖模型记忆
- 🖱️ **专业交互** — 单击说话、拖拽移动（自动区分点击/拖拽）、右键菜单、系统托盘图标
- 🔒 **单实例保护** — 端口锁防重复启动
- 💬 **对话气泡** — 独立窗口渲染，不遮挡宠物

## 📦 安装

```bash
git clone https://github.com/<你的用户名>/ikun-desktop-pet.git
cd ikun-desktop-pet/install
install.bat
```

安装器自动完成：
1. 复制 Skill 到 `~/.zcode/skills/ikun-notify/`
2. 配置 Stop Hook 到 `~/.zcode/cli/config.json`（新会话生效）
3. 创建桌面「启动/关闭IKUN桌宠.bat」快捷方式

## 🚀 使用

| 操作 | 效果 |
|------|------|
| 双击桌面「启动IKUN桌宠.bat」 | 启动桌宠（常驻） |
| 单击桌宠 | 播放音效 |
| 拖拽桌宠 | 移动位置 |
| 右键桌宠 | 菜单：说话/暂停走动/继续走动/退出 |
| 托盘图标 | 显示/隐藏/说话/退出 |
| ZCode 回复结束 | **自动播放音效 + 原生 Toast 通知（含本次完成摘要）** |

## 🎨 自定义素材

保持文件名不变直接替换即可：

```
~/.zcode/skills/ikun-notify/assets/
├── ikun_pixel.png   # 桌宠形象（透明底像素图）
└── ikun_voice.mp3   # 音效
```

用你自己的图片重新生成像素形象：

```bash
# 需要 pip install rembg onnxruntime
python src/tools/convert_pixel.py 你的图片.png
```

## 🏗️ 项目结构

```
├── src/
│   ├── SKILL.md              # ZCode Skill 定义（桌宠管理）
│   ├── scripts/
│   │   └── ikun_notify.py    # MCI 音效播放（可独立使用）
│   ├── assets/
│   │   ├── ikun_pet.py       # 桌宠主程序
│   │   ├── ikun_hook_stop.py # Stop Hook 入口（分离进程秒回）
│   │   ├── ikun_run.vbs      # 静默启动器
│   │   ├── ikun_pixel.png    # 桌宠形象
│   │   └── ikun_voice.mp3    # 音效
│   └── tools/
│       └── convert_pixel.py  # 图片 → AI 抠图 → 像素风
└── install/
    ├── install.py / install.bat    # 一键安装
    └── uninstall.py                # 一键卸载
```

## ⚙️ 依赖

- Windows 10/11
- Python 3.10+（`tkinter` 内置）
- `pip install pillow winotify pystray pywin32`（通知 + 托盘图标；不可用时自动降级）
- `pip install rembg onnxruntime`（可选，仅重新生成形象时需要）

## ⚠️ 踩坑记录（对你有用的话）

1. **WMPlayer.OCX COM 播放卡死** — 无交互会话中 `playState` 永远停在 9（Transitioning），改用 `winmm.dll` 的 **MCI API**（`mciSendStringW`）后稳定播放
2. **Bash 工具回收进程树** — 后台 `Popen` 的播放器随命令结束被杀，Hook 入口脚本用 `DETACHED_PROCESS` 分离进程解决
3. **Canvas 重绘丢事件** — 桌宠每帧 `canvas.delete("all")` 导致点击/拖拽失灵，改用 `tk.Label` 渲染 + 6px 阈值区分点击/拖拽

## 📄 License

MIT — 音频与形象素材为用户自行提供，请自行确认版权后分发。
