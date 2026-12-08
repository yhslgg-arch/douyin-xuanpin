#!/usr/bin/env python3
"""拉数据：星图带货周榜 + 上榜达人近 7 天的带货视频和商品。全部经 Glasser（按次付费）。

用法：
  python3 scripts/pull.py                 拉全部类目
  python3 scripts/pull.py 美妆 日化        只拉这几个类目
  python3 scripts/pull.py --estimate      只估算费用，不花钱
环境变量：
  FRESH=1   忽略缓存全部重拉（默认已拉过的文件不重复花钱）
  TOP=50    每个类目只查前 N 名达人（默认 200，即全部）
  WEEKS=20261108,20261115,20261122,20261129   指定 4 个周日期
"""
import json, os, sys, pathlib, datetime
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import glasser_api as g

ROOT = g.ROOT
RAW = ROOT / 'data' / 'raw'; RAW.mkdir(parents=True, exist_ok=True)
TASK = os.environ.get('GLASSER_TASK') or None
FRESH = os.environ.get('FRESH') == '1'
TOP = int(os.environ.get('TOP', '200'))
EP = '/api/v1/douyin/xingtu_v2/'

# 类目: (星图 qualifier, 榜单 code, version, 榜单名)。code 4 = 带货榜；服装配饰没有带货榜，用 code 6 高潜榜
CATS = {
    '美妆':     ('1930', 4, 'base', '带货榜'),
    '日化':     ('1933', 4, 'base', '带货榜'),
    '3C电器':   ('1901', 4, 'base', '带货榜'),
    '食品饮料': ('1903', 4, 'base', '带货榜'),
    '服装配饰': ('1904', 6, 'flow_split', '高潜榜'),
}
extra = ROOT / 'data' / 'cats.json'          # 加 / 去类目用 scripts/cats.py，它会写这个文件；值为 null 表示去掉
if extra.exists():
    for k, v in json.loads(extra.read_text()).items():
        if v is None: CATS.pop(k, None)
        else: CATS[k] = tuple(v)

PRICE = {'catalog': 0.001, 'rank': 0.002, 'videos': 0.002}
spent = 0.0


def call(ep, inp, out):
    global spent
    f = RAW / out
    if not FRESH and f.exists() and f.stat().st_size > 200:
        return json.loads(f.read_text())
    try:
        d, c = g.run('tikhub', EP + ep, inp, task_id=TASK, fresh=FRESH)
    except Exception as e:
        print('  失败', ep, inp, str(e)[:200]); return None
    spent += c
    f.write_text(json.dumps(d, ensure_ascii=False))
    return d


def weeks():
    if os.environ.get('WEEKS'):
        return os.environ['WEEKS'].split(',')
    try:
        d = json.loads((RAW / 'catalog.json').read_text())['data']['catalog']['4']
        last = max(x['date'] for x in d if str(x['period']) == '7')
    except Exception:
        t = datetime.date.today(); last = (t - datetime.timedelta(days=(t.weekday() + 1) % 7 + 7)).strftime('%Y%m%d')
    t = datetime.datetime.strptime(last, '%Y%m%d')
    return [(t - datetime.timedelta(days=7 * k)).strftime('%Y%m%d') for k in (3, 2, 1, 0)]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    cats = args or list(CATS)
    bad = [c for c in cats if c not in CATS]
    if bad:
        sys.exit(f'工作台里没有这个类目：{bad}。现有：{list(CATS)}。加类目：python3 scripts/cats.py add 类目名')
    if '--estimate' in sys.argv:
        n = sum(min(TOP, 80) for _ in cats)
        est = PRICE['catalog'] + len(cats) * 4 * PRICE['rank'] + n * PRICE['videos']
        print(f'{len(cats)} 个类目，约 {n} 个达人（按每类 80 估），预计 ${est:.2f}（按次付费，已缓存的不再扣）'); return
    if FRESH or not (RAW / 'catalog.json').exists():
        call('get_ranking_list_catalog', {}, 'catalog.json')
    W = weeks(); print('周', W)
    for c in cats:
        qid, code, ver, board = CATS[c]
        print('==', c, board)
        for w in W:
            call('get_ranking_list_data', {'code': code, 'date': w, 'period': 7, 'version': ver, 'qualifier': qid}, f'rank_{c}_{w}.json')
        latest = json.loads((RAW / f'rank_{c}_{W[-1]}.json').read_text()) if (RAW / f'rank_{c}_{W[-1]}.json').exists() else {}
        authors = sorted((latest.get('data') or {}).get('authors') or [], key=lambda a: int(a['rank']))[:TOP]
        print('  达人', len(authors))
        for a in authors:
            call('get_author_convert_videos_or_products', {'o_author_id': a['star_id'], 'detail_type': 1, 'time_range': 1}, f'vid_{a["star_id"]}.json')
    print(f'本次花费 ${spent:.3f}')


if __name__ == '__main__':
    main()
