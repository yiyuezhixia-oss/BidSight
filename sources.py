import csv
import json
import xml.etree.ElementTree as ET
from websockets.sync.client import connect
from websockets.exceptions import WebSocketException
import io
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote, quote_plus

import httpx
from fastapi import APIRouter, HTTPException
from engine import require, tier, TIERS, digest, SECTORS

router = APIRouter()
catalog = {}
FEEDS = (('Google News', 'https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en'),
         ('Bing News', 'https://www.bing.com/news/search?q={q}&format=RSS'))
NEWS_FILE = Path(__file__).with_name('News.json')
news_cache = {}


@router.get('/api/awards/{keyword}')
def awards(keyword:str,refresh:bool=False):
    require(keyword in ('HVAC','Elevator','Electrical','Valve','Steel','Pump','Transformer','Roofing','Refrigeration'),'未知品类')
    source=Path(__file__).with_name(keyword+'.json')
    cached=json.loads(source.read_text(encoding='utf-8')) if source.exists() else None
    path=Path(__file__).with_name('contract-details.json')
    details=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    if cached:
        for row in cached['rows']:
            row['details']=details.get(row['url'])
    if cached and not refresh:
        catalog.update({row['url']:row for row in cached['rows']})
        return dict(cached,mode='snapshot')
    payload={'filters':{'award_type_codes':['A','B','C','D'],'keywords':[keyword],'time_period':[{'start_date':'2025-01-01','end_date':'2025-12-31'}],'agencies':[{'type':'awarding','tier':'toptier','name':'General Services Administration'}]},'fields':['Award ID','Recipient Name','Awarding Agency','Description','Start Date','Award Amount'],'sort':'Award Amount','order':'desc','limit':8,'page':1}
    try:
        response=httpx.post('https://api.usaspending.gov/api/v2/search/spending_by_award/',json=payload,timeout=7)
        response.raise_for_status()
        records=[]
        for item in response.json()['results']:
            if not item.get('Recipient Name') or not item.get('Award ID'):
                continue
            row=dict(code=item['Award ID'],winner=item['Recipient Name'],start=item['Start Date'],
                     description=item['Description'] or '未披露',amount=item['Award Amount'],
                     url='https://www.usaspending.gov/award/'+quote(item['generated_internal_id'],safe=''))
            records.append(row)
            row['details']=details.get(row['url'])
            catalog[row['url']]=row
        return dict(rows=records,at=datetime.now(timezone.utc).isoformat(),mode='live')
    except (httpx.HTTPError,KeyError,TypeError,ValueError) as error:
        if cached:
            catalog.update({row['url']:row for row in cached['rows']})
            return dict(cached,mode='fallback')
        raise HTTPException(502,'USAspending 查询失败，请重试') from error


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


@router.post('/api/check')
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

@router.get('/api/evidence-test')
def run_cases():
    contract=awards('HVAC')['rows'][0]
    details=json.loads(Path(__file__).with_name('contract-details.json').read_text(encoding='utf8'))
    info=details.get(contract['url'],{})
    company=info.get('winner') or contract['winner']
    start=date.fromisoformat(info.get('signed') or contract['start'])
    def bill(bill_id, days, units20=0, units40=0, importer=company, hs='841583'):
        return ','.join([bill_id,'"'+importer.replace('"','""')+'"',hs,(start+timedelta(days=days)).isoformat(),str(units20),str(units40)])
    cases=[
        ('首日及第 44 日合并',bill('A',0,1,1)+'\n'+bill('B',44,0,1),5,'匹配'),
        ('提单去重',bill('A',3,1,1)+'\n'+bill('A',3,1,1),3,'重复提单'),
        ('其他进口企业',bill('A',3,2,0,importer='Other Company'),0,'主体不符'),
        ('品类错配',bill('A',3,2,0,hs='730890'),0,'HS 不符'),
        ('到港逾期',bill('A',45,2,0),0,'窗口外'),
        ('同号数量矛盾',bill('A',3,1,1)+'\n'+bill('A',3,1,2),None,'同号冲突'),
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


@router.get('/api/finney')
def finney():
    try:
        with connect('wss://entrypoint-finney.opentensor.ai:443',open_timeout=10,close_timeout=1) as node:
            node.send(json.dumps(dict(jsonrpc='2.0',id=1,method='chain_getHeader',params=[])))
            header=json.loads(node.recv(timeout=8))['result']
            return dict(network='Finney',block=int(header['number'],16)-1,hash=header['parentHash'])
    except (WebSocketException, OSError, KeyError, ValueError, TypeError) as error:
        raise HTTPException(502,'Finney 节点暂时不可用，请重试') from error


def parse_feed(content):
    items = []
    for node in ET.fromstring(content).findall('./channel/item'):
        title = (node.findtext('title') or '').strip()
        link = (node.findtext('link') or '').strip()
        source = (node.findtext('source') or '').strip()
        if not source and ' - ' in title:
            title, source = (part.strip() for part in title.rsplit(' - ', 1))
        if title and link.startswith('http'):
            items.append(dict(title=title, link=link, source=source,
                              date=(node.findtext('pubDate') or '').strip()))
    return items[:6]


def news_snapshot():
    return json.loads(NEWS_FILE.read_text(encoding='utf-8')) if NEWS_FILE.exists() else {}


def news(hs):
    query = SECTORS[hs][1]
    cached = news_cache.get(hs)
    if cached and (datetime.now(timezone.utc) - datetime.fromisoformat(cached['at'])).total_seconds() < 1800:
        return dict(cached)
    for provider, template in FEEDS:
        try:
            response = httpx.get(template.format(q=quote_plus(query)), timeout=8, follow_redirects=True,
                                 headers={'User-Agent': 'Mozilla/5.0'})
            response.raise_for_status()
            items = parse_feed(response.content)
        except (httpx.HTTPError, ET.ParseError, ValueError):
            continue
        if items:
            result = dict(mode='live', provider=provider, query=query, items=items,
                          at=datetime.now(timezone.utc).isoformat())
            news_cache[hs] = result
            try:
                NEWS_FILE.write_text(json.dumps({**news_snapshot(), hs: result}, ensure_ascii=False, indent=2),
                                     encoding='utf-8')
            except OSError:
                pass
            return dict(result)
    stored = news_snapshot().get(hs)
    if stored:
        return dict(stored, mode='snapshot')
    return dict(mode='none', provider='', query=query, items=[], at=datetime.now(timezone.utc).isoformat())

