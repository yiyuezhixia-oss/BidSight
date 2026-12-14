import hashlib
import json
import math
import secrets
from pathlib import Path
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
class HTTPException(Exception): pass

TIERS = ['0', '1-2', '3-9', '10+']
STAKES = {'V01': 40, 'V02': 35, 'V03': 25}
CATALOG = [
    ('841583', '商用暖通机组', 120, '套', .24, 155000, [23, 22, 31, 24]),
    ('842810', '客运电梯', 18, '台', .28, 190000, [55, 22, 19, 4]),
    ('853710', '低压控制柜', 320, '台', .16, 84000, [37, 36, 19, 8]),
    ('848180', '阀门与管件', 2400, '件', .10, 130000, [60, 28, 10, 2]),
    ('730890', '钢结构件', 260, '吨', .22, 70000, [64, 10, 11, 15]),
    ('841370', '工业泵组', 84, '套', .12, 112000, [18, 34, 28, 20]),
    ('850422', '电力变压器', 26, '台', .18, 240000, [42, 30, 20, 8]),
    ('850131', '工业电机', 410, '台', .14, 62000, [48, 27, 16, 9]),
    ('730840', '屋面结构件', 190, '吨', .20, 78000, [56, 22, 13, 9]),
    ('841850', '制冷设备', 64, '套', .10, 145000, [28, 30, 27, 15]),
]
PROJECTS = [
    ('达拉斯商业中心机电工程', '得克萨斯州', 12000000, 'Lone Star MEP', [6, 2, 4, 0, 12]),
    ('迈阿密滨海酒店改造', '佛罗里达州', 8600000, 'Coral Coast Build', [4, 0, 2, 1, 0]),
    ('西雅图物流园扩建', '华盛顿州', 18200000, 'Cedar Works', [12, 0, 2, 0, 6]),
    ('奥斯汀科技园设备采购', '得克萨斯州', 9800000, 'Lake Travis Group', [7, 1, 0, 2, 10]),
    ('湾区办公楼设备更新', '加利福尼亚州', 15200000, 'Bay Mechanical', [3, 0, 1, 0, 2]),
]
ROOT = Path(__file__).resolve().parent


def load_real_projects():
    projects = []
    for keyword in ('HVAC', 'Elevator', 'Electrical', 'Valve', 'Steel', 'Pump', 'Transformer', 'Roofing', 'Refrigeration'):
        path = ROOT / (keyword + '.json')
        if not path.exists():
            continue
        data = json.loads(path.read_text(encoding='utf8'))
        details = json.loads((ROOT / 'contract-details.json').read_text(encoding='utf8'))
        for row in data.get('rows', [])[:4]:
            info = details.get(row['url'], {})
            description = (info.get('description') or row.get('description') or '').strip()
            title = description[:52] + ('…' if len(description) > 52 else '')
            state = ''
            for part in description.split(','):
                part = part.strip()
                if len(part) == 2 and part.isupper():
                    state = part
                    break
            projects.append(dict(title=title or row['code'], state=state or '美国', amount=float(row.get('amount') or 0),
                                 winner=row['winner'], code=row['code'], url=row['url'], keyword=keyword,
                                 signed=info.get('signed') or row.get('start', ''), quantities=None))
    return projects


REAL_PROJECTS = load_real_projects()
SECTORS = {
    '841583': ('暖通设备', 'US HVAC equipment imports'),
    '842810': ('电梯设备', 'US elevator imports'),
    '853710': ('电气控制', 'US electrical equipment imports'),
    '848180': ('阀门五金', 'US industrial valve imports'),
    '730890': ('钢结构', 'US steel imports'),
}


def now():
    return datetime.now(timezone.utc).replace(microsecond=0)


def digest(value):
    encoded = json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return hashlib.sha256(encoded.encode()).hexdigest()


def require(condition, message):
    if not condition:
        raise HTTPException(409, message)


def sector(hs):
    return SECTORS[hs][0]


def lead_key(task, uid, hs, salt):
    return digest(f'{task}:{uid}:{hs}:{salt}')[:16]


def tier(quantity):
    return TIERS[0 if quantity == 0 else 1 if quantity <= 2 else 2 if quantity <= 9 else 3]


def receipt(keys, data):
    return {name: key.sign(digest(data).encode()).hex() for name, key in keys.items()}


def check(keys, data, signatures):
    valid = 0
    for name, signature in signatures.items():
        try:
            keys[name].public_key().verify(bytes.fromhex(signature), digest(data).encode())
            valid += 1
        except (InvalidSignature, KeyError, ValueError):
            continue
    return valid >= 2


def candidates(task):
    real = task.get('real')
    if real:
        pool = [REAL_PROJECTS[(task['template']+offset)%len(REAL_PROJECTS)]['winner'] for offset in range(3)]
        return sorted(set(pool) | {real['winner']})
    return sorted([PROJECTS[(task['template']+offset)%len(PROJECTS)][3] for offset in range(3)])


def submit(task, miner, answers, keys, bidder, note=''):
    require(task['stage'] == 'open' and now().isoformat() < task['deadline'], '提交窗口已关闭')
    require(all(entry['uid'] != miner for entry in task['entries']), '该任务只能提交一次')
    require(bidder in candidates(task),'请选择预计中标企业')
    require(isinstance(note, str) and len(note) <= 1500, '调研说明不得超过 1500 字')
    codes = {item['hs'] for item in task['boq']}
    predictions = answers[:10]
    selected = {item['hs'] for item in predictions}
    require(selected <= codes and len(selected) == len(predictions), '品类重复或不在清单内')
    require(len(selected) >= max(3, math.ceil(len(codes)/2)), '至少选择三个品类，覆盖清单的一半')
    for item in predictions:
        require(item['tier'] in TIERS and type(item['p']) is int and
                0 <= item['p'] <= 100 and item['p'] % 5 == 0, '档位或置信度无效')
    data = dict(task=task['id'], uid=miner, bidder=bidder, at=now().isoformat(), predictions=predictions,
                salt=secrets.token_hex(16),
                rules=digest(task['boq']), truncated=len(answers)>10, note=note.strip())
    task['entries'].append(dict(**data, proof=digest(data), signatures=receipt(keys,data)))


def create_task(number, template, keys):
    real = None
    if REAL_PROJECTS:
        real = REAL_PROJECTS[template % len(REAL_PROJECTS)]
        title, state, amount = real['title'], real['state'], real['amount']
        winner = real['winner']
        quantities = real.get('quantities')
    else:
        title, state, amount, winner, quantities = PROJECTS[template]
    boq = []
    for hs, name, quantity, unit, share, value, history in CATALOG:
        entropy = -sum(freq/100 * math.log(freq/100,4) for freq in history)
        boq.append(dict(hs=hs, name=name, quantity=quantity, unit=unit, history=history,
                        difficulty=round(1+entropy,6), cap=math.floor(amount*share/value*1.5)))
    task = dict(id=f'BS-{number:04}', title=title, state=state, amount=amount,
                published=now().isoformat(), deadline=(now()+timedelta(hours=48)).isoformat(),
                stage='open', boq=boq, entries=[], template=template, version=0,
                real=real, source='USAspending' if real else 'internal', entriesSource='none')
    return task


def award(task):
    require(task['stage']=='open', '项目已中标')
    real = task.get('real')
    task.update(stage='awarded', winner=real['winner'] if real else PROJECTS[task['template']][3], awarded=now().isoformat())


def manifests(task, node, retry=False):
    return list(task.get('bills', []))


def normalize(records):
    unique = {}
    for raw in records:
        row = dict(bill=raw['bill'].strip(), importer=' '.join(raw['importer'].upper().split()),
                   hs=raw['hs'].replace('.',''), day=raw['day'], teu=raw['units40']*2+raw['units20'])
        require(row['bill'] not in unique or row==unique[row['bill']], '提单冲突，需重采')
        unique[row['bill']] = row
    return sorted(unique.values(),key=lambda row: row['bill'])


def match(task, rows):
    totals = Counter()
    for row in rows:
        if row['importer']==task['winner'].upper() and 0 <= row['day'] < 45:
            totals[row['hs']] += row['teu']
    return {item['hs']: totals[item['hs']] if totals[item['hs']]<=item['cap'] else None
            for item in task['boq']}


def score(task, actual, entry):
    items = {item['hs']:item for item in task['boq']}
    hard = max(items, key=lambda code: items[code]['difficulty'])
    size = 1.4 if task['amount']>10000000 else .6 if task['amount']<1000000 else 1
    lines = []
    for index, answer in enumerate(entry['predictions']):
        code = answer['hs']
        confidence = answer['p']/100
        hit = actual[code] is not None and tier(actual[code]) == answer['tier']
        weight = (1-index/10)*items[code]['difficulty']*size
        points = weight*(2*confidence*hit-confidence**2)
        lines.append(dict(**answer, actual=actual[code], hit=hit, weight=round(weight,6),
                          points=round(points,6), hard=code==hard, brier=(confidence-hit)**2))
    result=dict(uid=entry['uid'], lines=lines, score=round(sum(line['points'] for line in lines),6),
                rare=sum(line['points'] for line in lines if line['hard'] and line['hit']))
    if 'bidder' in entry:
        result.update(bidder=entry['bidder'],company_hit=entry['bidder']==task['winner'])
    return result


def settle(task, keys):
    require(task['stage'] in ('awarded','pending'), '需先公布中标方，已结算任务不可重放')
    require(task.get('bills'), '缺少提单证据 · 暂不结算')
    retry = task['stage']=='pending'
    nodes = []
    snapshots = {}
    votes = Counter()
    for name, stake in STAKES.items():
        raw = manifests(task,name,retry) if not task.get('disagreement') or name!='V03' else manifests(task,name,retry)[:-1]
        rows = normalize(raw)
        fingerprint = digest(rows)
        snapshots[fingerprint] = rows
        votes[fingerprint] += stake
        nodes.append(dict(name=name, stake=stake, snapshot=fingerprint, raw=digest(raw), records=raw))
    winner, support = votes.most_common(1)[0]
    task.update(nodes=nodes, support=support, day=45+task.get('wait',0))
    if support<50 or not snapshots[winner] or list(votes.values()).count(support)>1:
        task['stage']='pending' if task.get('wait',0)<30 else 'void'
        task['wait']=task.get('wait',0)+1
        return
    for entry in task['entries']:
        data = {key:value for key,value in entry.items() if key not in ('proof','signatures')}
        require(entry['rules']==digest(task['boq']) and entry['proof']==digest(data)
                and check(keys,data,entry['signatures']), '预测签名或规则校验失败')
    results = []
    for node in nodes:
        actual = match(task, snapshots[winner])
        results = [score(task, actual, entry) for entry in task['entries']]
        node['adopted'] = node['snapshot']!=winner
        node['result'] = digest(results)
        signed = dict(task=task['id'], snapshot=winner, result=node['result'])
        node['signature'] = receipt({node['name']:keys[node['name']]},signed)[node['name']]
    require(len({node['result'] for node in nodes})==1, '复算结果不一致')
    task.update(stage='void' if max(result['score'] for result in results)<.1 else 'settled',
                snapshot=winner, rows=snapshots[winner], results=results, actual=actual,
                settled=now().isoformat())


def standings(tasks):
    stats = defaultdict(lambda:dict(pending=0, count=0, score=0, rare=0, hits=0, total=0, brier=0))
    for task in tasks:
        if task['stage']=='void':
            continue
        if task['stage']!='settled':
            for entry in task['entries']:
                stats[entry['uid']]['pending']+=1
            continue
        for result in task['results']:
            row = stats[result['uid']]
            row['count']+=1
            row['score']+=result['score']
            row['rare']+=result['rare']
            for line in result['lines'][:5]:
                row['hits']+=int(line['hit'])
                row['total']+=1
                row['brier']+=line['brier']
    cap = 3*sum(row['pending'] for row in stats.values())/max(1,len(stats))
    for uid,row in stats.items():
        root=math.sqrt(max(1,row['count']))
        row.update(uid=uid, P=min(row['pending'],cap), A=max(0,row['score']/root), R=max(0,row['rare']/root))
    factors = {'P':.1,'A':.7,'R':.2}
    sums = {key:sum(row[key] for row in stats.values()) for key in factors}
    active = sum(factors[key] for key in sums if sums[key])
    for row in stats.values():
        row['weight']=sum(factors[key]*row[key]/total for key,total in sums.items() if total)/active if active else 0
    return sorted(stats.values(),key=lambda row:-row['weight'])

