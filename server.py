import json
import os
import sys
import sqlite3
import secrets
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

from sources import router
from engine import (candidates, PROJECTS, STAKES, TIERS, Ed25519PrivateKey, award, create_task,
                    digest, require, settle, standings, submit, now)

ROOT = Path(__file__).resolve().parent
DB = Path(os.getenv('BIDSIGHT_DB', ROOT/'demo.sqlite'))
KEYFILE = DB.with_suffix('.key')
if not KEYFILE.exists():
    KEYFILE.write_bytes(Fernet.generate_key())
vault = Fernet(KEYFILE.read_bytes())


def decode(record):
    return json.loads(vault.decrypt(record))


MODEL = 'deepseek-flash'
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
                uid=100+connection.execute('select count(*) from accounts').fetchone()[0]
                connection.execute('insert into accounts values(?,?,?)',(uid,digest(token),500))
            else:
                uid=account[0]
            request.state.uid=uid
    response=await call_next(request)
    if token and token!=request.cookies.get('bs_session'):
        response.set_cookie('bs_session',token,httponly=True,samesite='strict',max_age=2592000)
    response.headers['Cache-Control']='no-store'
    return response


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


@app.post('/api/unlock/{identifier}/{miner}/{hs}')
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


@app.get('/api/state')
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


@app.post('/api/tasks/{identifier}/{action}')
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


def deepseek(prompt, data):
    token=os.getenv('DEEPSEEK_API_KEY')
    if not token:
        raise HTTPException(503,'后端未设置 DEEPSEEK_API_KEY')
    try:
        response=httpx.post('https://api.deepseek.com/chat/completions',
            headers={'Authorization':'Bearer '+token},timeout=35,
            json={'model':MODEL,'thinking':{'type':'disabled'},'response_format':{'type':'json_object'},
                  'temperature':0,'max_tokens':700,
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
            result={'predictions':predictions,'bidder':reply['bidder']}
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

