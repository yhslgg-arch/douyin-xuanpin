#!/usr/bin/env python3
"""类目管理：看星图有哪些类目能加、加一个、去掉一个。

  python3 scripts/cats.py                 列出所有能加的类目和榜单（✓ 是已经在工作台里的）
  python3 scripts/cats.py add 母婴宠物      加类目，自动挑最合适的榜（有带货榜用带货榜）
  python3 scripts/cats.py add 美食 --board 涨粉黑马榜   指定用哪个榜
  python3 scripts/cats.py remove 服装配饰   从工作台去掉一个类目

改动写在 data/cats.json。加完跑：python3 scripts/pull.py 新类目名 && python3 scripts/build.py
榜单目录第一次要拉一次（$0.001），之后读缓存。
"""
import json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pull

# 电商类目（星图「品牌种草」系列榜），按选品价值排：带货榜 > 高潜榜 > 投流榜 > 其他
SHOP = {4: '带货榜', 6: '高潜榜', 5: '投流榜', 1: '品牌优选榜', 2: 'A3种草榜', 3: '看后搜榜'}
# 内容类目（按达人内容分），没有带货榜，用头部达人或涨粉黑马反查他们近 7 天的带货视频
CONTENT = {18: '头部必选榜', 17: '涨粉黑马榜'}
SKIP = {'不限', '未分类'}
ALIAS = {'3C及电器': '3C电器'}   # 默认配置里用的短名


def catalog():
    f = pull.RAW / 'catalog.json'
    if not f.exists():
        print('第一次用，先拉星图榜单目录（$0.001）…')
        pull.call('get_ranking_list_catalog', {}, 'catalog.json')
    return json.loads(f.read_text())['data']['catalog']


def options():
    """{类目名: [(code, version, qualifier_id, 榜单名, 分组), ...]}，按优先级排好"""
    cat, out = catalog(), {}
    for group, boards in (('电商类目', SHOP), ('内容类目', CONTENT)):
        for code, bname in boards.items():
            seen = set()
            for x in cat.get(str(code), []):
                if str(x['period']) != '7' or x['qualifier'] in SKIP: continue
                name = ALIAS.get(x['qualifier'], x['qualifier'])
                if group == '内容类目' and name in out and out[name][0][4] == '电商类目':
                    name += '（内容）'
                if (name, code) in seen: continue
                seen.add((name, code))
                out.setdefault(name, []).append((code, x['version'], str(x.get('qualifier_id') or x['qualifier']), bname, group))
    return out


def load_extra():
    f = pull.ROOT / 'data' / 'cats.json'
    return (json.loads(f.read_text()) if f.exists() else {}), f


def main():
    args = sys.argv[1:]
    opts = options()
    if not args or args[0] == 'list':
        cur = pull.CATS
        for group in ('电商类目', '内容类目'):
            print(f'\n== {group}' + ('（星图品牌种草榜，有带货榜的优先用带货榜）' if group == '电商类目' else '（按达人内容分，用头部达人反查带货视频）'))
            for name, bs in opts.items():
                if bs[0][4] != group: continue
                mark = f'✓ 已加，用{cur[name][3]}' if name in cur else ' '
                print(f'  {name:<10} {" / ".join(b[3] for b in bs):<40} {mark}')
        print('\n加类目：python3 scripts/cats.py add 类目名 [--board 榜单名]')
        return
    cmd, name = args[0], (args[1] if len(args) > 1 else '')
    extra, f = load_extra()
    if cmd == 'add':
        if name not in opts:
            sys.exit(f'星图里没有「{name}」。能加的：{"、".join(opts)}')
        bs = opts[name]
        if '--board' in args:
            want = args[args.index('--board') + 1]
            bs = [b for b in bs if b[3] == want] or sys.exit(f'「{name}」没有{want}，能用的：{"、".join(b[3] for b in opts[name])}')
        code, ver, qid, bname, group = bs[0]
        extra[name] = [qid, code, ver, bname]
        f.write_text(json.dumps(extra, ensure_ascii=False, indent=1))
        n = 100 if group == '内容类目' else 70
        print(f'已加：{name}（星图{bname}）。拉数据约 ${0.008 + n * 0.002:.2f}：')
        print(f'  python3 scripts/pull.py {name} && python3 scripts/build.py')
    elif cmd == 'remove':
        if name not in pull.CATS:
            sys.exit(f'工作台里没有「{name}」')
        extra[name] = None      # 写 null 表示把默认类目也关掉
        f.write_text(json.dumps(extra, ensure_ascii=False, indent=1))
        print(f'已去掉：{name}。跑 python3 scripts/build.py 更新网页')
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
