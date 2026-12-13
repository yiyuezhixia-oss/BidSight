from __future__ import annotations
import os, sqlite3, json, csv, io
from types import SimpleNamespace
from contextlib import contextmanager
from datetime import date,datetime,timezone
from pathlib import Path
from cryptography.fernet import Fernet
from engine import *
class Answer(dict):
    def model_dump(self):
        return dict(self)
catalog={}
NEWS_SNAPSHOT = {"730890": {"mode": "live", "provider": "Google News", "query": "steel structure import", "items": [{"title": "US steel imports move upward in July - Construction & Demolition Recycling", "link": "https://news.google.com/rss/articles/CBMinwFBVV95cUxNT2VtRW14Wm02VmY5MkhVOUdxMDRncDY1Q0pFSEhxVnl1ZmlLZFk0WTB5eVJReE5pQUNTbk9ESXBNbUdwWG91c005UTBoaXFaZFBhaGxXZFR3S2t0QnJjdzI2MVJjQ0hVczg5YkYzcU1sSnV5VE55Y21qbDFpdk5Bc0dxRDMyNFpIYXNrVmQ0cmpGbG1LUEFKNERZVjhFczQ?oc=5", "source": "Construction & Demolition Recycling", "date": "Tue, 11 Aug 2026 07:00:00 GMT"}, {"title": "EU unveils tighter steel import quotas, new allocation structure - EUROMETAL", "link": "https://news.google.com/rss/articles/CBMijwFBVV95cUxQdmlPY2Y0NFVIZGl5S3IwaWx3MGlQQWU4eUpVYkZyaXY3TFp6cEptb1hzM2h1VDlFMzRKWGpNdkZMTzdKYUl0RU5mV2ltMXlQRFVMOF9sZzZmYllxNFNiQ3YzTEdEX1JteXNMdHdsblRULUhMRlotdG1weW9udEY3VkhfRW0ydjlRTjl4UEtvTQ?oc=5", "source": "EUROMETAL", "date": "Wed, 01 Jul 2026 07:00:00 GMT"}, {"title": "Argentina steel recovery: rising output, weak construction, growing import pressure - Fastmarkets", "link": "https://news.google.com/rss/articles/CBMiugFBVV95cUxQLVJkeUpmOU1FRDhQSlB0OHN2SnVMNVRGdENmaEVOemRzdmp3QWlld0ptUHhzSUh2UTdUam5QRGpFd0hndjdmNm9nNEZINFgxcGxtWWhJQXNGOUVyNGIzTDBzVkNGZnl5VkFUUHk0MjFRZTZ4WjBXb1FIa0ZINjdkZ3gxWGlWbmpaQUc5Wk9RZkFZSkEwcllSeG1sQnl1dGRmRXg2Q3gwWEdLdW9rdDFhOTBqREd3dkFRLUE?oc=5", "source": "Fastmarkets", "date": "Wed, 01 Jul 2026 07:00:00 GMT"}, {"title": "The 15–30% Premium: How Import Dependence Inflates Tanzania's Construction Costs - Tanzania Investment and Consultant Group Ltd", "link": "https://news.google.com/rss/articles/CBMiyAFBVV95cUxQZHZacm56Sms3TkdPeUZKb0ItRzZyZjVpWk9MWUMxRml4ak1BYjNfa1FSaUI5MEk3UTk4eVRTOVF5MUg3QTFSR3NkandicF9aZ2JMb0J2WGdqLWpIUm90cy1NQUI0YmNiU1FBY1QwTU9sWkNaNkVscjNZUG1pTUJsRDJxWWZSRnRJbHJ1RUwyUkRCZmtlaHdRSi1KdXlES1ZFTDdTbzUtUDVTVTJVSlNmVFRlemVwMGY1aEFPeS1fU3RJdmJuZlBYNg?oc=5", "source": "Tanzania Investment and Consultant Group Ltd", "date": "Thu, 17 Sep 2026 11:04:09 GMT"}, {"title": "Prefabricated Steel Could Cut Construction Costs, Curb Import Dependence - Daily Observer", "link": "https://news.google.com/rss/articles/CBMiSkFVX3lxTE13M2RmTl96ZmRKcThqWFZuN1EyOXFSNVF1cWx6VVdQR0NNVnZxWGJJdWk3MUlMa3FkRUhMbzFCN0g0ejVJaFZCZ0Zn?oc=5", "source": "Daily Observer", "date": "Thu, 24 Sep 2026 07:00:00 GMT"}, {"title": "Local prefabricated steel industry hits demand slump - The Daily Star", "link": "https://news.google.com/rss/articles/CBMisAFBVV95cUxOb1lxTzZzdnVxdS1mYmlaSnBRa3NENERzakdSQ19wR25zNmxVZlNEaFZEUUZ0VVZwR2pDd1dZbEpqQUZ1NTFwZlVvTnFEMVdRX293SnZVeHoxWW45TXVTQXZ0SWRiclQxUDdwQXdMZEVZVjZlZ1M5S1o3QXV5dWtYS2xiMFFoSW05N3pubDIwd1VLUlhWbk5ydGtVdzN1cFlDYXMwdkdVb0ZsbW85TFJUUQ?oc=5", "source": "The Daily Star", "date": "Sat, 08 Aug 2026 17:52:59 GMT"}], "at": "2026-12-13T10:01:12.069353+00:00"}, "853710": {"mode": "live", "provider": "Google News", "query": "US electrical equipment imports", "items": [{"title": "Executive Order Restricts U.S. Imports of Certain Bulk-Power System Equipment - Orrick", "link": "https://news.google.com/rss/articles/CBMiugFBVV95cUxOUTUyMVNhaFAtaml3SFZ6Mmx6VjI4bkJobG1Jbkp4T3ZLUGJtUlVrTWJuVlZfQ3Bxb0dzcDh6b3ozdHllQWpaVUFxdTl6cW9aZEw4RVFyZ1NkdGxKaW1VeHBsREtpdGFVd0puQ2syS3ZVb0llU1lrMXZxM0JKUXR3MkI0bWpHc1ZkX3I0ZFFxS0IzcGxmXzhoUWZscG9FRkI3NU0zZUx3SDdJeVdEVDQ1Zkp6dGJmamtGbFE?oc=5", "source": "Orrick", "date": "Tue, 01 Sep 2026 07:00:00 GMT"}, {"title": "Electric System Equipment Imports from Some Countries Prohibited - Sandler, Travis & Rosenberg, P.A.", "link": "https://news.google.com/rss/articles/CBMizwFBVV95cUxQQkFzcWFzbnhIb2NCT3RtUXg2c2puRGpLSDN5dVVjRHFBY0pXU2ZMOUFQX3lqRUVNNkFNa19wTFVvNy1Hc1dWbFUwN2NMTm5Vd1RmdkU1SlNKZGR6d1A3OTJsNWxwazF4SEZZSmdseTJNQVpuRXMzRkFTQkwyMU1FZWJ0RVF3WklOcFV4aXhVWmF5MXV3RzZnUGhJZEd2T2d5VGdfUWh3VEVxRFV2bC0tUUV4WUQyNGJkMTdQWVNXcGNBMF8yTTc1ZU8wMDRxYVU?oc=5", "source": "Sandler, Travis & Rosenberg, P.A.", "date": "Fri, 28 Aug 2026 07:00:00 GMT"}, {"title": "Europe is selling more into the US AI build-out, but losing market share - ING Think", "link": "https://news.google.com/rss/articles/CBMipwFBVV95cUxQcTNMcnIxZGllTnI3OTh2NWdtUVZWbmRLenF0b2xoeW0wUVNVQUhXUDZ2aTI3R3B1elcwdVJRTEU0ejFrUG9XVnBKajU0NmZKcW1zUGpJZTU0ZllUQVZRM0tMenNjV0kwbkJlVGZEQXhHVW9CazM1SE80eTJCdGx1MUVkLTRnMlV1Ujc1T01vZ3lTaHFqVVJsX0UzZkhBbXhIS0NCcU04QQ?oc=5", "source": "ING Think", "date": "Tue, 10 Nov 2026 08:00:00 GMT"}, {"title": "Battery storage set to be the most affected segment under the US order on Chinese electrical equipment - Review Energy", "link": "https://news.google.com/rss/articles/CBMi4AFBVV95cUxOWGZnRk5HRkJMTU5RaXBPakNtMlBJYmt2eExpeTVMN1g1VGpjX0VJRWJVNVc4TTlXazFjejltbm1DdFdJQ0VTVHo3OVNvc2IycmZqdkFaT0NVSGtGRWhMamh6ZWI5QnRCMnZJd2ctU2p4bmdpUVREdWFMWkNRWlU1cjZZeVNTQ09DVENvRDZkSDZSbmEwUDVmY0dFdU9KcnZINFViWDEyOUp1RWN4aTBTcUNqVk5GSmVoSnR6bGh4eWpoajBLR3N2V0JYTnYzUnpNMGtIb2VqSnhUT0xGN2lCbw?oc=5", "source": "Review Energy", "date": "Tue, 13 Oct 2026 22:16:05 GMT"}, {"title": "Trump Restricts Import of Bulk Power System Equipment - RTO Insider", "link": "https://news.google.com/rss/articles/CBMikgFBVV95cUxNOEJtcTdHTXFQNG9IX2FCUHRtN0Qyd052Q3FRdEMzdTk5TFN2OGZWNnN3eTJGSldZdllOUHVIRlNqdnYxaWdVRW9PS1pteUFvZE4wUFpvYlExVEZiUk1tdEdwOTZwUFE1TEVXQWZYajM3ajhhTTBuQUk4ZG5uMXVrNzJxTndaSmQzWGdBQlRoSFR1UQ?oc=5", "source": "RTO Insider", "date": "Thu, 27 Aug 2026 07:00:00 GMT"}, {"title": "Imports mute AI's boost to GDP - Axios", "link": "https://news.google.com/rss/articles/CBMiYkFVX3lxTFBLTW5nWnlORmVROVY0SnRfUFRGXzJZcVhyOERfQURwNzlTYUQwSF9wWk1LNU5MT3pVOWVCLXlkSENJTVAyamdyN0psVGZUdE1KWXlYY05CSkY4eU9HMHRJTVh3?oc=5", "source": "Axios", "date": "Tue, 28 Jul 2026 07:00:00 GMT"}], "at": "2026-12-13T10:29:10.562691+00:00"}}
ROOT = Path(__file__).resolve().parent
DB = Path(os.getenv('BIDSIGHT_DB', ROOT/'demo.sqlite'))
KEYFILE = DB.with_suffix('.key')
if not KEYFILE.exists():
    KEYFILE.write_bytes(Fernet.generate_key())
vault = Fernet(KEYFILE.read_bytes())


def decode(record):
    return json.loads(vault.decrypt(record))


MODEL = 'deepseek-flash'
@contextmanager
def database():
    connection = sqlite3.connect(DB, timeout=8)
    try:
        with connection:
            connection.execute('begin immediate')
            yield connection
    finally:
        connection.close()


def save(connection,task,bump=True):
    if bump:
        task['version'] += 1
    connection.execute('insert or replace into projects values (?,?)', (task['id'], vault.encrypt(json.dumps(task).encode())))


def get_task(connection, identifier):
    record = connection.execute('select body from projects where id=?',(identifier,)).fetchone()
    if not record:
        raise HTTPException(404,'任务不存在')
    return decode(record[0])


with database() as initial:
    initial.execute('create table if not exists projects(id text primary key,body text)')
    initial.execute('create table if not exists accounts(uid integer primary key,token text unique,balance integer)')
    initial.execute('create table if not exists orders(buyer integer,task text,miner integer,hs text,price integer,share integer,reserve integer,at text,primary key(buyer,task,miner,hs))')
    columns=[row[1] for row in initial.execute('pragma table_info(orders)')]
    if 'key' not in columns:
        initial.execute('alter table orders add column key text')
        initial.execute('create unique index orders_key on orders(buyer,key)')
        for identifier,body in initial.execute('select id,body from projects').fetchall():
            for entry in decode(body)['entries']:
                for item in entry['predictions']:
                    initial.execute('update orders set key=? where task=? and miner=? and hs=? and key is null',
                                    (lead_key(identifier,entry['uid'],item['hs'],entry['salt']),identifier,entry['uid'],item['hs']))
    initial.execute('create table if not exists validators(name text primary key,seed blob)')
    for node in STAKES:
        initial.execute('insert or ignore into validators values (?,?)',(node,vault.encrypt(os.urandom(32))))
    keys = {name:Ed25519PrivateKey.from_private_bytes(vault.decrypt(seed))
            for name,seed in initial.execute('select name,seed from validators')}
    if not initial.execute('select count(*) from projects').fetchone()[0]:
        for index in range(len(PROJECTS)):
            sample = create_task(1001+index,index,keys)
            if index>=2:
                award(sample)
            if index>=3:
                settle(sample,keys)
            save(initial,sample)


    initial.execute("insert or ignore into accounts values(100,'demo',500)")
def visible(task,uid):
    result={key:value for key,value in task.items() if key not in ('entries','template','draft','reports','winner','owner')}
    result['candidates']=candidates(task)
    result['canAdvance']=task.get('owner',100)==uid
    result['participants']=len(task['entries'])
    result['mine']=next((entry for entry in task['entries'] if entry['uid']==uid),None)
    result['proofs']=[dict(uid=entry['uid'],proof=entry['proof'],at=entry['at'],
                           signatures=entry['signatures']) for entry in task['entries']]
    if task['stage'] in ('settled','void') and 'results' in task:
        result.update(winner=task['winner'],revealed=task['entries'])
    return result


def price(stats):
    return 20 if stats['total'] and stats['hits']/stats['total']>=.60 else 10


def find_lead(tasks, key, uid):
    for task in tasks:
        if task['stage']!='awarded':
            continue
        for entry in task['entries']:
            if entry['uid']==uid:
                continue
            for item in entry['predictions']:
                if lead_key(task['id'], entry['uid'], item['hs'], entry['salt'])==key:
                    return task, entry, item
    raise HTTPException(404,'线索不存在或已下架')


def deliver(task, entry, item, price, bought):
    goods = next(row for row in task['boq'] if row['hs']==item['hs'])
    return dict(key=lead_key(task['id'], entry['uid'], item['hs'], entry['salt']), task=task['id'], uid=entry['uid'],
                hs=item['hs'], sector=sector(item['hs']), tier=item['tier'], p=item['p'], price=price, bought=bought,
                winner=task['winner'], bidder=entry.get('bidder'), at=entry['at'], note=entry.get('note',''),
                name=goods['name'], quantity=goods['quantity'], unit=goods['unit'],
                contact=f"procurement+{task['id'].lower()}@example.com")



def unlock(key:str, request:Request, payload:dict):
    buyer=request.state.uid
    with database() as connection:
        tasks=[decode(row[0]) for row in connection.execute('select body from projects')]
        found=next(((task,entry,item) for task in tasks for entry in task['entries'] for item in entry['predictions']
                    if lead_key(task['id'],entry['uid'],item['hs'],entry['salt'])==key),None)
        require(found,'线索不存在或已下架')
        require(found[0]['stage']=='awarded','线索已下架')
        task, entry, item = found
        miner, hs = entry['uid'], item['hs']
        identifier = task['id']
        require(buyer!=miner,'不能购买自己的预测')
        cost=price(next(row for row in standings(tasks) if row['uid']==miner))
        require(payload.get('price')==cost,'价格已更新，请刷新')
        order=(key,buyer,identifier,miner,hs,cost,cost*7//10,cost*3//10,now().isoformat())
        inserted=connection.execute('insert or ignore into orders(key,buyer,task,miner,hs,price,share,reserve,at) values(?,?,?,?,?,?,?,?,?)',order)
        if inserted.rowcount:
            updated=connection.execute('update accounts set balance=balance-? where uid=? and balance>=?',(cost,buyer,cost))
            require(updated.rowcount==1,'演示积分不足')
    return {'unlocked':True}



def state(request:Request):
    uid=request.state.uid
    with database() as connection:
        tasks=[decode(row[0]) for row in connection.execute('select body from projects order by id desc')]
        orders={(task,miner,hs):cost for task,miner,hs,cost in connection.execute(
            'select task,miner,hs,price from orders where buyer=?',(uid,))}
        by_id={task['id']:task for task in tasks}
        purchases=[]
        for key,identifier,miner,hs,cost,at in connection.execute('select key,task,miner,hs,price,at from orders where buyer=? order by at desc',(uid,)):
            task=by_id[identifier]
            entry=next(entry for entry in task['entries'] if entry['uid']==miner)
            item=next(item for item in entry['predictions'] if item['hs']==hs)
            purchases.append(deliver(task, entry, item, cost, at))
            orders[(identifier,miner,hs)]=cost
        balance=connection.execute('select balance from accounts where uid=?',(uid,)).fetchone()[0]
        income=connection.execute('select coalesce(sum(share),0) from orders where miner=?',(uid,)).fetchone()[0]
    miners=standings(tasks)
    prices={row['uid']:price(row) for row in miners}
    leads=[]
    for task in tasks:
        if task['stage']!='awarded':
            continue
        for entry in task['entries']:
            if entry['uid']==uid:
                continue
            for item in entry['predictions']:
                code=item['hs']
                purchased=orders.get((task['id'],entry['uid'],code))
                lead=dict(key=lead_key(task['id'],entry['uid'],code,entry['salt']),task=task['id'],uid=entry['uid'],
                          sector=sector(code),price=purchased or prices[entry['uid']],unlocked=bool(purchased))
                if purchased:
                    lead.update(next(order for order in purchases if (order['task'],order['uid'],order['hs'])==(task['id'],entry['uid'],code)))
                leads.append(lead)
    return dict(tasks=[visible(task,uid) for task in tasks],
                miners=miners, orders=purchases, leads=leads, balance=balance, income=income,uid=uid,tiers=TIERS,model=MODEL,
                configured=bool(os.getenv('DEEPSEEK_API_KEY')),
                validators={name:key.public_key().public_bytes_raw().hex() for name,key in keys.items()},
                templates=[project[0] for project in PROJECTS])



def publish(template:int,request:Request):
    require(0<=template<len(PROJECTS),'无效项目')
    with database() as connection:
        number=1001+connection.execute('select count(*) from projects').fetchone()[0]
        task=create_task(number,template,keys)
        task['owner']=request.state.uid
        save(connection,task)
        return {'id':task['id']}


def operate(identifier:str, action:str, payload:Operation,request:Request):
    with database() as connection:
        task=get_task(connection,identifier)
        require(task['version']==payload.version,'状态已变更，请刷新页面')
        if action in ('award','verify'):
            require(task.get('owner',100)==request.state.uid,'只有任务发布者可以推进演示时钟')
        if action=='submit':
            submit(task,request.state.uid,[item.model_dump() for item in payload.predictions],keys,payload.bidder,payload.note)
        elif action=='award':
            award(task)
        elif action=='verify':
            settle(task,keys)
        elif action=='audit':
            require('results' in task,'暂无结算凭证')
            replay=json.loads(json.dumps(task))
            replay['stage']='pending' if task.get('wait') else 'awarded'
            settle(replay,keys)
            fields=['snapshot','nodes','rows','results','actual']
            passed=all(replay[name]==task[name] for name in fields)
            task['audit']=dict(at=now().isoformat(),passed=passed,hash=digest(replay['results']))
        else:
            raise HTTPException(404,'操作不存在')
        save(connection,task)
        return visible(task,request.state.uid)


def weights():
    with database() as connection:
        miners=standings([decode(row[0]) for row in connection.execute('select body from projects')])
    return dict(network='local',netuid=None,broadcast=False,
                uids=[miner['uid'] for miner in miners],
                weights=[miner['weight'] for miner in miners])



def offline_report(key,user):
    with database() as connection:
        row=connection.execute('select task,miner,hs,price,at from orders where buyer=? and key=?',(user.state.uid,key)).fetchone()
        require(row,'请先解锁该线索')
        identifier,miner,hs,cost,at=row
        task=get_task(connection,identifier)
    entry=next(item for item in task['entries'] if item['uid']==miner)
    item=next(value for value in entry['predictions'] if value['hs']==hs)
    goods=next(value for value in task['boq'] if value['hs']==hs)
    feed=NEWS_SNAPSHOT.get(hs,dict(mode='none',provider='',query=SECTORS[hs][1],items=[]))
    inputs=dict(project=dict(title=task['title'],state=task['state'],amount=task['amount']),winner=task['winner'],sector=sector(hs),
                item=dict(name=goods['name'],hs=hs,quantity=goods['quantity'],unit=goods['unit'],history=goods['history']),
                forecast=dict(tier=item['tier'],confidence=item['p']),
                miner=dict(uid=miner,bidder=entry.get('bidder'),note=entry.get('note','')),
                news=[dict(title=value['title'],source=value['source'],date=value['date']) for value in feed.get('items',[])])
    facts=[('项目',inputs['project']['title']),('中标需求方',task['winner']),('需求物',goods['name']),
           ('招标工程量',str(goods['quantity'])+' '+goods['unit']),('预计进口档位',item['tier']+' TEU')]
    report=dict(key=key,task=identifier,sector=sector(hs),winner=task['winner'],tier=item['tier'],p=item['p'],price=cost,
                bought=at,generated=now().isoformat(),model='offline',request='local',
                note='浏览器离线演示：依据清单、密封预测与新闻标题整理。',
                findings=[dict(text=name+'：'+value,basis='项目与清单字段') for name,value in facts],
                reasoning=[dict(step='读取清单',text='从招标清单读取项目、需求物、工程量与历史频数。'),
                           dict(step='读取预测',text='从矿工密封预测读取进口档位与置信度。'),
                           dict(step='整理结论',text='仅汇总上述已有事实，不补造额外信息。')],
                news=feed.get('items',[]),news_source=dict(provider=feed.get('provider',''),mode=feed.get('mode','none'),query=feed.get('query','')),
                project=inputs['project'],item=inputs['item'],
                miner=dict(uid=miner,bidder=entry.get('bidder'),at=entry['at'],note=entry.get('note','')),
                contact=f"procurement+{identifier.lower()}@example.com")
    report['hash']=digest(report)
    with database() as connection:
        current=get_task(connection,identifier)
        current.setdefault('reports',{})[key]=report
        save(connection,current,bump=False)
    return report

def report(key,user):
    with database() as connection:
        tasks=[decode(row[0]) for row in connection.execute('select body from projects')]
        for task in tasks:
            if key in task.get('reports',{}):
                return task['reports'][key]
    return offline_report(key,user)
def awards(keyword:str,refresh:bool=False):
    require(keyword in ('HVAC','Elevator','Electrical','Valve'),'未知品类')
    source=Path(__file__).with_name(keyword+'.json')
    cached=json.loads(source.read_text(encoding='utf-8')) if source.exists() else None
    path=Path(__file__).with_name('contract-details.json')
    details=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    if cached:
        for row in cached['rows']:
            row['details']=details.get(row['url'])
    if cached and not refresh:
        catalog.update({row['url']:row for row in cached['rows']})
        return dict(**cached,mode='snapshot')
    raise HTTPException(404,'缺少合同快照')
def canonical(name):
    return ' '.join(name.upper().split())


def inspect_bills(contract, hs, start, content):
    records={}
    decisions=[]
    total=0
    conflicts=False
    try:
        reader=csv.DictReader(io.StringIO(content.strip().lstrip('\ufeff')),strict=True)
        required={'bill','importer','hs','arrival','units20','units40'}
        if not content.strip():
            return [],0,False
        if not required.issubset(reader.fieldnames or []) or len(set(reader.fieldnames))!=len(reader.fieldnames):
            raise ValueError()
        for item in reader:
            if None in item or any(not item[key] or not item[key].strip() for key in required):
                raise ValueError()
            bill=item['bill'].strip()
            count20,count40=int(item['units20']),int(item['units40'])
            code=item['hs'].strip().replace('.','')
            if min(count20,count40)<0 or count20+count40==0 or len(code)!=6 or not code.isdigit():
                raise ValueError()
            day=(date.fromisoformat(item['arrival'])-start).days
            teu=count20+2*count40
            importer=canonical(item['importer'])
            record=(importer,code,day,count20,count40)
            reasons=[]
            if bill in records:
                if records[bill]==record:
                    reasons.append('重复提单')
                else:
                    reasons.append('同号冲突')
                    conflicts=True
            else:
                records[bill]=record
            if importer!=canonical(contract['winner']):
                reasons.append('主体不符')
            if code!=hs:
                reasons.append('HS 不符')
            if not 0<=day<45:
                reasons.append('窗口外')
            if not reasons:
                total+=teu
            decisions.append(dict(bill=bill,importer=importer,hs=code,day=day,teu=teu,
                                  reason='、'.join(reasons) or '匹配'))
    except (ValueError,TypeError,AttributeError,KeyError,csv.Error) as error:
        raise HTTPException(422,'请检查提单 CSV 的字段、数量及日期格式') from error
    return decisions,total,conflicts



def compare(payload:dict):
    contract=catalog.get(str(payload.get('url')))
    require(contract,'请先查询合同')
    hs=str(payload.get('hs',''))
    require(len(hs)==6 and hs.isdigit(),'请选择 HS 编码')
    forecast=payload.get('tier')
    require(forecast in TIERS,'请选择预测档位')
    company=str(payload.get('company','')).strip()
    details=contract.get('details')
    consistent=bool(details and details['code']==contract['code'] and
                    canonical(details['winner'])==canonical(contract['winner']))
    try:
        signed=(details or {}).get('signed')
        start=date.fromisoformat(payload.get('date') or signed)
    except (TypeError,ValueError) as error:
        raise HTTPException(422,'缺少有效授标日期，请先核对原始公告') from error
    rows,total,conflict=inspect_bills(contract,hs,start,payload.get('csv',''))
    company_check=('一致' if canonical(company)==canonical(contract['winner']) else '冲突') if company else '未提供'
    amount=None if conflict or not total else total
    volume_check='证据不足' if amount is None else '一致' if tier(amount)==forecast else '冲突'
    source_check=('一致' if consistent else '冲突') if details else '缺少详情'
    if signed and signed!=start.isoformat():
        source_check='日期有差异'
    if conflict:
        conclusion='同号提单冲突 · 暂停判断'
    elif '冲突' in (company_check,volume_check,source_check):
        conclusion='记录存在冲突 · 需复核'
    elif amount is None or not consistent or not company or source_check!='一致':
        conclusion='证据不足 · 暂不计分'
    else:
        conclusion='字段一致 · 提单真实性和项目归属待核实'
    report=dict(code=contract['code'],source=source_check,company=company_check,volume=volume_check,
                amount=amount,hs=hs,forecast=forecast,expected=company,actual=contract['winner'],
                start=start.isoformat(),rows=rows,message=conclusion,contractHash=digest(contract),
                evidenceHash=digest(payload.get('csv','')))
    return dict(**report,hash=digest(report))


def run_cases():
    company='Demo Harbor Mechanical'
    start=date(2026,1,1)
    cases=[
        ('首日及第 45 日合并','A,Demo Harbor Mechanical,841583,2026-01-01,1,1\nB,Demo Harbor Mechanical,841583,2026-02-14,0,1',5,'匹配'),
        ('提单去重','A,Demo Harbor Mechanical,841583,2026-01-04,1,1\nA,Demo Harbor Mechanical,841583,2026-01-04,1,1',3,'重复提单'),
        ('其他进口企业','A,Other Company,841583,2026-01-03,2,0',0,'主体不符'),
        ('品类错配','A,Demo Harbor Mechanical,730890,2026-01-03,2,0',0,'HS 不符'),
        ('到港逾期','A,Demo Harbor Mechanical,841583,2026-02-15,2,0',0,'窗口外'),
        ('同号数量矛盾','A,Demo Harbor Mechanical,841583,2026-01-04,1,1\nA,Demo Harbor Mechanical,841583,2026-01-04,1,2',None,'同号冲突'),
        ('无提单','',0,'证据不足')
    ]
    results=[]
    for title,content,expected,reason in cases:
        rows,count,conflict=inspect_bills({'winner':company},'841583',start,
            'bill,importer,hs,arrival,units20,units40\n'+content)
        status=rows[-1]['reason'] if rows else '证据不足'
        value=None if conflict else count
        results.append(dict(title=title,rows=rows,content=content,teu=value or None,status=status,
                            passed=value==expected and status==reason))
    return dict(cases=results,time=datetime.now(timezone.utc).isoformat())


def dispatch(path, payload):
    parts = path.split('?')[0].split('/')
    body = json.loads(payload)
    user = SimpleNamespace(state=SimpleNamespace(uid=100))
    try:
        if parts[0]=='state':
            result=state(user)
        elif parts[0]=='weights':
            result=weights()
        elif parts[0]=='publish':
            result=publish(int(parts[1]),user)
        elif parts[0]=='unlock':
            result=unlock(parts[1],user,body)
        elif parts[0]=='report':
            result=report(parts[1],user)
        elif parts[0]=='tasks':
            if parts[2]=='submit':
                body['predictions']=[Answer(item) for item in body['predictions']]
            result=operate(parts[1],parts[2],SimpleNamespace(**body),user)
        elif parts[0]=='awards':
            result=awards(parts[1])
        elif parts[0]=='check':
            result=compare(body)
        elif parts[0]=='evidence-test':
            result=run_cases()
        else:
            raise HTTPException(404,'请使用本机完整版')
        return json.dumps(result)
    except HTTPException as error:
        return json.dumps(dict(detail=error.args[1]))
