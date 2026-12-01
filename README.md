# 狗指 · A 股竞价与盘中研究工作台

从集合竞价到收盘复核，狗指（晨选台）把同一套选股规则提供给网页、命令行和 Agent Skill。沪深主板、创业板各有独立页签、候选池和排名。使用随包样例无需行情 Key、模型 Key 或第三方 Python 包。
<img width="2986" height="1492" alt="0c37a18d1f61355816964b4dc096aba1" src="https://github.com/user-attachments/assets/196c245f-5831-41ef-ac7c-2713e6805d2a" />


| 我想做什么 | 从这里开始 |
|---|---|
| 第一次上传本项目 | [上传到 GitHub 与发布安装包](https://github.com/Yeshdok/gouzhi/blob/main/docs/publish.md) |
| 在 GitHub 网页上直接看一次结果 | 打开 **Actions → 狗指回放与构建 → Run workflow**，完成后打开该次运行的 **Summary** |
| 在浏览器里点选板块、查个股 | 打开 **Code → Codespaces**，按照下方步骤启动工作台 |
| 在自己的 Agent 里使用 | [按平台安装狗指](https://github.com/Yeshdok/gouzhi/blob/main/references/install.md) |
| 导入新交易日、更新行情或导出名单 | [命令与数据说明](https://github.com/Yeshdok/gouzhi/blob/main/references/commands.md) |

## 在 GitHub 看第一份结果

首次推送会运行测试、生成报告并打包 Skill。也可在默认分支手动运行。报告使用 **2026-12-01 的固定历史样例**，同一输入可重复验收。可对照以下结果。

| 竞价股票数 | 盘前压缩入选 | 10:30 入选 | 14:00 入选 | 14:30 入选 | 收盘入选 |
|---:|---:|---:|---:|---:|---:|
| 5,580 | 10 | 0 | 2 | 0 | 0 |

在运行页面的 **Artifacts** 区域，下载 `gouzhi-report` 可获得回放 JSON、摘要、v1 竞价名单及 CSV 明细。下载 `gouzhi-skill` 并解开外层压缩包，即可取出供 Agent 使用的 `gouzhi.zip` 和校验文件。运行该工作流无需配置仓库 Secrets。手动运行需要仓库写权限。[GitHub 工作流说明](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)

## 在浏览器打开完整工作台

在仓库的 **Code → Codespaces** 中创建工作区，在终端运行以下命令。前端与 API 由同一个进程提供。

```sh
python3 .github/skills/gouzhi/scripts/gouzhi.py serve --port 8801
```

在 **Ports** 面板找到 `8801`，点击 **Open in Browser**，即可切换顶部的「主板」「创业板」、查看时点和名单。使用结束后可以停止 Codespace。Codespaces 可用性取决于账户或组织设置。[端口预览说明](https://docs.github.com/en/codespaces/developing-in-a-codespace/forwarding-ports-in-your-codespace)

本机也可在仓库根目录执行同一条命令，然后打开终端输出的地址。需 Python 3.9 或更新版本。端口占用时省略 `--port 8801`，系统会分配空闲端口。Windows 可将 `python3` 换成 `py -3`。

## 在 Agent 里使用

仓库已包含 GitHub Copilot 项目技能目录。将狗指安装到另一个项目时，在本仓库根目录运行下列示例，将目标路径换成自己的项目目录。

```sh
python3 .github/skills/gouzhi/scripts/install.py --platform codex --project "/目标项目"
```

安装后重新打开 Agent 会话，可直接说「用狗指回放样例日，对比 09:30 主板和创业板的覆盖数，再列出 14:00 入选股票」。安装器支持 Codex、Claude Code、GitHub Copilot、Gemini CLI 和 OpenClaw 的项目目录。在线更新需要宿主允许执行 Python 并访问行情服务。[平台安装与运行条件](.github/gouzhi/references/install.md)

## 数据与策略

- **集合竞价**提供硬过滤、可买池、v1 因子评分和个股明细。因子不足时，结果会指出缺项及实际采用的评分规则。
- **主板与创业板**分别取当日竞价排名前 20 只。09:30 用已确认的竞价数据，09:35 起按已完成的 5 分钟线复核。每个时点都可查看覆盖数、实际来源与入选数。
- **10:30、14:00、14:30** 各有独立策略。盘前四关压缩、收盘复核、个股检索及 Markdown、CSV 导出均可通过工作台或命令行使用。
- **更新行情**时，分钟线优先使用 zzshare，缺失或不完整时逐股尝试新浪、东方财富。开盘使用竞价归档。新交易日先导入当日竞价数据，或在收盘后用 `sync --realtime-auction` 验证当日快照。报告保留实际交易日。行情源可用性、历史深度和字段覆盖会影响在线结果。

## 本地复现与维护

```sh
python3 .github/skills/gouzhi/scripts/gouzhi.py demo
python3 scripts/test_system.py
python3 scripts/package_skill.py
python3 scripts/verify_gouzhi.py
python3 scripts/replay.py
```

引擎、前端及 API 源码位于 [https://github.com/Yeshdok/gouzhi/blob/main/assets/runtime/app](https://github.com/Yeshdok/gouzhi/blob/main/gouzhi/assets/runtime/app)。固定回放位于 [assets/seed](https://github.com/Yeshdok/gouzhi/blob/main/gouzhi/assets/seed)。[tests](tests) 包含策略、历史样本、网页和 API 回归。新增 Skill 文件时同步更新 [打包清单](scripts/skill-files.txt)。构建结果位于 `dist/`，报告位于 `report/`。
