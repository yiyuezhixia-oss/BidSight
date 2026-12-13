import json
from pathlib import Path
from datetime import datetime, timezone

import httpx

ROOT=Path(__file__).resolve().parent


def fetch(row):
    identifier=row['url'].split('/')[-1]
    url=f'https://api.usaspending.gov/api/v2/awards/{identifier}/'
    response=httpx.get(url,timeout=12)
    response.raise_for_status()
    data=response.json()
    recipient=data['recipient']
    return dict(code=data['piid'],winner=recipient['recipient_name'],uei=recipient.get('recipient_uei'),
                signed=data.get('date_signed'),source=url,description=data.get('description'),
                agency=(data.get('awarding_agency') or {}).get('toptier_agency',{}).get('name'),
                retrieved=datetime.now(timezone.utc).isoformat())


if __name__=='__main__':
    from concurrent.futures import ThreadPoolExecutor
    rows=[]
    for keyword in ['HVAC','Elevator','Valve','Electrical']:
        rows.extend(json.loads((ROOT/f'{keyword}.json').read_text(encoding='utf-8'))['rows'])
    out=ROOT/'contract-details.json'
    saved=json.loads(out.read_text(encoding='utf-8')) if out.exists() else {}
    pending={row['url']:row for row in rows if row['url'] not in saved}
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs={url:pool.submit(fetch,row) for url,row in pending.items()}
        for url,job in jobs.items():
            try:
                saved[url]=job.result()
            except (httpx.HTTPError,KeyError,TypeError,ValueError):
                print('Missing:',url)
    out.write_text(json.dumps(saved,indent=2,ensure_ascii=False),encoding='utf-8')
    print('Contracts:',len(saved))

