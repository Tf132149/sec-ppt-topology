#!/usr/bin/env python3
"""Batch export of user-confirmed choices in style-major order, one diagram per slide."""
import argparse
import copy
import json
from pathlib import Path
import sys
from generate_topology import as_json, render_many, write_atomic
from topology import (list_icon_libraries, normalize_icon_library, read_json, require, style_choice, styles, validate)


def options(value, choices, is_library):
    if not value:
        return []
    if value.strip().lower() in ('all','全部','都有','全选','都看'):
        return list(choices)
    out=[]
    for v in value.replace('，',',').replace('、',',').split(','):
        v=v.strip()
        if v.isdecimal() and 1<=int(v)<=len(choices):
            key=list(choices)[int(v)-1]
        elif is_library:
            key=normalize_icon_library(v)
        else:
            key=style_choice(v,legacy=False)
        require(key in choices, '无法识别选项 '+v)
        if key not in out:
            out.append(key)
    return out


def run(args):
    libs={r['id']:r['中文名称'] for r in list_icon_libraries()}
    templates={k:r['name'] for k,r in styles().items()}
    for item,choices,q in [('icon_libraries',libs,'本次使用哪些图标库？'),('styles',templates,'本次使用哪些拓扑风格？')]:
        value=getattr(args,item)
        if not value and sys.stdin.isatty():
            print(q,file=sys.stderr)
            for i,label in enumerate(choices.values(),1):
                print(f'{i}. {label}',file=sys.stderr)
            try:
                value=input('用逗号分隔编号，或输入 all\n')
            except EOFError:
                value=None
        if not value:
            message=dict(ok=False,needs_input=item,question=q,choices=choices)
            if item=='styles':
                message['icon_libraries']=args.icon_libraries
            print(as_json(message),end='')
            return 4
        setattr(args,item,options(value,choices,item=='icon_libraries'))
    require(args.spec.suffix.lower()=='.json' and args.out.suffix.lower()=='.pptx','请提供 JSON 输入和 PPTX 输出')
    files=[p.resolve() for p in [args.spec,args.out,args.report] if p]
    require(len(files)==len(set(files)), '输入、报告与输出须使用不同路径')
    require(not args.report or args.report.suffix.lower()=='.json','报告须为 JSON')
    raw=json.loads(read_json(args.spec))
    require(isinstance(raw,dict), '拓扑数据须为 JSON 对象')
    # Reserve the same node envelope in all combinations, including text only.
    if any(lib!='compact_label' for lib in args.icon_libraries):
        stacked=raw.get('node_layout','icon_above_label')=='icon_above_label'
        for n in raw.get('nodes',[]):
            if isinstance(n,dict) and not n.get('bus'):
                n.setdefault('h',1.0 if stacked and n.get('show_icon',True) else .56)
    total=len(args.styles)*len(args.icon_libraries)
    pages=[]
    for style in args.styles:
        for lib in args.icon_libraries:
            spec=copy.deepcopy(raw)
            index=len(pages)+1
            spec['_comparison']={'style':templates[style].split('（')[0],
                                 'library':libs[lib].split('＋')[0],
                                 'page':f'{index:02d} / {total:02d}'}
            result=validate(spec,style,lib)
            result[0]['page']=index
            pages.append((spec,*result))
    payload=render_many(pages)
    reports=[page[1] for page in pages]
    if args.strict:
        require(not any(r['warnings'] or r['uncertainties'] for r in reports),'严格模式下请先处理警告及待确认项')
    summary={'ok':True,'slides':total,'output':str(args.out),'pages':reports}
    write_atomic(args.out,payload)
    if args.report:
        write_atomic(args.report,as_json(summary).encode('utf8'))
    print(as_json(summary),end='')
    return 0


def main():
    parser=argparse.ArgumentParser(description='多种风格与图标库交叉对比。先问图标库，再问风格。')
    parser.add_argument('--spec',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--report',type=Path)
    parser.add_argument('--icon-libraries')
    parser.add_argument('--styles')
    parser.add_argument('--strict',action='store_true')
    try:
        return run(parser.parse_args())
    except Exception as exc:
        print(as_json({'ok':False,'error':str(exc)}),end='')
        return 3 if isinstance(exc,ImportError) else 2


if __name__=='__main__':
    if hasattr(sys.stdout,'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
