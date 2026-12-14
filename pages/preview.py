import json
import os
import sys
import tempfile
from types import SimpleNamespace
from pathlib import Path

base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base))
with tempfile.TemporaryDirectory() as storage:
    os.environ['BIDSIGHT_DB']=str(Path(storage)/'examples.sqlite')
    os.environ.pop('DEEPSEEK_API_KEY',None)
    import server
    from sources import awards
    with server.database() as connection:
        connection.execute("insert or replace into accounts(uid,token,balance) values(100,'example',500)")
    example=server.state(SimpleNamespace(state=SimpleNamespace(uid=100)))
    assert not example['orders'] and not example['configured']
    data={'state':example,'weights':server.weights(),'awards':{key:awards(key) for key in ['HVAC','Elevator','Valve','Electrical','Steel','Pump','Transformer','Roofing','Refrigeration']}}
    (base/'docs/preview.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf8')
