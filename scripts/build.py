#!/usr/bin/env python3
"""汇总：data/raw → data/workbench.json → index.html（单文件，数据内嵌）

没有 data/raw（比如刚下载的仓库）时，直接用现有 data/workbench.json 生成页面。
"""
import json, os, sys, pathlib, shutil, datetime
REF = os.environ.get('GLASSER_REF', 'https://app.glasser.ai/r/QY5TXUJQ')
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from pull import CATS, RAW, ROOT, weeks


def load(p):
    try: return json.loads(pathlib.Path(p).read_text())
    except Exception: return None

def yuan(v):
    try: return round(int(v) / 1000, 2)
    except Exception: return None

def num(v):
    try: return float(v)
    except Exception: return 0.0


def aggregate():
    W = weeks()
    compare = load(ROOT / 'data' / 'compare.json') or {}
    out = {'weeks': W, 'generated': datetime.date.today().isoformat(), 'cats': {}}
    for c, (qid, code, ver, board) in CATS.items():
        weekly = {w: sorted(((load(RAW / f'rank_{c}_{w}.json') or {}).get('data') or {}).get('authors') or [], key=lambda a: int(a['rank'])) for w in W}
        latest, prev = weekly[W[-1]], weekly[W[-2]]
        if not latest:
            continue
        prev_ids = {a['star_id'] for a in prev}
        on = {}
        for w in W:
            for a in weekly[w]: on[a['star_id']] = on.get(a['star_id'], 0) + 1
        authors, videos, prods = [], [], {}
        for a in latest:
            at = a['attribute_datas']
            authors.append({'rank': int(a['rank']), 'id': a['star_id'], 'name': at.get('nick_name'), 'fans': int(at.get('follower') or 0),
                            'gmv': at.get('gmv'), 'gpm': at.get('gpm'), 'order_rate': num(at.get('item_order_rate')), 'tag': at.get('v2_first_tag_name'),
                            'new': a['star_id'] not in prev_ids, 'old_rank': int(a.get('old_rank') or 0), 'weeks_on': on.get(a['star_id'], 1)})
            for v in (((load(RAW / f'vid_{a["star_id"]}.json') or {}).get('data') or {}).get('video_list') or []):
                st = v['item_stats']; s = st.get('stats') or {}; pl = v.get('prod_list') or []
                rec = {'id': st.get('id'), 'title': st.get('title'), 'author': at.get('nick_name'), 'url': f"https://www.douyin.com/video/{st.get('id')}",
                       'create': int(st.get('create_time') or 0), 'play': int(s.get('watch_cnt') or 0), 'like': int(s.get('like_cnt') or 0),
                       'comment': int(s.get('comment_cnt') or 0), 'share': int(s.get('share_cnt') or 0), 'finish': s.get('finish_rate'),
                       'pay': num(v.get('item_pay_amt')), 'pay_range': v.get('item_pay_amt_range') or '', 'prods': [p['prod_name'] for p in pl]}
                videos.append(rec)
                for p in pl:
                    e = prods.setdefault(p['prod_name'], {'name': p['prod_name'], 'img': p.get('prod_img'), 'price': yuan(p.get('prod_price')),
                                                          'market': yuan(p.get('market_price')), 'cat': p.get('industry_category'),
                                                          'pay': 0.0, 'videos': 0, 'play': 0, 'authors': set(), 'pay_range': ''})
                    e['videos'] += 1; e['play'] += rec['play']; e['authors'].add(at.get('nick_name'))
                    if len(pl) == 1:
                        e['pay'] += rec['pay']; e['pay_range'] = rec['pay_range'] or e['pay_range']
                    e['price'] = e['price'] or yuan(p.get('prod_price'))
        plist = []
        for e in prods.values():
            e['authors'] = sorted(x for x in e['authors'] if x); e.update(compare.get(e['name'], {})); plist.append(e)
        plist.sort(key=lambda e: (e['pay'], e['play']), reverse=True)
        videos.sort(key=lambda v: v['play'], reverse=True)
        out['cats'][c] = {'board': board, 'qualifier': qid, 'authors': authors, 'videos': videos, 'products': plist, 'stats': {
            'authors': len(latest), 'new_in_top20': sum(1 for a in latest[:20] if a['star_id'] not in prev_ids),
            'overlap_prev': len({a['star_id'] for a in latest} & prev_ids), 'prev_authors': len(prev),
            'videos': len(videos), 'videos_with_prod': sum(1 for v in videos if v['prods']), 'products': len(plist),
            'pay_total': round(sum(v['pay'] for v in videos))}}
    return out


def main():
    wb = ROOT / 'data' / 'workbench.json'
    if RAW.exists() and any(RAW.glob('rank_*.json')):
        data = aggregate()
        old = load(wb) or {}
        for k in ('cost',):
            if k in old and k not in data: data[k] = old[k]
        wb.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    else:
        data = load(wb) or load(pathlib.Path(__file__).resolve().parent.parent / 'data' / 'workbench.json')
        if not data: sys.exit('没有 data/raw，也没有 data/workbench.json。先跑 python3 scripts/pull.py')
    # 「设置」里加类目的下拉框：有榜单目录缓存就现算，没有就用仓库里存的那份
    try:
        import cats
        if (RAW / 'catalog.json').exists():
            data['options'] = {k: [[b[3], b[4]] for b in v] for k, v in cats.options().items()}
    except Exception:
        pass
    if 'options' not in data:
        for f in (ROOT / 'data' / 'catalog_options.json', pathlib.Path(__file__).resolve().parent.parent / 'data' / 'catalog_options.json'):
            if f.exists():
                data['options'] = json.loads(f.read_text()); break
    tpl = (pathlib.Path(__file__).resolve().parent / 'template.html').read_text()
    html = tpl.replace('/*__DATA__*/null', json.dumps(data, ensure_ascii=False).replace('</', '<\\/')).replace('__REF__', REF)
    (ROOT / 'index.html').write_text(html)
    sk = ROOT / 'skill' / 'douyin-xuanpin'
    if sk.exists():   # 仓库里构建时，顺手把网页、脚本、示例数据同步进 Skill
        (sk / 'assets' / '抖音选品台.html').write_text(html)
        (sk / 'data').mkdir(exist_ok=True)
        for f in ('glasser_api.py', 'pull.py', 'compare.py', 'build.py', 'cats.py', 'template.html'):
            shutil.copy(ROOT / 'scripts' / f, sk / 'scripts' / f)
        for f in ('workbench.json', 'picks.json', 'catalog_options.json'):
            if (ROOT / 'data' / f).exists(): shutil.copy(ROOT / 'data' / f, sk / 'data' / f)
    for c, v in data['cats'].items():
        print(c, v['stats'])
    print('已生成', ROOT / 'index.html')


if __name__ == '__main__':
    main()
