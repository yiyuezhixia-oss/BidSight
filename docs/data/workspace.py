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
    result={key:value for key,value in task.items() if key not in ('entries','template','draft','winner','owner')}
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



def unlock(identifier:str, miner:int, hs:str, request:Request, payload:dict):
    buyer=request.state.uid
    with database() as connection:
        task=get_task(connection,identifier)
        require(task['stage']=='awarded' and buyer!=miner,'当前线索不可购买')
        require(any(entry['uid']==miner and any(item['hs']==hs for item in entry['predictions'])
                    for entry in task['entries']),'无此线索')
        records=[decode(row[0]) for row in connection.execute('select body from projects')]
        cost=price(next(row for row in standings(records) if row['uid']==miner))
        require(payload.get('price')==cost,'价格已更新，请刷新')
        order=(buyer,identifier,miner,hs,cost,cost*7//10,cost*3//10,now().isoformat())
        inserted=connection.execute('insert or ignore into orders values(?,?,?,?,?,?,?,?)',order)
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
        purchases=[]
        by_id={task['id']:task for task in tasks}
        for identifier,miner,hs,cost,at in connection.execute('select task,miner,hs,price,at from orders where buyer=? order by at desc',(uid,)):
            task=by_id[identifier]
            entry=next(entry for entry in task['entries'] if entry['uid']==miner)
            item=next(item for item in entry['predictions'] if item['hs']==hs)
            purchases.append(dict(task=identifier,uid=miner,price=cost,bought=at,winner=task['winner'],
                                  bidder=entry.get('bidder'),contact=f"procurement+{identifier.lower()}@example.com",
                                  at=entry['at'],**item))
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
                lead=dict(task=task['id'],uid=entry['uid'],hs=code,price=purchased or prices[entry['uid']])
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
            submit(task,request.state.uid,[item.model_dump() for item in payload.predictions],keys,payload.bidder)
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
            result=unlock(parts[1],int(parts[2]),parts[3],user,body)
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
