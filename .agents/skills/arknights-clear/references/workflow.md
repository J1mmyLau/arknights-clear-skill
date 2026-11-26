# 运行参考

## 找到运行目录

需要 macOS 上已经配置好 PlayCover、MAA 和 Open Computer Use。运行仓库是 [arknights-maa-ocu](https://github.com/J1mmyLau/arknights-maa-ocu)，从含 `maa.py`、`ocu.py`、`ledger.py` 的根目录运行。如果技能已复制到其他位置，先定位用户现有的运行目录。首次安装和 `MAA_APP`、`OCU_BIN` 用法见 [仓库 README](https://github.com/J1mmyLau/arknights-maa-ocu/blob/main/README.md)。

若用户已有原始清关工作区，优先沿用它的 XLSX、`work/maa-control/tracker/session.json` 和 `work/maa-control/check.py`，并用原账本的结算登记命令。公开版的 CSV 与原任务账本各自维护，接手旧存档要从原表和游戏详情确认进度。

## 常用命令

从 [MAA 作业站](https://prts.plus/) 按关号搜索。下载 JSON 或按 README 将 `maa://` 编号解析成 `jobs/<编号>.json`。检查 `doc`、`opers`、`groups`，以及 `actions` 中要求的落点、开局加速和机关。作业改动优先保留成功方案的关键落点和技能时机，可用原 JSON 副本对照。

```sh
python ocu.py snapshot
python ocu.py click X Y
python maa.py
python maa.py --click X Y
python maa.py --swipe X1 Y1 X2 Y2
caffeinate -di python maa.py --stage SL-EX-1 --difficulty raid \
  --copilot examples/SL-EX-1-raid.json
```

- OCU 坐标来自 `cache/ocu.png` 的实际像素。MAA 点击、拖动和部署使用 `screen.png` 的 1280×720 坐标。两张图的缩放和标题栏不同。
- MAA 从第四队的开始行动页启动，普通传 `normal`，突袭及红色行动按钮的 H 关用 `raid`。开二倍速依靠作业里的 `SpeedUp` 动作。需要核对同一作业以前的第四队时，传 `--formation-reference`。
- 发布版命令共用一把输入锁。作战中读它已经写出的 `screen.png`。直接 MCP 调用和另一份工作目录不共享锁。进度停滞时先核实游戏前台、同步和锁屏。要退出作战时先看退款预览，再核对实际返还。使用其他窗口软件或用户正在操作时先避免同时输入。
- 因拖放问题接管时，用 `python maa.py --deploy 卡片X 卡片Y 落点X 落点Y 朝向X 朝向Y`。核对费用、部署位和干员脚下格子。
- 本地旧任务使用第四队「整活」、只做正式作战、开二倍速、跳过卫戍。理智不足时仅手动使用授权期限内的药品，那次任务允许界面显示十天内到期。其他任务的范围和资源权限以当次用户要求为准。

## 登记

MAA 启动时输出本局目录 `cache/battles/…`。确认结束后可以用 `python maa.py` 重新抓结算，保存为该目录的 `reward.png`。从画面核对关号、通关徽章和首掉源石后执行。

```sh
python ledger.py record cache/battles/本局目录 --note '首掉源石 1 颗'
python ledger.py csv
```

CSV 在 `cache/first-clears.csv`。记录漏怪时优先留下敌数、出口、干员状态和返还理智。报告账号剩余可拿源石时，只合计实核过的首掉，另注明待复核范围。
