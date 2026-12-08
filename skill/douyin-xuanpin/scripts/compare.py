#!/usr/bin/env python3
"""比价：对 data/picks.json 里的商品，查 1688 同类货源价、Amazon 和 TikTok Shop 美国站售价（全部经 Glasser）。

picks.json 格式：{"商品名开头几个字": ["英文短名", "1688 搜索词", "英文搜索词"], ...}
商品名开头要能对上工作台里的商品名。每个商品三次调用，约 $0.057。
用法：python3 scripts/compare.py [英文短名 ...] [--estimate]   不写短名就比全部
"""
import json, os, sys, pathlib, statistics
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import glasser_api as g

ROOT = g.ROOT
CMP = ROOT / 'data' / 'raw' / 'cmp'; CMP.mkdir(parents=True, exist_ok=True)
TASK = os.environ.get('GLASSER_TASK') or None
FRESH = os.environ.get('FRESH') == '1'
USD_CNY = float(os.environ.get('USD_CNY', '7.2'))
spent = 0.0


def call(p, e, inp, out):
    global spent
    f = CMP / out
    if not FRESH and f.exists() and f.stat().st_size > 50:
        return json.loads(f.read_text())
    try:
        d, c = g.run(p, e, inp, task_id=TASK, fresh=FRESH)
    except Exception as ex:
        print('  失败', e, str(ex)[:200]); return None
    spent += c
    f.write_text(json.dumps(d, ensure_ascii=False))
    return d


def items(d):
    if isinstance(d, list): return d
    try: return d['output']['data']['items']
    except Exception: pass
    try: return d['data']['items']
    except Exception: return []


def median_pick(rows, key):
    rows = [r for r in rows if isinstance(r.get(key), (int, float)) and r[key] > 0]
    if not rows: return None, None
    m = statistics.median(r[key] for r in rows)
    return round(m, 2), min(rows, key=lambda r: abs(r[key] - m))


def main():
    pf = ROOT / 'data' / 'picks.json'
    if not pf.exists(): pf = g.SCRIPT_DIR.parent / 'data' / 'picks.json'
    picks = json.loads(pf.read_text())
    only = [a for a in sys.argv[1:] if not a.startswith('--')]
    if only: picks = {k: v for k, v in picks.items() if v[0] in only}
    if '--estimate' in sys.argv:
        print(f'{len(picks)} 个商品，预计 ${len(picks) * 0.057:.2f}'); return
    wb = json.loads((ROOT / 'data' / 'workbench.json').read_text())
    names = {p['name']: p for c in wb['cats'].values() for p in c['products']}
    res = {}
    for prefix, (slug, kw_cn, kw_en) in picks.items():
        name = next((n for n in names if n.startswith(prefix)), None)
        if not name:
            print('  工作台里没找到', prefix); continue
        a = call('apify', '/sourabhbgp/1688-scraper?mode=search', {'keywords': [kw_cn], 'maxItems': 10}, f'1688_{slug}.json')
        b = call('anyapi', '/amazon.search', {'url': 'https://www.amazon.com/s?k=' + kw_en.replace(' ', '+'), 'limit': 10}, f'amz_{slug}.json')
        c = call('anyapi', '/tiktok_shop.search', {'query': kw_en, 'country': 'US', 'limit': 10}, f'tts_{slug}.json')
        p1, b1 = median_pick([x for x in items(a) if not x.get('isAd')] or items(a), 'priceCny')
        pa, ba = median_pick([x for x in items(b) if not x.get('isSponsored')] or items(b), 'price')
        pt, bt = median_pick(items(c), 'price')
        price = names[name]['price']
        e = {'checked': True, 'kw_1688': kw_cn, 'kw_en': kw_en, 'p1688': p1, 'u1688': (b1 or {}).get('url'),
             'amazon_usd': pa, 'u_amazon': (ba or {}).get('url'), 'tts_usd': pt, 'u_tts': (bt or {}).get('url')}
        if price and p1: e['gap'] = round(price - p1, 1)
        if p1 and pa: e['amz_x'] = round(pa * USD_CNY / p1, 1)
        res[name] = e
        print(f'{slug:12s} 抖音¥{price}  1688¥{p1}  Amazon${pa}  TikTok Shop${pt}')
    (ROOT / 'data' / 'compare.json').write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(f'本次花费 ${spent:.3f}')


if __name__ == '__main__':
    main()
