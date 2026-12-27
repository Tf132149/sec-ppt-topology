#!/usr/bin/env python3
"""Turn a topology spec into editable PowerPoint shapes. Only Python's standard library is used."""
import argparse,json,sys,os,io,math,tempfile
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
from topology import validate, read_json, require, length_units, box, ports, overlap, distance, KINDS, styles, list_icon_libraries, style_choice, normalize_icon_library

BASE=Path(__file__).resolve().parent.parent

PAIRS = [
    ('#E9F2FF', '#205EA8'), ('#E8F6F6', '#006F72'), ('#F3EFFE', '#6740AA'),
    ('#FFF2E2', '#9B500A'), ('#E7EBFE', '#384AA6'), ('#FFECEF', '#A43354'),
    ('#EBF6EF', '#247152'), ('#F0EFFE', '#5B4AA3'), ('#E8F5FA', '#1A6683')
]


def esc(s):return escape(str(s),{'"':'&quot;',"'":'&apos;'})
def emu(v):return round(v*914400)
def solid(c):return '<a:solidFill><a:srgbClr val="'+c+'"/></a:solidFill>' if c else '<a:noFill/>'
def xf(x,y,w,h,flags=''):
    return f'<a:xfrm{flags}><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
def line(c,weight,dash=False,arrows=''):
    if not c:return '<a:ln><a:noFill/></a:ln>'
    pattern='<a:prstDash val="dash"/>' if dash else ''
    return f'<a:ln w="{round(weight*12700)}">{solid(c)}{pattern}{arrows}</a:ln>'
def words(label,size,ink,bold,left,pad):
    if not label:return ''
    txt=f'<p:txBody><a:bodyPr anchor="ctr" wrap="square" tIns="0" bIns="0" lIns="{emu(pad)}" rIns="{emu(.025 if left else pad)}"><a:noAutofit/></a:bodyPr><a:lstStyle/>'
    for row in label.splitlines():
        txt+=f'<a:p><a:pPr algn="{"l" if left else "ctr"}"><a:lnSpc><a:spcPct val="104000"/></a:lnSpc><a:spcBef><a:spcPts val="0"/></a:spcBef><a:spcAft><a:spcPts val="0"/></a:spcAft></a:pPr><a:r><a:rPr sz="{round(size*100)}" b="{int(bold)}" lang="zh-CN">{solid(ink)}<a:latin typeface="Microsoft YaHei"/><a:ea typeface="Microsoft YaHei"/></a:rPr><a:t>{esc(row)}</a:t></a:r></a:p>'
    return txt+'</p:txBody>'
def slide_xml(spec,report,paths,routes,media):
    key=report["style"]
    theme=styles()[key]
    c=lambda k:theme[k].lstrip("#")
    PALETTE={k:[v.lstrip("#") for v in vals] for k,vals in theme["text_boxes"].items()}
    LINKS={k:c(k) for k in ("link_main","link_sub","link_bypass")}
    pictures={}
    area_colors=[]
    layers=[[],[],[]]
    count=1
    def uid():
        nonlocal count
        count+=1
        return count
    def shape(name,x,y,w,h,bg=None,stroke=None,weight=.65,radius=0,text='',size=11.5,ink='074940',bold=True,left=False,pad=.02,layer=0,geom='rect',dash=False):
        i=uid()
        adjust=''
        if radius:
            geom='roundRect'
            adjust=f'<a:gd name="adj" fmla="val {round(100000*min(.25,radius/min(w,h)))}"/>'
        is_text=' txBox="1"' if text and not bg else ''
        layers[layer].append(f'<p:sp><p:nvSpPr><p:cNvPr id="{i}" name="{esc(name)}"/><p:cNvSpPr{is_text}/><p:nvPr/></p:nvSpPr><p:spPr>{xf(x,y,w,h)}<a:prstGeom prst="{geom}"><a:avLst>{adjust}</a:avLst></a:prstGeom>{solid(bg)}{line(stroke,weight,dash)}<a:effectLst/></p:spPr>{words(text,size,ink,bold,left,pad)}</p:sp>')
        return i
    warn=report['warnings'].append
    title=spec.get('title','网络安全拓扑图')
    tag=spec.get("_comparison")
    brand=spec.get("logo_text","")
    tw=8.85 if tag else (12.0 if brand else 15.34)
    if tag:
        shape("Comparison style",8.98,.105,2.2,.48,text=tag["style"],size=14,ink=c("title_color"))
        shape("Comparison library",11.24,.105,3.04,.48,text=tag["library"],size=11.5,ink=c("text"))
        shape("Page",14.45,.105,1.36,.48,text=tag["page"],size=12,ink=c("accent"))
    elif brand:
        shape("Brand",12.5,.105,3.21,.48,text=brand,size=11,ink=c("muted"))
    if title:
        sz=min(22,tw*68/max(1,length_units(title)))
        if sz<13:warn('请缩短页标题')
        shape('Title',.23,.07,tw,.59,text=title,size=max(13,sz),ink=c('title_color'),left=True)
    if spec.get('footer'):
        w=11.4 if spec.get('line_key') else 15.5
        fs=min(10,w*68/max(1,length_units(spec['footer'])))
        if fs<8:warn('请缩短页脚')
        shape('Footer',.24,8.55,w,.33,text=spec['footer'],size=max(7,fs),ink=c('muted'),bold=False,left=True)
    for j,label in enumerate(spec.get('line_key',[])):
        x=12.02+j*1.97
        shape('Legend sample '+str(j),x,8.73,.42,.001,stroke=c('link_bypass') if j else c('link_main'),weight=1.5,geom='line',dash=bool(j))
        shape('Legend text '+str(j),x+.52,8.53,1.28,.36,text=label,size=9.8,ink=c('muted'),left=True)
    zones={}
    for i,z in enumerate(spec.get('zones',[])):
        key=z.get('id',f'zone_{i+1}')
        x,y,w,h=z['rect']
        core=z.get('is_core')
        theme_id=report["style"]
        bg=c("core_bg" if core else "zone_bg")
        sy=y+h-.335 if z.get("caption_position")=="bottom" else y
        ink=c("band")
        indent=.14
        if theme_id=="jade_space":
            zones[key]=shape("Zone "+key,x,y,w,h,bg,"83C9BA" if core else None,radius=.13)
            shape("Accent "+key,x+.135,sy+.097,.05,.181,c("accent"),radius=.02)
            indent=.254
        elif theme_id=="navy_band":
            zones[key]=shape("Zone "+key,x,y,w,h,bg,c("zone_border"))
            barw=w
            if core and w>length_units(z["name"])*.18+.58:
                shape("Band base "+key,x,sy,w,.335,"CFE3FF")
                barw=.38+length_units(z["name"])*.18
            shape("Band "+key,x,sy,barw,.335,c("accent" if core else "band"))
            ink="FFFFFF"
        elif theme_id=="amber_night":
            zones[key]=shape("Zone "+key,x,y,w,h,bg,c("accent" if core else "zone_border"),.82)
            shape("Accent "+key,x,sy+(.318 if sy>y else 0),min(.41,w*.4),.026,c("accent"))
        else:
            shade,accent=PAIRS[i%len(PAIRS)]
            ink=accent[1:]
            area_colors.append((x,y,x+w,y+h,ink))
            zones[key]=shape("Zone "+key,x,y,w,h,shade[1:],radius=.11)
            if w>1.8:
                shape("Index "+key,x+.075,sy+.012,.40,.31,text=f"{i+1:02d}",size=10.6,ink=ink)
                shape("Separator "+key,x+.489,sy+.097,.014,.162,ink)
                indent=.565
        sz=min(12.3,(w-indent-.085)*68/max(1,length_units(z["name"])))
        if sz<9:warn(key+" 分区标题过长")
        shape("Zone label "+key,x+indent-.02,sy+.003,w-indent-.04,.33,text=z["name"],size=max(7,sz),ink=ink,left=True)
    ids={};points={};rects=[]
    for n in spec['nodes']:
        label,k,w,h=n['label'],n['id'],n['w'],n['h']
        if n.get('bus'):
            ids[k]=shape('Bus '+k,n['x']-w/2,n['y']-h/2,w,h,c('link_main'),layer=2)
            points[k]=ports(n);rects.append(box(n))
            continue
        role=n['role']
        bg,bd,ink=PALETTE[role]
        rows=label.splitlines()
        if role=="node":
            for l,t,r,b,color in area_colors:
                if l<=n["x"]<=r and t<=n["y"]<=b:
                    bd,ink=color,color
                    break
        if k in paths:
            points[k]=ports(n);rects.append(box(n))
            left=n["x"]-w/2;top=n["y"]-h/2
            path=paths[k]
            if path not in media:media[path]=f"image{len(media)+1}.png"
            if path not in pictures:pictures[path]=f"rId{len(pictures)+2}"
            data=path.read_bytes()
            iw,ih=[int.from_bytes(data[j:j+4],"big") for j in (16,20)]
            group=ids[k]=uid()
            stacked=spec["node_layout"]=="icon_above_label"
            if stacked:
                tw=w
                inset=min(.065,h*.074)
                fs=min(n.get("font_size",min(13,10+max(0,h-.68)*4)),(w-.09)*68/max(1,max(map(length_units,rows))))
                th=fs*1.36*len(rows)/72
                avail=h-th-2*inset-min(.036,h*.04)
                require(avail>.08 and fs>=6.5,k+" 图片文字空间不足")
                scale=min(avail/ih,(w-2*inset)/iw)
                pw,ph=iw*scale,ih*scale
                px,py=left+(w-pw)/2,top+inset+(avail-ph)/2
                tx,ty=left,top+h-th-inset
            else:
                side=min(h*.82,w*.33,.68)
                scale=min(side/iw,side/ih)
                pw,ph=iw*scale,ih*scale
                px,py=left+.05+(side-pw)/2,top+(h-ph)/2
                tw,th=w-side-.08,h
                tx,ty=left+side+.08,top
                fs=min(n.get("font_size",11.5),(tw-.05)*68/max(1,max(map(length_units,rows))),h*51/len(rows))
                require(fs>=6.5,k+" 图片文字空间不足")
            shape("Frame "+k,left,top,w,h,bg,bd,1.10 if role=="firewall" else .95,layer=2)
            content=layers[2].pop()
            if (report["style"]=="amber_night" or role=="core") :
                shape("Contrast "+k,px,py,pw,ph,"F4FAFF",radius=.04,layer=2)
                content+=layers[2].pop()
                px+=.05*pw;py+=.05*ph;pw*=.9;ph*=.9
            content+=f'<p:pic><p:nvPicPr><p:cNvPr id="{uid()}" name="Icon {esc(k)}"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="{pictures[path]}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr>{xf(px,py,pw,ph)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'
            shape("Label "+k,tx,ty,tw,th,text=label,size=fs,ink=ink,bold=True,layer=2)
            content+=layers[2].pop()
            trans=xf(left,top,w,h).replace("</a:xfrm>",f'<a:chOff x="{emu(left)}" y="{emu(top)}"/><a:chExt cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>')
            layers[2].append(f'<p:grpSp><p:nvGrpSpPr><p:cNvPr id="{group}" name="Node {esc(k)}"/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr>{trans}</p:grpSpPr>{content}</p:grpSp>')
            continue
        h=min(h,n.get('font_size',11.5)*1.44*len(rows)/72+(.204 if role=='core' else .142))
        size=n.get('font_size',min(11.5,(w-2*min(.045,w*.062))*68/max(1,max(map(length_units,rows))),h*51/len(rows)))
        require(size>=6.5 and size*max(map(length_units,rows))<=(w-.06)*72+.2 and size*len(rows)*1.30<=h*72+.2,k+' 文字超出方框，请增大 w 或 h，或手动分行')
        if size<8.5:warn(k+' 字号偏小，请加宽节点或分行')
        visible=dict(n,h=h)
        points[k]=ports(visible);rects.append(box(visible))
        ids[k]=shape('Node '+k,n['x']-w/2,n['y']-h/2,w,h,bg,bd,1.10 if role=='firewall' else .95,text=label,size=size,ink=ink,pad=min(.045,w*.062),layer=2)
    def connect(path,src,dst,a,b,e,name,first=True,last=True):
        x,y=path[0];u,v=path[-1]
        k=len(path)-1
        if k>5 or k>1 and (abs(x-u)<.00001 or abs(y-v)<.00001):
            for j,(m,n) in enumerate(zip(path,path[1:])):
                end=dst if j==k-1 else shape('Turn '+name+str(j),n[0],n[1],.000001,.000001,layer=1)
                connect([m,n],src,end,a if j==0 else 0,b if j==k-1 else 0,e,name+'.'+str(j),j==0,j==k-1)
                src=end
            return
        vertical=k>1 and abs(path[1][0]-x)<.000001
        dx,dy=(v-y,x-u) if vertical else (u-x,v-y)
        flags=(' flipH="1"' if dx<0 else '')+(' flipV="1"' if dy<0 else '')+(' rot="5400000"' if vertical else '')
        trans=xf((x+u-abs(dx))/2,(y+v-abs(dy))/2,abs(dx),abs(dy),flags)
        geom='line' if k==1 else 'bentConnector'+str(k)
        adj=''
        for j in range(1,k-1):
            axis=(j-1+int(vertical))%2
            ratio=(path[j][axis]-path[0][axis])/(path[-1][axis]-path[0][axis])
            adj+=f'<a:gd name="adj{j}" fmla="val {round(ratio*100000)}"/>'
        tips=''
        if first and e.get('arrow') in ('both','start'):tips+='<a:headEnd type="triangle"/>'
        if last and e.get('arrow') in ('both','end'):tips+='<a:tailEnd type="triangle"/>'
        dash=e.get('dashed',False)
        stroke=line(LINKS[KINDS[e.get('kind','main')]],e.get('width',1.22 if dash else 1.25),dash,tips)
        layers[1].append(f'<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="{uid()}" name="{esc(name)}"/><p:cNvCxnSpPr><a:stCxn id="{src}" idx="{a}"/><a:endCxn id="{dst}" idx="{b}"/></p:cNvCxnSpPr><p:nvPr/></p:nvCxnSpPr><p:spPr>{trans}<a:prstGeom prst="{geom}"><a:avLst>{adj}</a:avLst></a:prstGeom>{stroke}<a:effectLst/></p:spPr></p:cxnSp>')
    for i,(e,(a,b)) in enumerate(zip(spec.get('edges',[]),routes),1):
        src,dst=e['from'],e['to']
        path=list(e['points'])
        path[0]=points[src][a];path[-1]=points[dst][b]
        connect(path,ids[src],ids[dst],a,b,e,f'Link {i} {src} → {dst}')
        if e.get('label'):
            w=max(.35,length_units(e['label'])*9.5/72+.14);h=.22
            choices=[]
            for p,q in sorted(zip(path,path[1:]),key=lambda pq:-distance(*pq)):
                x,y=(p[0]+q[0])/2,(p[1]+q[1])/2
                choices.extend([(x,y-.145),(x,y+.145)] if abs(p[1]-q[1])<1e-6 else [(x+w/2+.04,y),(x-w/2-.04,y)])
            for x,y in ([e['label_at']] if 'label_at' in e else choices):
                r=(x-w/2,y-h/2,x+w/2,y+h/2)
                if r[0]>=0 and r[1]>=0 and r[2]<=16 and r[3]<=9 and not any(overlap(r,bb) for bb in rects):break
            else:raise ValueError(f'第 {i} 条链路文字没有空间，请指定 label_at 或移动节点')
            rects.append(r)
            shape('Link label '+str(i),r[0],r[1],w,h,text=e['label'],size=9,ink=c('text'),bold=False,layer=2)
    for j,e in enumerate(spec.get('zone_links',[])):
        connect(e['points'],zones[e['from']],zones[e['to']],2,0,dict(kind='bypass',dashed=e.get('dashed',True),width=1.5),'Zone link '+str(j+1))
    body=''.join(''.join(z) for z in layers)
    xml='<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><p:cSld><p:bg><p:bgPr>'+solid(c('bg'))+'<a:effectLst/></p:bgPr></p:bg><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>'+body+'</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>'
    root=ET.fromstring(xml)
    all_ids={n.get('id') for n in root.findall('.//{*}cNvPr')}
    links=root.findall('.//{*}cxnSp')
    require(len(all_ids)==count,'对象 ID 冲突')
    for link in links:
        for tag in ['stCxn','endCxn']:
            require(link.find('.//{*}'+tag).get('id') in all_ids,'连接符缺少端点')
    rects=sum(1 for sp in root.findall(".//{*}sp") if sp.find(".//{*}cNvPr").get("name","").startswith("Node ") and sp.find("./{*}spPr/{*}ln/{*}solidFill") is not None)
    require(rects==report["text_rectangles"],"方框数量不一致")
    groups=root.findall(".//{*}grpSp")
    for group in groups:
        frame=group.find("./{*}sp")
        require(frame is not None and frame.find("./{*}spPr/{*}prstGeom").get("prst")=="rect"
                and frame.find("./{*}spPr/{*}ln/{*}solidFill") is not None
                and group.find("./{*}pic") is not None and group.find(".//{*}t") is not None,"图片节点缺少外框、图标或名称")
    require(len(groups)+rects==report["framed_nodes"], "设备方框缺失")
    report["pptx"]={"image_frames":len(groups),"framed_nodes":len(groups)+rects,"connectors":len(links),"bound_both":len(links),"text_rectangles":rects,"pictures":len(root.findall(".//{*}pic"))}
    return xml,pictures


def render_many(pages):
    parts=json.loads(read_json(BASE/'assets/base.json'))
    for name in ("ppt/presentation.xml","ppt/_rels/presentation.xml.rels","[Content_Types].xml","ppt/slides/_rels/slide1.xml.rels"):
        require(name in parts,"缺失空白母版")
    rel0=parts["ppt/slides/_rels/slide1.xml.rels"]
    media={}
    ns="http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
    def append(part,tag,child):
        end="</"+tag+">"
        require(end in parts[part],"母版不完整")
        parts[part]=parts[part].replace(end,child+end)
    for i,page in enumerate(pages,1):
        xml,pics=slide_xml(*page,media)
        parts[f"ppt/slides/slide{i}.xml"]=xml
        rel=f"ppt/slides/_rels/slide{i}.xml.rels"
        parts[rel]=rel0
        for p,rid in pics.items():
            append(rel,"Relationships",f'<Relationship Id="{rid}" Type="{ns}image" Target="../media/{media[p]}"/>')
        if i>1:
            append("ppt/presentation.xml","p:sldIdLst",f'<p:sldId id="{255+i}" r:id="rId{20+i}"/>')
            append("ppt/_rels/presentation.xml.rels","Relationships",f'<Relationship Id="rId{20+i}" Type="{ns}slide" Target="slides/slide{i}.xml"/>')
            append("[Content_Types].xml","Types",f'<Override PartName="/ppt/slides/slide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>')
    if media and 'Extension="png"' not in parts["[Content_Types].xml"]:
        append("[Content_Types].xml","Types",'<Default Extension="png" ContentType="image/png"/>')
    data=io.BytesIO()
    with ZipFile(data,"w",ZIP_DEFLATED) as z:
        for k,v in parts.items():z.writestr(k,v.encode("utf8"))
        for p,name in media.items():z.writestr("ppt/media/"+name,p.read_bytes())
    return data.getvalue()

def render(spec,report,paths,routes):
    return render_many([(spec,report,paths,routes)])

def deps():
    return {"missing_core":[],"runtime":"Python 3.9+ standard library"}


def write_atomic(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        f = Path(tmp.name)
        try:
            tmp.write(data)
        except Exception:
            tmp.close()
            f.unlink(missing_ok=True)
            raise
    try:
        os.replace(f, path)
    finally:
        f.unlink(missing_ok=True)


def as_json(v):
    return json.dumps(v, ensure_ascii=False, indent=2, allow_nan=False)+"\n"


def selection(args):
    """An agent passes this job's answers. An interactive terminal asks one question at a time."""
    libraries = {row["id"]:row["中文名称"] for row in list_icon_libraries()}
    palettes = {k:v["name"] for k,v in styles().items()}
    for field, question, choices in (
        ("icon_library", "本次使用哪个图标库？", libraries),
        ("style", "本次使用哪种拓扑风格？", palettes),
    ):
        value = getattr(args, field)
        while True:
            if not value and sys.stdin.isatty():
                print(question, file=sys.stderr)
                for no, name in enumerate(choices.values(), 1):
                    print(f"  {no}. {name}", file=sys.stderr)
                try:
                    value = input().strip()
                except (EOFError, KeyboardInterrupt):
                    value = None
                    break
                if not value:
                    break
            if not value:
                break
            raw = value.strip()
            if raw in [str(j) for j in range(1, len(choices)+1)]:
                key = list(choices)[int(raw)-1]
            elif field == "icon_library":
                key = normalize_icon_library(raw)
            else:
                key = style_choice(raw,legacy=False)
            if key in choices:
                setattr(args, field, key)
                break
            if not sys.stdin.isatty():
                value = None
                break
            print("未识别，请按编号或名称选择。", file=sys.stderr)
            value = None
        if not value:
            wait = dict(ok=False, needs_input=field, question=question, choices=choices)
            if field == "style":
                wait["icon_library"] = args.icon_library
            return wait
    return None


def main():
    parser = argparse.ArgumentParser(description="网络拓扑 JSON → 可编辑 PPTX")
    modes = parser.add_mutually_exclusive_group()
    for name in ("check-deps", "list-libraries", "list-styles", "validate-only"):
        modes.add_argument("--"+name, action="store_true")
    parser.add_argument("--spec", type=Path)
    parser.add_argument("--out", type=Path, default=Path("output.pptx"))
    parser.add_argument("--style")
    parser.add_argument("--icon-library")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--resolved-spec", type=Path)
    parser.add_argument("--strict", action="store_true", help="有警告或待确认项时阻止出图")
    args = parser.parse_args()
    report_path = None
    result = {}
    try:
        if args.check_deps:
            info = deps()
            print(as_json(info), end="")
            return 3 if info["missing_core"] else 0
        if args.list_libraries or args.list_styles:
            print(as_json(list_icon_libraries() if args.list_libraries else
                          {k:v["name"] for k,v in styles().items()}), end="")
            return 0
        require(args.spec and args.spec.suffix.lower() == ".json", "请提供 --spec 拓扑 JSON。截图须先由能看图的智能体读取")
        waiting = selection(args)
        if waiting:
            print(as_json(waiting), end="")
            return 4
        targets = [p.resolve() for p in [args.spec, args.out, args.report, args.resolved_spec] if p]
        require(len(targets) == len(set(targets)), "输入、PPTX、报告和展开后的 JSON 路径必须各不相同")
        require(args.out.suffix.lower() == ".pptx", "输出后缀须为 .pptx")
        require(all(p.suffix.lower()==".json" for p in [args.report, args.resolved_spec] if p), "报告与展开文件须为 .json")
        report_path = args.report
        spec = json.loads(read_json(args.spec))
        if isinstance(spec,dict):spec.pop("_comparison",None)
        result, paths, routes = validate(spec, args.style, args.icon_library)
        payload = render(spec, result, paths, routes)
        if args.strict:
            require(not result["warnings"] and not result["uncertainties"], "严格模式下请先处理警告和待确认项")
        if args.resolved_spec:
            write_atomic(args.resolved_spec, as_json(spec).encode("utf8"))
        if not args.validate_only:
            write_atomic(args.out, payload)
            result["output"] = str(args.out)
        result["ok"] = True
        status = 0
    except Exception as exc:
        result.update(ok=False, error=f"{type(exc).__name__}  {exc}")
        status = 3 if isinstance(exc, ImportError) else 2
    if report_path:
        try:
            write_atomic(report_path, as_json(result).encode("utf8"))
        except OSError as exc:
            result.update(ok=False, error=f"写入报告失败  {exc}")
            status = 2
    print(as_json(result), end="")
    return status


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
