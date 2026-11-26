# PlayCover、国服明日方舟与 MAA 配置

本工作流面向 Apple Silicon Mac 和明日方舟国服 iOS 客户端，使用 macOS 14+、Python 3.10+ 和 Node.js 18+。现有机器实测组合为 PlayCover 4.0.0.maa、MaaCore 6.22.0、iFurySt Open Computer Use 1.1.6。

## 1. 安装 PlayCover 和国服明日方舟

1. 安装 MAA 文档指向的 PlayCover fork，放入 `/Applications`。选择带 MaaTools 支持的发行版。[PlayCover fork 发布页](https://github.com/hguandl/PlayCover/releases)
2. 准备与服务器当前版本匹配、自己有权安装且可由 PlayCover 导入的国服 iOS IPA。国服官服包标识为 `com.hypergryph.arknights`，OCU 用它定位游戏窗口。打开 PlayCover，点添加应用并选择 IPA，或直接把 IPA 拖进应用库。客户端提示版本过旧时，从应用库导入更新版本。仓库仅提供工作流，游戏安装包由用户准备。[PlayCover IPA 安装与更新](https://docs.playcover.io/getting_started/download_ipa.html)
3. 关闭游戏，右键 PlayCover 应用库里的「明日方舟」，进入设置的「绕过」页。按 MAA 的 PlayCover 指引检查 PlayChain、越狱检测兼容、内省库和 MaaTools 四项，然后保存并启动游戏。看到登录页或首页，处理公告、语音包提示，并保留窗口模式。标题结尾显示 `[localhost:1717]` 或其他本机端口时，记下端口。[MAA 的 PlayCover 配置指引](https://docs.maa.plus/zh-cn/manual/device/macos.html)

## 2. 配置 MAA

1. 安装包含 `Contents/Frameworks/libMaaCore.dylib` 和 `Contents/Resources/resource/` 的 macOS MAA，默认放在 `/Applications/MAA.app`。安装在其他位置可设置 `MAA_APP` 指向对应的 `.app`。[MAA 发布页](https://github.com/MaaAssistantArknights/MaaAssistantArknights/releases)
2. 使用有「连接设置」的 MAA 客户端时，将触控模式选为 `MacPlayTools`，连接地址填游戏标题里的 `localhost:端口`。仓库脚本直接加载 MaaCore 并使用相同的触控模式，默认连接 `127.0.0.1:1717`，端口不同就加 `--port`。截图用默认 `MacBGR`。如果需要单独调截图连接配置，可用 `--mode`。
3. 已有 MAA 任务或其他控制器时，先结束它再通过本仓库作战。保持游戏窗口可见。若长时间截到旧图，检查是否最小化、锁屏、切走桌面或被台前调度切换。识别异常可按官方指引在 PlayCover 尝试 1080p，重新截图后再取坐标。[MAA 的 PlayCover 配置指引](https://docs.maa.plus/zh-cn/manual/device/macos.html)

## 3. 配置 Open Computer Use 并验收

在仓库根目录执行。

```sh
npm install -g open-computer-use@1.1.6
open-computer-use doctor
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python ocu.py snapshot
python maa.py --port 1717
```

- 按 `doctor` 的提示给 Open Computer Use 屏幕录制和辅助功能权限。终端中找不到程序时，可通过 `OCU_BIN` 指定安装路径。若 macOS 弹出由终端控制 System Events 的授权提示，请在系统设置的「自动化」里核对。脚本在前台切换失败后也会尝试重新激活 PlayCover 游戏窗口。[Open Computer Use 上游](https://github.com/iFurySt/open-computer-use)
- 打开两张截图，确认都是**当前**游戏画面。OCU 写 `cache/ocu.png`，通常含窗口标题栏。MAA 写 `screen.png`，用独立的游戏画面。若用户授权导航，可点一次可逆的页面入口，验证画面确实切换。实机上 OCU 可能截图正常而点击未生效，这时使用 MAA 的点击或拖动入口。
- 两张截图都可读便可按 [运行参考](workflow.md) 准备作业。实战前还应在游戏里核对目标关卡的首掉、难度、第四队及技能。
