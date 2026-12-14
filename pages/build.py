import hashlib
import json
import re
import shutil
import sys
import urllib.request
from datetime import datetime, timezone
from urllib.parse import quote_plus
from pathlib import Path

base=Path(__file__).resolve().parent.parent
site=base/'docs'
runtime=site/'runtime'
data=site/'data'
source=Path(sys.argv[1]) if len(sys.argv)>1 else runtime
for directory in [runtime,data]:
    directory.mkdir(exist_ok=True,parents=True)
for item in (base/'public').iterdir():
    if item.suffix in ('.css','.svg','.js','.html'):
        shutil.copy(item,site)
index=site/'index.html'
index.write_text(index.read_text(encoding='utf8').replace('<html lang','<html data-portable lang'),encoding='utf8')
for name in ('miner.html','validator.html'):
    path=site/name
    path.write_text(path.read_text(encoding='utf8').replace('<html lang','<html data-portable lang'),encoding='utf8')
shutil.copy(base/'pages/browser.js',site)
(site/'.nojekyll').touch()
for item in base.glob('*.json'):
    shutil.copy(item,data)
packages=json.loads((source/'pyodide-lock.json').read_text())['packages']
files=['pyodide-lock.json','pyodide.mjs','pyodide.asm.js','pyodide.asm.wasm','python_stdlib.zip']
for package in ['sqlite3','cryptography','openssl','cffi','pycparser','six']:
    entry=packages[package]
    files.append(entry['file_name'])
    assert hashlib.sha256((source/files[-1]).read_bytes()).hexdigest()==entry['sha256']
def refresh_news(keyword,query):
    url='https://news.google.com/rss/search?q='+quote_plus(query)+'&hl=en-US&gl=US&ceid=US:en'
    request=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
    with urllib.request.urlopen(request,timeout=10) as response:
        content=response.read()
    try:
        import xml.etree.ElementTree as ET
        items=[]
        for node in ET.fromstring(content).findall('./channel/item'):
            title=(node.findtext('title') or '').strip()
            link=(node.findtext('link') or '').strip()
            source=(node.findtext('source') or '').strip()
            if not source and ' - ' in title: title,source=(part.strip() for part in title.rsplit(' - ',1))
            if title and link.startswith('http'):
                items.append(dict(title=title,link=link,source=source,date=(node.findtext('pubDate') or '').strip()))
            if len(items)>=6: break
        if items:
            return dict(mode='live',provider='Google News',query=query,items=items,at=datetime.now(timezone.utc).isoformat())
    except ET.ParseError:
        pass
    return None
news_file=base/'News.json'
news_snapshot=json.loads(news_file.read_text(encoding='utf8')) if news_file.exists() else {}
for hs,query in {
    '841583':'US HVAC equipment imports','842810':'US elevator imports','853710':'US electrical equipment imports',
    '848180':'US industrial valve imports','730890':'US steel imports','841370':'US industrial pump imports',
    '850422':'US power transformer imports','850131':'US industrial motor imports','730840':'US roofing steel imports',
    '841850':'US refrigeration equipment imports'}.items():
    try:
        fresh=refresh_news(hs,query)
        if fresh: news_snapshot[hs]=fresh
    except (OSError,TimeoutError,ValueError) as error:
        print('news fallback',hs,type(error).__name__)
news_file.write_text(json.dumps(news_snapshot,ensure_ascii=False,indent=2),encoding='utf8')
if source.resolve()!=runtime.resolve():
    for name in files:
        shutil.copy(source/name,runtime)
engine=(base/'engine.py').read_text(encoding='utf8').replace('from fastapi import HTTPException','class HTTPException(Exception): pass')
(data/'engine.py').write_text(engine,encoding='utf8')
server=(base/'server.py').read_text(encoding='utf8')
sources=(base/'sources.py').read_text(encoding='utf8')
def block(text,start,end):
    return text[text.index(start):text.index(end,text.index(start))]
code='''from __future__ import annotations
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
'''
news_file=base/'News.json'
news_snapshot=json.loads(news_file.read_text(encoding='utf8')) if news_file.exists() else {}
code+="NEWS_SNAPSHOT = "+json.dumps(news_snapshot,ensure_ascii=False)+"\n"
code+=block(server,'ROOT =','app = FastAPI')+block(server,'@contextmanager',"@app.middleware")
code+="""    for uid in range(100,103):
        initial.execute("insert or ignore into accounts(uid,token,balance) values(?,?,500)",(uid,'validator-'+str(uid)))
    initial.execute("insert or ignore into accounts(uid,token,balance) values(100,'demo',500)")
"""
code+=block(server,'def visible','class Prediction')+block(server,'def operate','def deepseek')+block(server,'def weights','app.mount')
code+="""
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
"""
code+=block(sources,'def awards','    payload={')+"    raise HTTPException(404,'缺少合同快照')\n"
code+=block(sources,'def canonical',"@router.get('/api/finney')")
code+=(base/'pages/dispatch.py').read_text(encoding='utf8')
code=re.sub('^@(router|app).*$','',code,flags=re.M)
compile(code,'workspace.py','exec')
(data/'workspace.py').write_text(code,encoding='utf8')
