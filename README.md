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

## 从作业站抄作业

1. 打开 [MAA 作业站](https://prts.plus/)，用关卡号搜索，例如 `SL-EX-3`。选对应活动版本和难度的作业。先看作者说明，确认练度、技能、模组、助战、活动道具和开局费用都能满足。
2. 把选中的作业下载为 JSON，放到仓库的 `jobs/`。如果手头只有 `maa://40559` 这样的神秘代码，可以用下面的命令下载。示例是 **SL-EX-3 突袭**的四人作业，使用煌、纯烬艾雅法拉、维什戴尔和塞雷娅，并在作战中使用水汽汽水瓶。

   ```sh
   mkdir -p jobs
   copilot_id=40559
   python - "$copilot_id" <<'PY'
   import json
   from pathlib import Path
   import sys
   from urllib.request import urlopen

   job_id = sys.argv[1]
   if not job_id.isascii() or not job_id.isdecimal():
       raise SystemExit("请填写 maa:// 后面的数字编号")
   with urlopen(f"https://prts.maa.plus/copilot/get/{job_id}", timeout=20) as response:
       payload = json.load(response)
   raw = (payload.get("data") or {}).get("content")
   if not raw:
       raise SystemExit("作业站没有返回作业，请核对编号")
   job = json.loads(raw)
   if not job.get("stage_name") or not job.get("actions"):
       raise SystemExit("作业 JSON 缺少关卡或作战动作")
   path = Path("jobs") / f"{job_id}.json"
   with path.open("x", encoding="utf-8") as file:
       json.dump(job, file, ensure_ascii=False, indent=2)
       file.write("\n")
   print(f"{path} · {job['stage_name']}")
   PY
   ```

   下载后查看 JSON 的 `doc`（作者说明）、`opers`（指定干员和技能）和 `groups`（可替换的干员组）。用 `python -m json.tool jobs/40559.json` 可快速浏览。如果同名文件已存在，命令会保留原文件。

3. 用本仓库的 **PlayCover + MAA** 工作流时，先进对应关卡的第四队「开始行动」页，手动对齐作业阵容，然后在仓库根目录运行。

   ```sh
   caffeinate -di python maa.py --stage SL-EX-3 --difficulty raid --copilot jobs/40559.json
   ```

   普通传 `normal`，突袭传 `raid`。脚本读取本地 JSON，沿用当前第四队，执行一场正式作战。可以先试仓库里的 [SL-EX-1 示例](examples/SL-EX-1-raid.json)，完整选关和结算步骤见下方。

如果你直接用带「自动战斗／抄作业」界面的 MAA 客户端，可以在该页面直接填 `maa://40559` 或导入本地 JSON。要保留第四队并手动借助战，就关闭「自动编队」，在游戏的编队页确认阵容后启动。通过本仓库记账时，使用上面的 `maa.py` 命令，它会生成对应的本地作战记录。[MAA 自动战斗官方手册](https://docs.maa.plus/zh-cn/manual/introduction/copilot.html)

## 选关与调整第四队

- 清关范围以用户指定的主线、限时或收录活动为准。按存档进度和关卡详情查首次奖励。在多关都有首掉时，先打快到期的活动和容易通关的关卡。普通和突袭分开核对，普通两星要补三星才能拿首掉并解锁突袭。活动完成度是积分，剩余源石要逐关数。
- 作业阵容与第四队对不上时，先在游戏里切到第四队，在可用槽位换入已经拥有且练度达标的干员，并把技能切到作业要求的编号。有 `groups` 时可以用组内列出的替代干员。缺一位关键干员时，可从助战借入并核对实际技能和练度。返回编队页后复核头像、技能、助战和活动道具。
- 有合适的原作业就按原阵容执行。配不齐时优先找另一份适配现有干员的作业。需要改作业时另存本地副本，检查每个被替换干员在 `opers`、`groups` 和 `actions` 中的引用，再检查落点、费用、技能时机和活动机关。培养或消耗材料前按用户已授权的范围处理。
- 例子是《雪山降临1101》OS-S-5，曾在第四队用助战三技能予愿安洁莉娜，普通和突袭都拿了首掉。该例用于说明换阵和借助战的流程，具体配置以当前作业及关卡详情为准。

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

## 卡关和接管

| 现象 | 接手方式 |
| --- | --- |
| OCU 返回成功，游戏画面没变 | 等转场结束再抓一张图确认。还是原画面时用 MAA PlayTools 单次点击，并按 MAA 的截图取坐标。 |
| 干员拖到格子后悬空或落错格 | 看费用、剩余部署位、干员脚下格子和朝向。先停止作业再接管。可用 `python maa.py --deploy 卡片X 卡片Y 落点X 落点Y 朝向X 朝向Y` 从 1280×720 画面取坐标。 |
| 游戏暂停、切到后台或出现同步提示 | 保存最后画面，确认第四队和关号后再操作。其他工具或用户正在用游戏时先交还控制。若 Mac 锁屏且无法操作，等用户解锁。 |
| 末波漏怪、两星或失败 | 记录耐久下降的敌数、出口和防线，在结算核对理智返还。有明确改动再重打，连续失败就先换有首掉的关。 |

## 结算和记账

每次运行打印本局目录 `cache/battles/…`，保存开战编队截图、作业副本、运行信息和末段画面。退出后用 `python maa.py` 抓取新结算画面，核对关号、三星或突袭通关，以及首掉显示 1 颗源石。然后复制截图并登记。

```sh
run_dir=cache/battles/替换为本局目录
cp screen.png "$run_dir/reward.png"
python ledger.py record "$run_dir" --note '首掉源石 1 颗'
python ledger.py csv
```

记录按关号和难度去重。两星、失败、返还理智和已通关但首掉不明的局不记源石。CSV 在 `cache/first-clears.csv`，含关号、难度、源石数、备注和截图路径。照片、运行日志、作业缓存和账本均保存在本机。自己的作业放入 `jobs/`。已开展的本地清关表和战斗历史保留在原工作目录，发布版从空账本开始。接手旧存档时，先读原清关表再以游戏实况查首掉。

## 给 Codex 的引导

从本仓库开始任务，按 [AGENTS.md](AGENTS.md) 操作。若要在 Codex 中安装上游原生 MCP，可以运行 `open-computer-use install-codex-mcp`。本工作流应通过 `ocu.py` 操作游戏窗口，这样能与 MAA 共享输入锁。
