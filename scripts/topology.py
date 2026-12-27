"""Portable topology validation, icon catalog and orthogonal routing. Standard library only."""
import json
import math
import re
import unicodedata
from itertools import combinations, product
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
ICON_MAP_PATH = BASE_DIR / "assets" / "icon_map.json"


def load_icon_map():
    if not ICON_MAP_PATH.exists():
        return {"libraries": {}, "aliases": {}}
    return json.loads(ICON_MAP_PATH.read_text(encoding="utf-8"))


def normalize_icon_library(value, icon_map=None):
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    cfg = icon_map or load_icon_map()
    keys = list(cfg.get("libraries",{}))
    if text in [str(i+1) for i in range(len(keys))]:
        return keys[int(text)-1]
    lowered = text.casefold()
    for key, info in cfg.get("libraries", {}).items():
        names = [key, info.get("label", "")] + list(info.get("aliases", []))
        if any(lowered == str(name).strip().casefold() for name in names if name):
            return key
    return None


def list_icon_libraries(icon_map=None):
    cfg = icon_map or load_icon_map()
    rows = []
    for key, info in cfg.get("libraries", {}).items():
        count = info.get("count", info.get("catalog_count", 0))
        if info.get("type") == "image" and info.get("dir"):
            icon_dir = BASE_DIR / info["dir"]
            if icon_dir.is_dir():
                count = len(list(icon_dir.glob("*.png")))
        rows.append({
            "id": key,
            "中文名称": info.get("label", key),
            "类型": "图标图片" if info.get("type") == "image" else "可编辑矩形文字节点",
            "条目数": count,
        })
    return rows


def _normalize_lookup_text(value):
    return re.sub(r"\s+", "", str(value)).replace("（", "(").replace("）", ")").casefold()


def _icon_lookup_candidates(value):
    raw = str(value).strip()
    candidates = []

    def add(item):
        item = item.strip()
        if item and item not in candidates:
            candidates.append(item)

    add(raw)
    text = raw
    while True:
        stripped = re.sub(r"（[^（）]*(?:待确认|双机|数量|状态)[^（）]*）\s*$", "", text).strip()
        if stripped == text:
            break
        text = stripped
        add(text)
    add(re.sub(r"[（(][^（）()]*[）)]\s*$", "", text))
    # Avoid turning an unknown product name into another product by dropping a digit.
    if text.endswith(("机A", "机B", "墙A", "墙B")):
        add(text[:-1])
    return candidates


def _resolve_canonical_key(icon_value, icon_lib, cfg):
    info = cfg.get("libraries", {}).get(icon_lib, {})
    icons = info.get("icons", {})
    if not icons or icon_lib == "compact_label":
        return None
    aliases = cfg.get("aliases", {})
    for candidate in _icon_lookup_candidates(icon_value):
        if candidate in icons:
            return candidate
        mapped = aliases.get(candidate, {})
        if isinstance(mapped, dict) and mapped.get(icon_lib) in icons:
            return mapped[icon_lib]
        norm = _normalize_lookup_text(candidate)
        for key, record in icons.items():
            names = [key, record.get("file", "").rsplit(".", 1)[0] if isinstance(record, dict) else "",
                     record.get("name", "") if isinstance(record, dict) else ""]
            if any(name and _normalize_lookup_text(name) == norm for name in names):
                return key
        for alias_name, mapping in aliases.items():
            if _normalize_lookup_text(alias_name) == norm and isinstance(mapping, dict):
                target = mapping.get(icon_lib)
                if target in icons:
                    return target
    return None


W, H, EPS = 16, 9, 0.001
KINDS = {"1g": "link_sub", "sub": "link_sub", "10g": "link_main", "main": "link_main",
         "40g": "link_main", "bypass": "link_bypass", "management": "link_bypass",
         "ha": "link_sub", "mirror": "link_bypass"}
SIDES = ("top", "left", "bottom", "right")
DIRECTIONS = ((0, -1), (-1, 0), (0, 1), (1, 0))


def read_json(path):
    return Path(path).read_text(encoding="utf-8-sig")


def styles(include_legacy=False):
    data = json.loads(read_json(BASE_DIR / "references/styles.json"))
    current = data["styles"]
    if include_legacy:
        current.update(data.get("legacy_styles", {}))
    return current


def style_choice(value, legacy=True):
    if not isinstance(value,str):
        return value
    name = value.strip()
    keys = list(styles())
    if name in ("1","2","3","4","7","8","9","10"):
        n = int(name)
        return keys[n-1 if n<=4 else n-7]
    return next((key for key,info in styles(legacy).items()
                 if name in (key,info["name"],info["name"].split("（")[0])),name)


def find_icon(value, lib, cfg):
    table = cfg.get("libraries", {}).get(lib, {})
    if table.get("type") != "image":
        return None
    base = (BASE_DIR / "assets/icons").resolve()
    key = _resolve_canonical_key(value, lib, cfg)
    if key:
        path = (BASE_DIR / table["dir"] / table["icons"][key]["file"]).resolve()
        if base in path.parents and path.is_file() and path.suffix.lower() == ".png":
            return path
    # 自备图标：把 PNG 放进图标目录即可，文件名（不含扩展名）就是图标名，
    # 无需在 icon_map.json 里登记。别名先换算成目标名再找文件。
    names = _icon_lookup_candidates(value) if value else []
    aliases = cfg.get("aliases", {})
    for name in list(names):
        mapped = aliases.get(name, {})
        if isinstance(mapped, dict) and mapped.get(lib):
            names.append(mapped[lib])
    icon_dir = (BASE_DIR / table.get("dir", "assets/icons/user")).resolve()
    if base not in icon_dir.parents and icon_dir != base:
        return None
    for name in names:
        if not name or "/" in name or "\\" in name or name in (".", ".."):
            continue
        path = (icon_dir / f"{name}.png").resolve()
        if path.parent == icon_dir and path.is_file():
            return path
    return None


def require(condition, message):
    if not condition:
        raise ValueError(message)


def text_ok(v):
    return isinstance(v, str) and bool(v.strip()) and not re.search(r"[\x00-\x08\x0b-\x1f]", v)


def num(v):
    return type(v) in (int, float) and math.isfinite(v)


def vector(v, count):
    return isinstance(v, (tuple, list)) and len(v) == count and all(num(f) for f in v)


def in_page(x, y):
    return 0 <= x <= W and 0 <= y <= H


def box(n):
    x, y, w, h = (n[k] for k in "xywh")
    return x-w/2, y-h/2, x+w/2, y+h/2


def overlap(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > EPS and min(a[3], b[3]) - max(a[1], b[1]) > EPS


def ports(n):
    l, t, r, b = box(n)
    return [(n["x"], t), (l, n["y"]), (n["x"], b), (r, n["y"])]


def close(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1])) <= EPS


def segment(a, b):
    return min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])


def collides(line, rect):
    l, t, r, b = rect
    return line[0] < r-EPS and line[2] > l+EPS and line[1] < b-EPS and line[3] > t+EPS


def same_track(a, b):
    return ((max(a[2], b[2])-min(a[0], b[0]) <= EPS and min(a[3], b[3])-max(a[1], b[1]) > EPS)
            or (max(a[3], b[3])-min(a[1], b[1]) <= EPS and min(a[2], b[2])-max(a[0], b[0]) > EPS))


def facing(a, b, port):
    dx, dy = DIRECTIONS[port]
    return (b[0]-a[0])*dx + (b[1]-a[1])*dy > EPS


def distance(a, b):
    return abs(a[0]-b[0])+abs(a[1]-b[1])


def candidates(p, q, i, j, obstacles):
    """One-, two- and three-segment connectors, plus a side detour."""
    x, y = p
    u, v = q
    if (abs(x-u) < 1e-7 or abs(y-v) < 1e-7) and i % 2 == j % 2:
        yield [p, q]
    if i % 2 != j % 2:
        yield [p, (u, y) if i % 2 else (x, v), q]
        return
    axis = 0 if i % 2 else 1
    if abs(p[1-axis]-q[1-axis]) < EPS:
        return
    mids = [(p[axis]+q[axis])/2, p[axis]+DIRECTIONS[i][axis]*.18, q[axis]+DIRECTIONS[j][axis]*.18]
    for rect in obstacles:
        mids.extend([rect[axis]-.12, rect[axis+2]+.12])
    for m in dict.fromkeys(round(k, 6) for k in mids):
        if i % 2:
            yield [p, (m, y), (m, v), q]
        else:
            yield [p, (x, m), (u, m), q]


def auto_route(source, target, rects, taken, dashed, captions, start=None, end=None):
    best, cost = None, float("inf")
    for (i, p), (j, q) in product(enumerate(ports(source)), enumerate(ports(target))):
        if start and start != SIDES[i] or end and end != SIDES[j]:
            continue
        for ps in candidates(p, q, i, j, rects):
            if not facing(p, ps[1], i) or not facing(q, ps[-2], j):
                continue
            if not all(in_page(*pt) for pt in ps):
                continue
            lines = [segment(a, b) for a, b in zip(ps, ps[1:])]
            score = sum(distance(a, b) for a, b in zip(ps, ps[1:])) + .25*len(lines)
            if score >= cost or any(collides(seg, rect) for seg in lines for rect in rects):
                continue
            score += sum(3 for seg in lines for z in captions if collides(seg, z))
            score += sum(.15 if d == dashed else 6 for seg in lines for old, d, _ in taken if same_track(seg, old))
            if score < cost:
                best, cost = ps, score
    return best


def normalize_points(e, src, dest, tag):
    points = e["points"]
    require(isinstance(points, list) and len(points) >= 2 and
            all(vector(p, 2) and in_page(*p) for p in points), f"{tag} points 需要至少两个画布内的坐标点")
    ps = [tuple(p) for p in points]
    anchors = []
    for k, node, hint in [(0, src, "from_side"), (-1, dest, "to_side")]:
        possible = [i for i, p in enumerate(ports(node)) if close(p, ps[k])]
        require(possible, f"{tag} {node['id']} 的端点须落在边中点，可删除 points 让程序布线")
        idx = possible[0]
        require(e.get(hint, SIDES[idx]) == SIDES[idx], f"{tag} 指定端口和 points 冲突")
        ps[k] = ports(node)[idx]
        anchors.append(idx)
    clean = [ps[0]]
    for p in ps[1:]:
        prev = clean[-1]
        dx, dy = p[0]-prev[0], p[1]-prev[1]
        require((abs(dx) < 1e-6) != (abs(dy) < 1e-6), f"{tag} 含斜线或零长线段 {prev} → {p}")
        if len(clean) >= 2:
            last = clean[-2]
            if (abs(dx) < 1e-6) == (abs(prev[0]-last[0]) < 1e-6):
                require(dx*(prev[0]-last[0])+dy*(prev[1]-last[1]) > 0, f"{tag} 存在原路折返")
                clean.pop()
        clean.append(p)
    require(facing(clean[0], clean[1], anchors[0]) and facing(clean[-1], clean[-2], anchors[1]),
            f"{tag} 连线必须向节点外侧引出")
    return clean, anchors


def length_units(value):
    return sum(1 if unicodedata.east_asian_width(c) in ("W", "F") else .56 for c in value)


def validate(spec, style_key, lib):
    require(isinstance(spec, dict),"输入须为 JSON 对象")
    for key in ("style","icon_library","node_presentation","text_node_frame","colors","palette"):
        spec.pop(key,None)
    require(style_key in styles(),"请选择当前四套风格之一")
    cfg=load_icon_map()
    require(lib in cfg["libraries"],"无效图标库")
    text_mode = lib=="compact_label"
    spec.update(style=style_key,icon_library=lib,text_node_frame=True)
    layout=spec.setdefault("node_layout","icon_above_label")
    require(layout in ("icon_above_label","icon_left_label_right"),"无效的图片布局")
    paths={}; missing=[]
    if "links" in spec:
        require("edges" not in spec,"请仅用 edges 表示链路")
        spec["edges"]=spec.pop("links")
    if "edges" in spec and isinstance(spec["edges"],list):
        spec["edges"]=[{"from":e[0],"to":e[1]} if isinstance(e,list) and len(e)==2 else e for e in spec["edges"]]
    for key in ["nodes", "zones", "edges"]:
        require(isinstance(spec.get(key, []), list) and all(isinstance(v, dict) for v in spec.get(key, [])),
                f"{key} 须为对象数组")
    require(spec.get("nodes"), "没有节点")
    for k in ("title", "footer", "logo_text"):
        require(k not in spec or isinstance(spec[k], str), f"{k} 应为文字")
    questions = spec.get("uncertainties", [])
    require(isinstance(questions, list) and all(text_ok(q) for q in questions), "uncertainties 须为文字数组")
    require("line_key" not in spec or (isinstance(spec["line_key"], list) and len(spec["line_key"]) == 2 and
            all(text_ok(s) and length_units(s) <= 8 for s in spec["line_key"])), "line_key 应为两个简短图例名称")
    preset = {"band": True}
    warn, captions, zone_ids = [], [], set()
    for i, z in enumerate(spec.get("zones", [])):
        tag = f"zones[{i}]"
        require(text_ok(z.get("name")) and vector(z.get("rect"), 4), f"{tag} 缺少名称或矩形")
        zid = z.get("id", f"zone_{i+1}")
        require(text_ok(zid) and zid not in zone_ids, f"{tag} 分区 ID 无效或重复")
        zone_ids.add(zid)
        x, y, w, h = z["rect"]
        require(w >= .4 and h >= .32 and in_page(x, y) and in_page(x+w, y+h), f"{tag} 越界或尺寸不足")
        require(z.get("caption_position", "top") in ("top", "bottom"), f"{tag} caption_position 只能为 top 或 bottom")
        cy = y+h-.33 if z.get("caption_position") == "bottom" else y
        extent = .55+length_units(z["name"])*.17 if "band" in preset else .2+length_units(z["name"])*.15
        captions.append((x+.06, cy+.02, min(x+w, x+extent), cy+.30))
        if "level" in z:
            require(str(z["level"]) in ("2", "3", "extended"), f"{tag} level 只能为 2、3、extended")
    zones = {z.get("id",f"zone_{i+1}"):z for i,z in enumerate(spec.get("zones", []))}
    zone_links=spec.get("zone_links",[])
    require(isinstance(zone_links,list), "zone_links 必须为数组")
    for e in zone_links:
        require(isinstance(e,dict) and all(text_ok(e.get(k)) and e[k] in zones for k in ("from","to")), "区间线需要已有的分区 ID")
        require(type(e.get("dashed",True)) is bool,"区间线的 dashed 须为布尔值")
        l,t,w,h=zones[e["from"]]["rect"]
        u,v,p,q=zones[e["to"]]["rect"]
        require(abs(l+w/2-u-p/2)<.00001 and v>t+h,"区间线仅用于上下对齐且留有间隔的分区")
        e["points"]=[(l+w/2,t+h),(u+p/2,v)]
    nodes, rects = {}, {}
    for i, n in enumerate(spec["nodes"]):
        nid = n.get("id")
        require(text_ok(nid) and nid not in nodes and text_ok(n.get("label")), f"nodes[{i}] 缺少 ID、名称或 ID 重复")
        role=n.get("role")
        if role is None:
            label=n["label"].replace(" ","").lower()
            if n.get("is_fw") or n.get("icon") in ("firewall_brick","ngfw_wall_red","ngfw","firewall","防火墙","下一代防火墙") or "防火墙" in label or label in ("fw","ngfw"):
                role="firewall"
            elif n.get("icon") in ("core_switch","核心交换机","核心交换") or "核心交换" in label:
                role="core"
            else:
                role="node"
        require(role in ("node","firewall","core"),f"{nid} role 仅可用 node、core、firewall")
        n["role"]=role
        lines=n["label"].splitlines()
        n.setdefault("w", max(1.25,round(max(map(length_units,lines))*.177+.18,3)))
        require(type(n.get("bus",False)) is bool, f"{nid} bus 应为布尔值")
        if n.get("bus"):
            n.update(show_icon=False)
            n.setdefault("h",.032)
        if not text_mode and not n.get("bus") and n.get("show_icon",True):
            icon=find_icon(n.get("icon",n["label"]),lib,cfg)
            if icon:paths[nid]=icon
            else:
                missing.append(nid)
                warn.append(nid+" 未找到图标，保留带框名称")
        n.setdefault("h",max(.90 if nid in paths and layout=="icon_above_label" else .48,.235*len(lines)+.18))
        require(vector([n.get(k) for k in "xywh"], 4) and n["w"] >= .26 and n["h"] >= (.01 if n.get("bus") else .18),
                f"{nid} 需要数字中心坐标 x、y 和有效尺寸 w、h")
        for k in ("is_fw", "generic", "allow_isolated", "highlight", "show_icon"):
            require(k not in n or type(n[k]) is bool, f"{nid} {k} 应为布尔值")
        require("icon" not in n or text_ok(n["icon"]), f"{nid} icon 须为名称")
        require("font_size" not in n or num(n["font_size"]) and 5 <= n["font_size"] <= 60, f"{nid} 字号无效")
        nodes[nid] = n
        l, t, r, b = rects[nid] = box(n)
        require(in_page(l, t) and in_page(r, b), f"{nid} 越出画布")
        if t < .67 or b > 8.52 and spec.get("footer"):
            warn.append(f"{nid} 靠近标题或页脚，请看预览")
        if any(overlap(rects[nid], c) for c in captions):
            warn.append(f"{nid} 与分区标题区域重叠")
    for (a, ra), (b, rb) in combinations(rects.items(), 2):
        require(not overlap(ra, rb), f"节点重叠 {a} / {b}，请移动或缩小节点")
    for e in zone_links:
        require(not any(collides(segment(*e["points"]),r) for r in rects.values()),"区间线穿过节点")
    linked, taken, routes = set(), [], []
    for i, e in enumerate(spec.get("edges", [])):
        a, b = e.get("from"), e.get("to")
        tag = f"edges[{i}] {a}→{b}"
        require(text_ok(a) and text_ok(b) and a in nodes and b in nodes and a != b, f"{tag} 节点未定义或自连")
        kind = e.get("kind", "bypass" if e.get("dashed") else "main")
        e["kind"]=kind
        require(isinstance(kind, str) and kind in KINDS, f"{tag} 未知 kind，可用 {', '.join(KINDS)}")
        require(e.get("arrow", "none") in ("none", "start", "end", "both"), f"{tag} arrow 无效")
        require("dashed" not in e or type(e["dashed"]) is bool, f"{tag} dashed 应为布尔值")
        require("width" not in e or num(e["width"]) and .1 <= e["width"] <= 12, f"{tag} 线宽无效")
        require("label" not in e or text_ok(e["label"]), f"{tag} label 无效")
        require("label_at" not in e or (vector(e["label_at"], 2) and in_page(*e["label_at"])), f"{tag} label_at 越界")
        for k in ("from_side", "to_side"):
            require(k not in e or e[k] in SIDES, f"{tag} {k} 无效")
        dashed = e.get("dashed", False)
        if "points" not in e:
            pts = auto_route(nodes[a], nodes[b], list(rects.values()), taken, dashed, captions,
                             e.get("from_side"), e.get("to_side"))
            require(pts, f"{tag} 没有找到避开设备的路径，请调位置或给出正交 points")
            e["points"] = pts
        pts, anchors = normalize_points(e, nodes[a], nodes[b], tag)
        e["points"] = pts
        for p, q in zip(pts, pts[1:]):
            line = segment(p, q)
            for nid, rect in rects.items():
                require(not collides(line, rect), f"{tag} 穿过节点 {nid}，请调整路径")
            if any(collides(line, c) for c in captions):
                warn.append(f"{tag} 可能穿过分区标题")
            for old, d, ref in taken:
                if d != dashed and same_track(line, old):
                    warn.append(f"虚实线重叠 {tag} / {ref}")
            taken.append((line, dashed, tag))
        linked.update((a, b))
        routes.append(anchors)
    isolated = sorted(set(nodes)-linked)
    blocked = [x for x in isolated if not nodes[x].get("allow_isolated") and len(nodes)>1]
    require(not blocked, f"孤立节点 {blocked}。请核对原图，确认确实独立时显式设 allow_isolated=true，不要补造连线")
    return dict(style=style_key,icon_library=lib,text_node_frame=True,icon_hits=len(paths),fallback_nodes=missing,
                zones=len(zone_ids),nodes=len(nodes),edges=len(routes),zone_links=len(zone_links),
                text_rectangles=sum(not n.get("bus") for n in nodes.values())-len(paths),
                framed_nodes=sum(not n.get("bus") for n in nodes.values()),
                isolated=isolated,warnings=list(dict.fromkeys(warn)),uncertainties=questions),paths,routes
