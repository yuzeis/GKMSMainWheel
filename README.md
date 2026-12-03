# GKMSMainWheel

学園アイドルマスター 的考试引擎与原生核心、培育模拟器、出牌网络。

Ver1.1 Auferstehung

| 目录 | 内容 |
|---|---|
| `GakumasCLI/` | 考试引擎、C++ 原生核心 |
| `GKMSPS/` | 培育模拟器 |
| `GKMSUINet/` | 出牌网络 |

## 本次更新（Ver1.1）

- **考试规则从 69 版升到 77 版**，以下几处现在和游戏一致：
  - 全力値減少重新受「低下状態無効」阻挡；
  - 卡的「移動時効果」每回合只触发一次，在卡进手牌的那一刻触发；
  - 手牌已满时，「全部」范围的移动会把已在手牌里的卡移到手牌末尾，不再原样不动；
  - 集中強化、好印象強化的倍率按层依次相加；新获得的一层，以及剩余回合相同的パラメータ上昇量増加、熱意増加等限时增益，并入最后一层而不是第一层；
  - 带场地条件的间隔触发，只计入条件成立时开始的出牌；
  - 回合中途打开的絶好調被卡消耗时，剩余回合数算对了。为此状态多了一个字段，布局升到 22 版。
- **搜索：**
  - GNRPA 的嵌套层数可以按预算自动选（`levels=None`：预算到 32 万步或 1 秒时用 3 层，否则 2 层）；新增同预算 A/B 评测命令 `gkms.py search-ab`。感谢 matto49（PR #1）。`policy_search` 不指定层数时仍是 2 层。
  - 带先验的搜索被原生核心按容量拒绝时，先不带先验在原生核心里再搜一次；以前直接退回到慢得多的 Python 搜索。
  - 收尾搜索的截止时间改用原生核心自己的时钟。以前用 Python 的 `time.monotonic()`，它在 Windows 的 Python 3.12 及以下和核心的时钟不是同一个，截止可能提前或推后。
- **新增 `scenario/observe_import.py`**（`gkms.exam.observe_import.v1`）：把只靠画面读到的考试局面写进原生会话，也能从会话导出。感谢 matto49（PR #2）。
- **种子求解**（`tools/hif_seed_solve.py`、`seed_solver.c`）支持偶像之路的编成，开局就在手牌里的卡不参与比对。
- **初：** レジェンド 的考试开局搜索加长，中期从 30 秒改为 90 秒，最终从 60 秒改为 120 秒；放弃一局培育后，培育追踪随之结束。
- **支持 2026-11-27 的游戏数据**（新偶像卡及其技能卡、P 道具）；`produce.pickv restamp` 在 master 只追加了新卡时，沿用已建好的选卡包，不用重建。
- **原生核心新增接口** `gk_host_now`、`gk_forecast_statuses_with_cards`。

## 准备

Python 3.11 以上。仓库不含游戏数据，master 由 [vertesan/gakumasu-diff](https://github.com/vertesan/gakumasu-diff) 在本地生成。

```
pip install -r requirements.txt
git clone --depth 1 https://github.com/vertesan/gakumasu-diff ../gakumasu-diff
python -B GakumasCLI/gkms.py master-bootstrap build --mirror ../gakumasu-diff
```

原生核心：

- Linux：`sh GakumasCLI/native/build.sh`
- Windows：在仓库根目录的 `gkms.local.cmd` 写入 `set "GKMS_VCVARS=<vcvars64.bat 的路径>"`，再运行 `GakumasCLI\native\build.cmd GakumasCLI\native\build`

GKMSUINet 的训练与导出另需 `torch`、`onnxruntime`。

## 使用

```
python -B -m GKMSPS.ps.cli play GKMSPS/examples/formation.json
python -B -m GKMSPS.ps.cli auto GKMSPS/examples/formation.json --engine
pip install pytest
python -m pytest -q tests
```

## 许可证

[AGPL-3.0-or-later](LICENSE)
