# sec-ppt-topology：网络拓扑图重绘 Skill

把网络拓扑截图、PPT、PDF、手绘图或设备与链路清单，重绘成**可编辑的 16∶9 PowerPoint 拓扑图**。设备是原生方框加可编辑名称，连线是绑定到框边中点的连接符，不是把截图铺满整页。生成脚本只用 Python 3.9+ 标准库，不需要安装任何依赖。仓库附带 94 个原创通用蓝色图标，开箱即用；也可以换成你自己的图标。

## 效果示例

输入：一张等保测评宣传图里的拓扑截图（通信网络、区域边界、计算环境、管理中心四个分区）。

![原图](examples/before-original.png)

输出：纯文字方框＋分域彩谱风格重绘，设备名、分区、连线全部是 PowerPoint 原生可编辑对象；原图看不清的图标代称和终端数量标了星号待确认，没有自行补造。

纯文字方框版：

![纯文字方框效果](examples/after-preview.png)

可编辑成品 PPTX 在 [examples/after-editable.pptx](examples/after-editable.pptx)，下载后用 PowerPoint 或 WPS 打开，拖动设备时连线会跟随。

同一张原图换成附带的通用图标库（分域彩谱风格）的效果：

![通用图标效果](examples/generic-icon-preview.png)

通用图标版可编辑成品在 [examples/after-generic-icons.pptx](examples/after-generic-icons.pptx)。

## 图标库：附带通用图标，也可自己添加

**本仓库不附带任何厂商图标**，附带的是原创绘制的通用图标。三种用法：

1. **纯文字方框**：每台设备是一个带边框的原生矩形，名称水平、垂直居中，不需要任何图片。
2. **通用图标**（附带 94 个）：蓝色线条风，覆盖防火墙、交换机、服务器、堡垒机、准入控制、态势感知、零信任等常见安全设备，透明底 256×256，文件名即图标名，随仓库 MIT 许可可自由使用。生成脚本在 `scripts/make_generic_icons.py`，可以改色重画整套。
3. **自备图标**：把你自己有权使用的 PNG 图标放进 `assets/icons/user/`，**文件名就是图标名**，不用改任何配置文件。例如放 `防火墙.png`、`核心交换机.png`、`服务器.png`，制图时选第 3 个图标库，设备名或 `icon` 字段与文件名一致就会自动匹配；常用英文别名（`firewall`、`core_switch`、`switch`、`server`、`internet` 等）也会自动换算。找不到图标的设备自动退回带框名称，并在报告的 `fallback_nodes` 里列出。

![通用图标总览](examples/generic-icons.png)

图标建议：透明底 PNG，正方形或接近正方形，边长 128–512 px。图标放在方框内上方，名称在同一个框内下方居中。

> 请只放入你有权使用的图标（自己画的、开源图标库的、或已获授权的厂商图标），并遵守其原有许可。本仓库的 MIT 许可覆盖代码、文档和附带的通用图标，不覆盖你放入的图标。

## 安装

**下载 ZIP 安装包**：[sec-ppt-topology-v1.0.0.zip](dist/sec-ppt-topology-v1.0.0.zip)（约 2.4 MB），解压后把 `sec-ppt-topology` 文件夹放进你的 Agent 技能目录（Claude Code 为 `~/.claude/skills/`），或直接运行里面的脚本。Release 页也有同版说明。

也可以克隆到你的 Agent 技能目录（以 Claude Code 为例，其他支持 Skill 的工具同理）：

```bash
git clone https://github.com/Tf132149/sec-ppt-topology.git ~/.claude/skills/sec-ppt-topology
```

也可以直接下载 ZIP 解压后使用脚本，不依赖任何 Agent。

## 用法

作为 Skill 使用时，Agent 会分两轮提问：先问图标库（1 纯文字方框 / 2 通用图标 / 3 自备图标），等你回答后再问拓扑风格（1 藏蓝通栏 / 2 松石留白 / 3 琥珀夜景 / 4 分域彩谱），确认后才出图。

直接用脚本：先按 [references/spec.md](references/spec.md) 写一份拓扑 JSON（可参考 [references/example.json](references/example.json)），然后运行：

```bash
# 纯文字方框 + 藏蓝通栏
python scripts/generate_topology.py --spec topology.json --icon-library 1 --style 1 --out topology.pptx --report audit.json

# 通用图标（附带 94 个）+ 松石留白
python scripts/generate_topology.py --spec topology.json --icon-library 2 --style 2 --out topology.pptx --report audit.json

# 自备图标（图标先放进 assets/icons/user/）
python scripts/generate_topology.py --spec topology.json --icon-library 3 --style 2 --out topology.pptx --report audit.json

# 多套对比，一页一个组合
python scripts/compare_styles.py --spec topology.json --icon-libraries all --styles all --out comparison.pptx --report comparison.json
```

Windows 可用 `py -3` 代替 `python`。检查报告里 `framed_nodes` 等于非总线设备数、`bound_both` 等于 `connectors`，并核对 `fallback_nodes`（没匹配到图标的设备）。

## 目录

- `SKILL.md`：Agent 技能说明（两轮提问、制图规范、制作流程）
- `scripts/`：生成与校验脚本（纯标准库）
- `assets/icon_map.json`：图标库定义与别名表
- `assets/icons/generic/`：附带的 94 个原创通用图标（见该目录内 README）
- `assets/icons/user/`：放你自己的 PNG 图标（见该目录内 README）
- `references/`：字段说明、示例 JSON、风格定义、普通智能体指令

## 许可

代码、文档与附带的通用图标采用 [MIT License](LICENSE)。
