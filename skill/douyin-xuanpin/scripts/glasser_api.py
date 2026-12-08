#!/usr/bin/env python3
"""Glasser HTTP API 的最小客户端，只用 Python 标准库。

Key 从这几个地方找，按顺序：
1. 环境变量 GLASSER_API_KEY
2. 项目根目录的 .env 里的 GLASSER_API_KEY=...
3. 本机 glasser CLI 登录后存的 ~/.config/glasser/keys.json
都没有就报错，提示去 https://app.glasser.ai 建一个 Key。
"""
import json, os, pathlib, time, uuid, urllib.request, urllib.error

BASE = os.environ.get('GLASSER_API_BASE_URL', 'https://api.glasser.ai')
SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
# 数据放哪：环境变量 XUANPIN_HOME，没设就用脚本上一级目录（仓库根目录）
# 作为 Skill 装在 ~/.claude/skills 下时（上一级有 SKILL.md），默认放 ~/抖音选品台，别把数据写进 Skill 目录
if os.environ.get('XUANPIN_HOME'):
    ROOT = pathlib.Path(os.environ['XUANPIN_HOME']).expanduser()
elif (SCRIPT_DIR.parent / 'SKILL.md').exists():
    ROOT = pathlib.Path.home() / '抖音选品台'
else:
    ROOT = SCRIPT_DIR.parent
ROOT.mkdir(parents=True, exist_ok=True)


def api_key():
    k = os.environ.get('GLASSER_API_KEY')
    if k:
        return k.strip()
    env = ROOT / '.env'
    if env.exists():
        for line in env.read_text().splitlines():
            if line.strip().startswith('GLASSER_API_KEY='):
                return line.split('=', 1)[1].strip().strip('"\'')
    store = pathlib.Path.home() / '.config' / 'glasser' / 'keys.json'
    if store.exists():
        d = json.loads(store.read_text())
        for k in d.get('keys', []):
            if k.get('label') == d.get('active'):
                return k['token']
        if d.get('keys'):
            return d['keys'][0]['token']
    raise SystemExit('没找到 Glasser Key：设置环境变量 GLASSER_API_KEY，或在项目根目录 .env 里写 GLASSER_API_KEY=你的Key。'
                     'Key 在 https://app.glasser.ai 创建。')


def _req(method, path, body=None, headers=None, url=None):
    h = {'Authorization': f'Bearer {api_key()}', 'Content-Type': 'application/json', 'User-Agent': 'douyin-xuanpin/1.0'}
    h.update(headers or {})
    data = json.dumps(body, ensure_ascii=False).encode() if body is not None else None
    last = None
    for i in range(4):   # 网络抖动重试；POST 带同一个 Idempotency-Key，Glasser 不会重复执行和扣费
        r = urllib.request.Request(url or BASE + path, data=data, method=method, headers=h if not url else {})
        try:
            with urllib.request.urlopen(r, timeout=180) as resp:
                return json.loads(resp.read() or b'null')
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors='replace')[:300]
            if e.code in (429, 502, 503, 504) and i < 3:
                last = e; time.sleep(3 * (i + 1)); continue
            raise RuntimeError(f'HTTP {e.code} {path}: {msg}')
        except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
            last = e; time.sleep(3 * (i + 1))
    raise RuntimeError(f'网络连不上 {path}: {last}')


def run(provider, endpoint, inp, task_id=None, wait=True, poll=5, timeout=1800, fresh=False):
    """执行一次 Run，返回 (provider 原始 output, 本次扣费 float)。

    Idempotency-Key 按「当天 + 同一个请求」固定生成：中途断网后重跑，Glasser 会把原来那次 Run 还给你，
    不会再执行、再扣一次。fresh=True 时用随机 Key，强制重新拉。"""
    body = {'provider': provider, 'endpoint': endpoint, 'input': inp}
    if task_id:
        body['task_id'] = task_id
    sig = json.dumps([provider, endpoint, inp, time.strftime('%Y-%m-%d')], ensure_ascii=False, sort_keys=True)
    idem = str(uuid.uuid4()) if fresh else str(uuid.uuid5(uuid.NAMESPACE_URL, 'douyin-xuanpin:' + sig))
    r = _req('POST', '/v1/runs', body, {'Idempotency-Key': idem})
    t0 = time.time()
    while wait and r.get('status') in ('QUEUED', 'RUNNING'):
        if time.time() - t0 > timeout:
            raise RuntimeError(f'Run {r.get("id")} 超时')
        time.sleep(poll)
        r = _req('GET', f'/v1/runs/{r["id"]}')
    rf = r.get('response_file')
    if rf and rf.get('body_field') == 'output':
        for _ in range(10):
            if rf.get('state') == 'available' and rf.get('download_url'):
                break
            time.sleep(2)
            r = _req('GET', f'/v1/runs/{r["id"]}'); rf = r.get('response_file') or {}
        with urllib.request.urlopen(rf['download_url'], timeout=300) as resp:
            out = json.loads(resp.read())
    else:
        out = r.get('output')
    if r.get('status') == 'FAILED':
        raise RuntimeError(f'Run 失败：{r.get("failure")}')
    pr = r.get('provider_response') or {}
    if pr.get('http_status') and int(pr['http_status']) >= 400:
        raise RuntimeError(f'数据源返回 {pr.get("http_status")}：{str(pr.get("error"))[:200]}')
    return out, float(r.get('charge_usd') or 0)


def balance():
    return _req('GET', '/v1/balance')
