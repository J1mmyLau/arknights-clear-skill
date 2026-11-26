# 明日方舟首通工作流

在 macOS 上用 Open Computer Use 查看和操作 PlayCover 的明日方舟窗口，用 MAA Copilot 执行单局作业。结算由操作者核对，首通源石登记在本机，可导出 CSV。

## 安装

- macOS 14 或更新版本，已登录的桌面，以及能正常运行的明日方舟国服 PlayCover 窗口。
- [MAA](https://github.com/MaaAssistantArknights/MaaAssistantArknights) macOS 版。本项目在 MaaCore 6.22.0 上验证了读取画面，默认从 `/Applications/MAA.app` 加载资源。其他安装路径用 `MAA_APP` 指定。
- 游戏窗口标题应显示 `[localhost:1717]`。在 MAA 中验证 PlayTools 能连接到 `127.0.0.1:1717`。
- Node.js 18+ 和 [iFurySt 的 Open Computer Use](https://github.com/iFurySt/open-computer-use)。已验证 npm 版 1.1.6 的 CLI。给它屏幕录制和辅助功能权限。若工具不在 PATH 中，通过 `OCU_BIN` 指定可执行文件路径。
- Python 3.10 或更新版本。

```sh
npm install -g open-computer-use@1.1.6
open-computer-use doctor
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python ocu.py snapshot
python maa.py
```

第一条截图命令将窗口图保存到 `cache/ocu.png`，第二条将 MAA 的游戏画面保存到 `screen.png`。两张图使用各自的像素坐标，Retina 或窗口缩放可能使尺寸不同。

## 选关和作战

1. 用 `python ocu.py snapshot` 看游戏窗口，用 `python ocu.py click X Y` 点击截图中的位置。坐标以原始 PNG 左上角为原点。每次点击后都会取新图。先看新图再继续，尤其是关卡切换、窗口缩放和弹窗。PlayCover 若没响应，可用 `python maa.py --click X Y` 从 MAA 画面取坐标点击。地图拖动用 `python maa.py --swipe X1 Y1 X2 Y2`，坐标按 1280×720 游戏画面。
2. 在详情页核对关号、难度和首掉源石，再进入第四支编队。开战前逐一核对作业要求的干员、技能、助战和活动装置。需要补理智时在游戏里核对到期时间，只用显示十天内到期的补充剂。源石保留。
3. 从第四队的开始行动页执行一份本地 MAA 作业。下面是已通关配置的示例，仍须核对自己的干员和技能。

   ```sh
   caffeinate -di python maa.py --stage SL-EX-1 --difficulty raid \
     --copilot examples/SL-EX-1-raid.json
   ```

   入口校验作业关号与本地 MAA 地图、第四队高亮和行动按钮颜色。操作者仍要在关卡详情核对实际打开的关号。普通用 `normal`，突袭和 H 关的红色行动按钮用 `raid`。工具执行一次正式作战，关闭自动理智补充。要开二倍速，作业应在开局加入 `SpeedUp`；示例已包含。可传 `--formation-reference` 与已核实的同一作业旧编队图逐卡比较。
4. 作战期间通过 `screen.png` 看进度，留意漏怪和阵地耐久。MAA 和 OCU 脚本共用输入锁。需要接管时，先按 Ctrl-C 停止作业并确认退出，再查看游戏当前状态。游戏可能仍在推进，必要时点游戏内暂停。其他 MAA 实例或直接 MCP 调用不受本项目输入锁保护。
5. 连续 25 秒画面停滞时，脚本退出并保留最后有效帧。先核对前台和游戏暂停状态，退出前看清理智返还金额。若怀疑是服务器同步，待同步结束后从关卡详情重新核对第四队。可选的 `cache/sync-message.png` 是自己从同步画面裁出的灰度模板，在游戏截图缩放到 960×540 后取区域 `(361, 238, 600, 262)`。

## 结算和记账

每次运行打印本局目录 `cache/battles/…`，保存开战编队截图、作业副本、运行信息和末段画面。退出后用 `python maa.py` 抓取新结算画面，核对关号、三星或突袭通关，以及首掉显示 1 颗源石。然后复制截图并登记。

```sh
run_dir=cache/battles/替换为本局目录
cp screen.png "$run_dir/reward.png"
python ledger.py record "$run_dir" --note '首掉源石 1 颗'
python ledger.py csv
```

记录按关号和难度去重。两星、失败、返还理智和已通关但首掉不明的局不记源石。CSV 在 `cache/first-clears.csv`，含关号、难度、源石数、备注和截图路径。照片、运行日志、作业缓存和账本均保存在本机。自己的作业放入 `jobs/`。

## 给 Codex 的引导

从本仓库开始任务，按 [AGENTS.md](AGENTS.md) 操作。若要在 Codex 中安装上游原生 MCP，可以运行 `open-computer-use install-codex-mcp`。本工作流应通过 `ocu.py` 操作游戏窗口，这样能与 MAA 共享输入锁。
