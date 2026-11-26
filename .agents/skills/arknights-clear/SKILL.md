---
name: arknights-clear
description: Use for clearing Arknights story or event stages for first-clear Originite Prime on macOS with PlayCover, MAA Copilot, and Open Computer Use. Covers selecting stages, matching the squad to community jobs, recovering from failed runs, and recording verified rewards.
---

# 明日方舟首通清关

按用户授权操作游戏，拿到目标关卡的首通源石，并在本地记录结算。用户只要统计或交接时，读取已有证据和当前允许查看的画面。

## 检查和开打

1. 确认游戏窗口、是否有人正在操作、活动范围及已有账本。用关卡详情上的首掉和普通／突袭状态定优先级。先补快到期的活动，再从已经开放、容易过的关卡拿首掉。章节或活动完成度用于找缺口，源石要逐关核对。
2. 用 OCU 查看游戏窗口并导航。点击后检查画面是否到了预期页面。PlayCover 没响应时，改用 MAA PlayTools 触控，坐标从它自己的截图取得。
3. 从作业站找当前关卡和活动版本的 JSON，检查普通／突袭、练度和机关。先按作业在游戏里调整获授权的编队，包括干员和技能。看 `groups` 有没有能直接替换的干员，缺一位核心时核对助战。配不齐就换作业，有明确方案时再另存 JSON 修改动作。若用户只授权第四队，就只动第四队。
4. 核对关号、首掉、难度、编队和活动道具，再用 MAA 执行一局。遵守用户的演习、速度、补理智和跳关约定。本工作流关闭自动补理智，保留源石。脚本校验第四队与行动按钮颜色，实际关号仍以进入编队前的详情为准。
5. MAA 持有输入时查看它写出的最新画面。若需接管，先停 MAA，再核对暂停、漏口和当前界面。在游戏确认失败或退出后看实际返还理智。连续失败时依据最近帧做有原因的调整，或先转打其他首掉。
6. 只有看到关号匹配的三星或突袭通关结算和首掉源石，才记一颗。普通与突袭分别去重。两星、失败和中断要留状态及证据。用户暂停时停止游戏操作。

首次使用、升级游戏或连接失败时，读 [PlayCover、国服明日方舟与 MAA 配置](references/setup.md)。需要作战命令、账本位置或接管方法时，读 [运行参考](references/workflow.md)。
