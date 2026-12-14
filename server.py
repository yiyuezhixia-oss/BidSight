import json
import os
import sys
import sqlite3
import secrets
from datetime import date, datetime, timezone
from cryptography.fernet import Fernet
from pathlib import Path
from threading import Lock
from contextlib import contextmanager

import httpx
import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, ValidationError

from sources import router, news, compare, catalog, awards
from engine import (candidates, PROJECTS, STAKES, TIERS, Ed25519PrivateKey, award, create_task,
                    digest, require, settle, standings, submit, now, sector, lead_key)

ROOT = Path(__file__).resolve().parent
DB = Path(os.getenv('BIDSIGHT_DB', ROOT/'demo.sqlite'))
KEYFILE = DB.with_suffix('.key')
if not KEYFILE.exists():
    KEYFILE.write_bytes(Fernet.generate_key())
vault = Fernet(KEYFILE.read_bytes())


def decode(record):
    return json.loads(vault.decrypt(record))


MODEL = 'deepseek-flash'
MINER_RATE = 7
VALIDATOR_RATE = 1
RESERVE_RATE = 2
SPLIT_TOTAL = 10
app = FastAPI(title='BidSight', version='1.0')
app.include_router(router)
ai_lock = Lock()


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
    initial.execute('create table if not exists accounts(uid integer primary key,token text unique,balance integer,earned integer default 0,validator_earned integer default 0)')
    initial.execute('create table if not exists ledger(entry text primary key,uid integer,kind text,amount integer,at text)')
    initial.execute('create table if not exists orders(buyer integer,task text,miner integer,hs text,price integer,share integer,reserve integer,validator_share integer,at text,primary key(buyer,task,miner,hs))')
    columns=[row[1] for row in initial.execute('pragma table_info(orders)')]
    if 'key' not in columns:
        initial.execute('alter table orders add column key text')
        initial.execute('create unique index orders_key on orders(buyer,key)')
        for identifier,body in initial.execute('select id,body from projects').fetchall():
            for entry in decode(body)['entries']:
                for item in entry['predictions']:
                    initial.execute('update orders set key=? where task=? and miner=? and hs=? and key is null',
                                    (lead_key(identifier,entry['uid'],item['hs'],entry['salt']),identifier,entry['uid'],item['hs']))
    columns=[row[1] for row in initial.execute('pragma table_info(orders)')]
    if 'validator_share' not in columns:
        initial.execute('alter table orders add column validator_share integer default 0')
        initial.execute('update orders set validator_share=share//7 where validator_share=0')
        initial.execute('update orders set share=price*7//10, reserve=price-price*7//10-share//7 where reserve+validator_share!=price')
    initial.execute('create table if not exists validators(name text primary key,seed blob)')
    for node in STAKES:
        initial.execute('insert or ignore into validators values (?,?)',(node,vault.encrypt(os.urandom(32))))
    keys = {name:Ed25519PrivateKey.from_private_bytes(vault.decrypt(seed))
            for name,seed in initial.execute('select name,seed from validators')}
    if not initial.execute('select count(*) from projects').fetchone()[0]:
        for keyword in ('HVAC','Elevator','Electrical','Valve','Steel','Pump','Transformer','Roofing','Refrigeration'):
            awards(keyword)
        for index in range(len(PROJECTS)):
            sample = create_task(1001+index,index,keys)
            if index>=2:
                award(sample)
            save(initial,sample)
    for uid in range(100,103):
        initial.execute('insert or ignore into accounts(uid,token,balance) values(?,?,500)',(uid,f'validator-{uid}'))


@app.middleware('http')
async def local_only(request:Request, call_next):
    if request.url.hostname not in ('127.0.0.1','localhost','testserver'):
        return JSONResponse({'detail':'仅支持本地请求'},403)
    if request.method=='POST':
        origin=request.headers.get('origin')
        if origin and origin!=str(request.base_url).rstrip('/'):
            return JSONResponse({'detail':'拒绝跨站请求'},403)
        if request.headers.get('content-type','').split(';')[0]!='application/json':
            return JSONResponse({'detail':'请使用 JSON'},415)
        if len(await request.body())>262144:
            return JSONResponse({'detail':'提交不得超过 256 KB'},413)
    token=request.cookies.get('bs_session','')
    if request.url.path.startswith('/api/'):
        with database() as connection:
            account=connection.execute('select uid from accounts where token=?',(digest(token),)).fetchone()
            if not account:
                token=secrets.token_urlsafe(32)
                uid=103+connection.execute('select count(*) from accounts').fetchone()[0]
                connection.execute('insert into accounts(uid,token,balance) values(?,?,500)',(uid,digest(token)))
            else:
                uid=account[0]
            request.state.uid=uid
    response=await call_next(request)
    if token and token!=request.cookies.get('bs_session'):
        response.set_cookie('bs_session',token,httponly=True,samesite='strict',max_age=2592000)
    response.headers['Cache-Control']='no-store'
    return response


def visible(task,uid):
    result={key:value for key,value in task.items() if key not in ('entries','template','draft','reports','winner','owner','real')}
    result['candidates']=candidates(task)
    if task['stage'] in ('awarded','pending','settled','void'):
        result['winner']=task['winner']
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


def economy(connection, uid, purchases):
    ledger=[]
    rows=connection.execute('select task,miner,hs,price,share,reserve,validator_share,at,key,buyer from orders order by at desc').fetchall()
    for identifier,miner,hs,cost,share,reserve,validator_share,at,key,buyer in rows:
        result=None
        try:
            task=get_task(connection,identifier)
            result=next((item for item in task.get('results',[]) if item['uid']==miner),None)
        except HTTPException:
            pass
        hit=None
        if result:
            line=next((line for line in result['lines'] if line['hs']==hs),None)
            hit=line['hit'] if line else None
        ledger.append(dict(key=key,task=identifier,miner=miner,hs=hs,buyer=buyer,
                           price=cost,share=share,reserve=reserve,validatorShare=validator_share,at=at,hit=hit))
    income=sum(row['share'] for row in ledger if row['miner']==uid)
    spend=sum(row['price'] for row in ledger if row['buyer']==uid)
    hits=[row for row in ledger if row['hit'] is not None]
    validator_income=sum(row['validatorShare'] for row in ledger)
    return dict(
        ledger=ledger,
        buyerSpend=spend,
        buyerValue=sum(row['price'] for row in ledger if row['buyer']==uid and row['hit']),
        buyerLoss=sum(row['price'] for row in ledger if row['buyer']==uid and row['hit'] is False),
        minerIncome=income,
        validatorIncome=validator_income,
        reserve=sum(row['reserve'] for row in ledger),
        volume=sum(row['price'] for row in ledger),
        settledOrders=len(hits),
        winningOrders=sum(1 for row in hits if row['hit']),
        losingOrders=sum(1 for row in hits if not row['hit']),
        priceTiers={'high':20,'standard':10,'split':[MINER_RATE,VALIDATOR_RATE,RESERVE_RATE]})


@app.post('/api/unlock/{key}')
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
        miner_share=cost*MINER_RATE//SPLIT_TOTAL
        validator_share=cost*VALIDATOR_RATE//SPLIT_TOTAL
        reserve_share=cost-miner_share-validator_share
        at=now().isoformat()
        order=(key,buyer,identifier,miner,hs,cost,miner_share,reserve_share,validator_share,at)
        inserted=connection.execute('insert or ignore into orders(key,buyer,task,miner,hs,price,share,reserve,validator_share,at) values(?,?,?,?,?,?,?,?,?,?)',order)
        if inserted.rowcount:
            updated=connection.execute('update accounts set balance=balance-? where uid=? and balance>=?',(cost,buyer,cost))
            require(updated.rowcount==1,'积分不足')
            connection.execute('update accounts set balance=balance+?, earned=earned+? where uid=?',(miner_share,miner_share,miner))
            for node in STAKES:
                node_share=validator_share if node=='V01' else 0
                connection.execute('update accounts set balance=balance+?, validator_earned=validator_earned+? where uid=?',
                                   (node_share,node_share,100+list(STAKES).index(node)))
            entries=[(key+':buyer',buyer,'buyer',-cost,at),(key+':miner',miner,'miner',miner_share,at),
                     (key+':reserve',100,'reserve',reserve_share,at)]
            for index,node in enumerate(STAKES):
                node_share=validator_share if node=='V01' else 0
                entries.append((key+':'+node,100+index,'validator',node_share,at))
            connection.executemany('insert into ledger values(?,?,?,?,?)',entries)
    return {'unlocked':True}


@app.get('/api/state')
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
        account=connection.execute('select balance,earned,validator_earned from accounts where uid=?',(uid,)).fetchone()
        balance=account[0]
        flow=economy(connection,uid,purchases)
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
                miners=miners, orders=purchases, leads=leads, balance=balance, income=flow['minerIncome'],flow=flow,uid=uid,tiers=TIERS,model=MODEL,
                earned=account[1], validatorEarned=account[2],
                configured=bool(os.getenv('DEEPSEEK_API_KEY')),
                validators={name:key.public_key().public_bytes_raw().hex() for name,key in keys.items()},
                templates=[project[0] for project in PROJECTS])


@app.post('/api/publish/{template}')
def publish(template:int,request:Request):
    require(0<=template<len(PROJECTS),'无效项目')
    with database() as connection:
        number=1001+connection.execute('select count(*) from projects').fetchone()[0]
        task=create_task(number,template,keys)
        task['owner']=request.state.uid
        save(connection,task)
        return {'id':task['id']}


class Prediction(BaseModel):
    model_config=ConfigDict(strict=True,extra='forbid')
    hs:str
    tier:str
    p:int


class Operation(BaseModel):
    version:int
    predictions:list[Prediction]=[]
    bidder:str=""
    note:str=""
    bills:list[dict]=[]
    csv:str=""


@app.post('/api/tasks/{identifier}/{action}')
def operate(identifier:str, action:str, payload:Operation,request:Request):
    with database() as connection:
        task=get_task(connection,identifier)
        require(task['version']==payload.version,'状态已变更，请刷新页面')
        if action in ('award','verify'):
            require(task.get('owner',100)==request.state.uid,'只有任务发布者可以推进流程')
        if action=='submit':
            submit(task,request.state.uid,[item.model_dump() for item in payload.predictions],keys,payload.bidder,payload.note)
        elif action=='award':
            award(task)
        elif action=='evidence':
            require(task['stage']=='awarded','请先公布中标方')
            contract=next(row for row in catalog.values() if row['url']==task['real']['url'])
            start=date.fromisoformat(contract['details']['signed'])
            report=compare(dict(url=task['real']['url'],hs=payload.bills[0]['hs'] if payload.bills else task['boq'][0]['hs'],
                              tier='0',date=start.isoformat(),company=task['winner'],csv=payload.csv))
            require(report['amount'] is not None,'提单证据不足')
            task['bills']=[dict(bill=row['bill'],importer=row['importer'],hs=row['hs'],day=row['day'],
                                units20=row['teu']-2*row['teu']//2,units40=row['teu']//2) for row in report['rows'] if row['reason']=='匹配']
            task['billReport']=dict(total=report['amount'],at=now().isoformat(),source=task['real']['url'])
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


def deepseek(prompt, data, limit=700):
    token=os.getenv('DEEPSEEK_API_KEY')
    if not token:
        raise HTTPException(503,'后端未设置 DEEPSEEK_API_KEY')
    try:
        response=httpx.post('https://api.deepseek.com/chat/completions',
            headers={'Authorization':'Bearer '+token},timeout=35,
            json={'model':MODEL,'thinking':{'type':'disabled'},'response_format':{'type':'json_object'},
                  'temperature':0,'max_tokens':limit,
                  'messages':[{'role':'system','content':prompt},{'role':'user','content':json.dumps(data,ensure_ascii=False)}]})
        if response.status_code!=200:
            raise HTTPException(502,f'DeepSeek 请求失败 · HTTP {response.status_code}')
        body=response.json()
        return json.loads(body['choices'][0]['message']['content']),body['id']
    except (httpx.HTTPError,KeyError,IndexError,ValueError,TypeError) as error:
        raise HTTPException(502,'DeepSeek 未返回有效结果，请重试') from error


@app.post('/api/ai/{identifier}/{mode}')
def ai(identifier:str,mode:str,request:Request):
    require(ai_lock.acquire(blocking=False),'DeepSeek 正在处理上一项请求')
    try:
        with database() as connection:
            task=get_task(connection,identifier)
        if mode=='predict':
            require(task['stage']=='open' and now().isoformat()<task['deadline'] and not visible(task,request.state.uid)['mine'],'当前任务不可预测')
            if str(request.state.uid) in task.get('draft',{}):
                return task['draft'][str(request.state.uid)]
            prompt=('你是跨境采购分析员。仅根据工程量和四档历史频数预测中标后45天海运进口量。'
                    '按把握从高到低返回全部5个品类，hs为六位字符串，tier仅为0、1-2、3-9、10+四种字符串，'
                    'p为置信度0到100的整数且为5的倍数。只返回JSON，格式为'
                    '{"predictions":[{"hs":"841583","tier":"3-9","p":70}]}')
            data={key:task[key] for key in ('title','amount','boq','state')}
            data['candidates']=candidates(task)
            prompt+='同时从 candidates 选择一个预计中标企业，在 JSON 顶层输出 bidder 原始企业全名。'
            reply,request_id=deepseek(prompt,data)
            try:
                predictions=[Prediction.model_validate(item).model_dump() for item in reply['predictions']]
                if len(predictions)!=len(task['boq']):
                    raise ValueError()
                submit(dict(task,entries=[]),request.state.uid,predictions,keys,reply["bidder"])
            except (ValidationError,ValueError,TypeError,KeyError,HTTPException) as error:
                raise HTTPException(502,'模型预测未通过格式校验，请重试') from error
            field='draft'
            result={'predictions':predictions,'bidder':reply['bidder'],'note':str(reply.get('note',''))[:1500]}
        elif mode=='review':
            require('snapshot' in task,'请先完成提单验证')
            if 'review' in task:
                return task['review']
            prompt=('独立复核提单。按bill去重，企业名忽略大小写后精确匹配winner，只计0<=day<45。'
                    '每个hs按 units40*2+units20 汇总，缺失记0，超过cap记null。只返回JSON，形如'
                    '{"actual":{"841583":3},"summary":"一句中文复核结论"}，actual必须含清单全部HS编码。')
            source=next(node for node in task['nodes'] if node['snapshot']==task['snapshot'])
            reply,request_id=deepseek(prompt,dict(winner=task['winner'],records=source['records'],
                caps={item['hs']:item['cap'] for item in task['boq']}))
            if not isinstance(reply,dict) or not isinstance(reply.get('actual'),dict) or set(reply['actual'])!=set(task['actual']) or any(
                value is not None and type(value)!=int for value in reply['actual'].values()):
                raise HTTPException(502,'模型复核缺少有效柜量，请重试')
            field='review'
            result=dict(actual=reply['actual'],passed=reply['actual']==task['actual'],
                        summary=str(reply.get('summary',''))[:120])
        else:
            raise HTTPException(404,'未知操作')
        result.update(model=MODEL,request=request_id,at=now().isoformat())
        with database() as connection:
            current=get_task(connection,identifier)
            require(current['version']==task['version'],'任务状态已更新，请刷新')
            if field=='draft':
                current.setdefault('draft',{})[str(request.state.uid)]=result
            else:
                current[field]=result
            save(connection,current, bump=field!='draft')
        return result
    finally:
        ai_lock.release()


REPORT_PROMPT = (
    '你是跨境采购研究员。根据招标清单、矿工密封的调研说明和行业新闻标题，整理一份给买方的交付文档。'
    '只能使用输入中的数字和事实，不得编造企业、金额、日期或新闻内容。'
    '只返回 JSON：{"note":"一句交付说明","findings":[{"text":"一条调研结果","basis":"所依据的输入"}],'
    '"reasoning":[{"step":"步骤名","text":"该步如何得出"}]}。findings 3 到 5 条，reasoning 3 到 5 步，中文。')


@app.post('/api/report/{key}')
def report(key:str, request:Request):
    uid=request.state.uid
    with database() as connection:
        tasks=[decode(row[0]) for row in connection.execute('select body from projects')]
        row=connection.execute('select task,miner,hs,price,at from orders where buyer=? and key=?',(uid,key)).fetchone()
    require(row,'请先解锁该线索')
    identifier,miner,hs,cost,at=row
    task=next(item for item in tasks if item['id']==identifier)
    entry=next(item for item in task['entries'] if item['uid']==miner)
    item=next(value for value in entry['predictions'] if value['hs']==hs)
    require(task['stage']=='awarded','当前线索不可购买')
    if key in task.get('reports',{}):
        return task['reports'][key]
    goods=next(value for value in task['boq'] if value['hs']==hs)
    feed=news(hs)
    data=dict(project=dict(title=task['title'],state=task['state'],amount=task['amount']),
              winner=task['winner'], sector=sector(hs), item=dict(name=goods['name'],hs=hs,
              quantity=goods['quantity'],unit=goods['unit'],history=goods['history']),
              forecast=dict(tier=item['tier'],confidence=item['p']),
              miner=dict(uid=miner,bidder=entry.get('bidder'),note=entry.get('note','')),
              news=[dict(title=value['title'],source=value['source'],date=value['date']) for value in feed['items']])
    reply,request_id=deepseek(REPORT_PROMPT,data,limit=1200)
    try:
        findings=[dict(text=str(value['text'])[:200],basis=str(value['basis'])[:120]) for value in reply['findings']][:5]
        reasoning=[dict(step=str(value['step'])[:40],text=str(value['text'])[:300]) for value in reply['reasoning']][:5]
        note=str(reply['note'])[:200]
    except (KeyError,TypeError,ValueError) as error:
        raise HTTPException(502,'交付文档生成失败，请重试') from error
    require(findings and reasoning and note,'交付文档内容不完整，请重试')
    base=dict(key=key,task=identifier,sector=sector(hs),winner=task['winner'],tier=item['tier'],p=item['p'],
              price=cost,bought=at,generated=now().isoformat(),model=MODEL,request=request_id,
              note=note,findings=findings,reasoning=reasoning,
              news=feed['items'],news_source=dict(provider=feed['provider'],mode=feed['mode'],query=feed['query']),
              project=data['project'],item=data['item'],
              miner=dict(uid=miner,bidder=entry.get('bidder'),at=entry['at'],note=entry.get('note','')),
              contact=f"procurement+{identifier.lower()}@example.com")
    base['hash']=digest(base)
    with database() as connection:
        current=get_task(connection,identifier)
        require(current['version']==task['version'],'任务状态已更新，请刷新')
        current.setdefault('reports',{})[key]=base
        save(connection,current,bump=False)
    return base


@app.get('/api/weights')
def weights():
    with database() as connection:
        miners=standings([decode(row[0]) for row in connection.execute('select body from projects')])
    return dict(network='local',netuid=None,broadcast=False,
                uids=[miner['uid'] for miner in miners],
                weights=[miner['weight'] for miner in miners])


app.mount('/',StaticFiles(directory=ROOT/'public',html=True),name='public')
if __name__=='__main__':
    if '--open' in sys.argv:
        import webbrowser
        from threading import Timer
        Timer(1.5,webbrowser.open,args=('http://127.0.0.1:8176/',)).start()
    uvicorn.run(app,host='127.0.0.1',port=8176)

