# 输入数据与运行方式

使用 UTF-8 JSON。普通智能体可直接使用同目录的 agent-prompt.txt。需要读取图像时由智能体负责识别，脚本负责把结构化数据转成可编辑的 PowerPoint。执行只需 Python 3.9 或更高版本的标准库，解压时保持目录结构。用独立工作目录保存输入输出。assets/base.json 是去掉样板内容的空白幻灯片部件。

## 交互与命令

先单独问图标库，收到答复后再单独问风格，按 SKILL.md 里的顺序传入两个编号。所有设备都加方框。设备类型和位置从输入中读取，不用旧 JSON 内的配色、图库和无框偏好。用户只选一套时用 generate_topology.py，选多套时用 compare_styles.py。

```bash
python scripts/generate_topology.py --list-libraries
python scripts/generate_topology.py --list-styles
python scripts/generate_topology.py --check-deps
python scripts/generate_topology.py --spec topology.json --icon-library LIB --style STYLE --validate-only
python scripts/generate_topology.py --spec topology.json --icon-library LIB --style STYLE --out topology.pptx --report audit.json --resolved-spec resolved.json
python scripts/compare_styles.py --spec topology.json --icon-libraries LIBS --styles STYLES --out comparison.pptx --report comparison.json
```

LIB 为图标库编号（1 纯文字方框、2 通用图标、3 自备图标）或标识，STYLE 为风格编号（1 至 4）或标识。本仓库不附带厂商图标，附带 94 个原创通用图标在 assets/icons/generic/；自备图标把 PNG 放进 assets/icons/user/，文件名即图标名，无需登记。LIBS、STYLES 是逗号分隔的编号，all 表示本轮全部。只有实际选择全套时才传入 all。交互终端会逐项询问缺失值，非交互宿主收到退出码 4 后应把当前问题转给用户。仅校验时不写入 PPTX。退出码 0 表示成功，2 表示输入或文件错误。--strict 遇到警告或待确认事项时阻止出图。每次指定新输出路径，避免覆盖旧文件。

## 坐标和设备

参考 example.json。画布 16×9 英寸，向右、向下为正方向，字号和线宽使用磅。标题占顶部 0.7 英寸，底部 0.5 英寸预留给图例和备注。

- title 为页标题，footer 为页脚，line_key 为实线和虚线的两个简短图例名称，uncertainties 为字符串数组。疑点列表出现在报告里，要在图上标注时加星号和简短的页脚。
- zones 每项包含 id、name 和 rect。rect 的顺序为左、上、宽、高。is_core 为 true 时突出核心分区。caption_position 可设为 top 或 bottom，标题预留约 0.34 英寸，连线避开标题文字。
- nodes 每项必须有唯一字符串 id、label 和中心坐标 x、y。w、h 表示布线的预留宽高。图片节点一般宽 1.4 至 2.0 英寸，高 0.95 至 1.2 英寸，文字方框会按行数自动压缩高度。长名称应加宽或用换行符分行。可用 font_size 指定字号。role 为 node、core、firewall，分别表示普通设备、核心交换机和防火墙。颜色跟随风格。
- icon 传入图标名或别名，省略时用 label 匹配。图标文件放在所选库目录（通用库 assets/icons/generic/、自备库 assets/icons/user/），文件名（不含 .png）就是图标名，如 防火墙.png、核心交换机.png。常用英文别名有 internet、switch、core_switch、server、firewall、database_audit、ssl_vpn、ap，会自动换算成中文名找文件，完整别名表在 assets/icon_map.json。找不到匹配图标时仍保留带框名称，在 fallback_nodes 列出设备。show_icon=false 让某台设备只显示带框名称。纯文字库对所有设备都用文字方框，名称不受任何词表限制。
- node_layout 默认为 icon_above_label。保留原图左右排版时可写 icon_left_label_right。两个布局都将外框、图片和文字放在同组。图标下的文字可编辑，PNG 可替换。用整组移动设备。没有图片的节点用独立矩形显示名称。
- bus=true 用于原图的水平总线。设置 w 和 h，例如 3.0 和 0.03，label 仅用于对象命名。总线无设备框。经核对确实没有连线的节点，写 allow_isolated=true 并注明原因。

## 连接和检查

- edges 每项使用 from、to 标明两个节点 ID，也可简写为由两个 ID 组成的数组。可用 dashed=true 指定虚线，arrow 为 none、start、end 或 both。kind 为 main、sub、bypass 等，不根据带宽猜线型。width 可指定线宽。链路名称写入 label，必要时用 label_at 指定文字中心点坐标。
- 省略 points 时自动选择直角折线，可用 from_side 和 to_side 指定 top、bottom、left 或 right。手动指定 points 时应从起点预留矩形边中点开始，依次给出直角折点和终点边中点。文字矩形缩短高度后，上下端点会随框调整。复杂绕行会拆成绑定透明折点的连接符，移动节点后需复查折线。
- 上下对齐的两块分区仅有分区间接线且无设备端点时用 zone_links，每项用 from、to 指向两个分区 ID，默认虚线。不要给原图未接线的设备补连线。
- 报告应满足 framed_nodes 等于非总线设备数，image_frames 加 text_rectangles 等于 framed_nodes，bound_both 等于 connectors。后两组字段在 pptx 内。核对未命中图标、孤立设备和待确认项，确认每张图无压字、遮挡或位置越界。
- 可以使用 LibreOffice 转 PDF 并渲染逐页预览。WPS 和 PowerPoint 可能重新计算连接符路径。若无法预览，说明仅执行了结构检查。
