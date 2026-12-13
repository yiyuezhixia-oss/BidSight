import hashlib
import json
import re
import shutil
import sys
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
index.write_text(index.read_text(encoding='utf8').replace('<html lang','<html data-portable lang').replace('<button data-action="film">▷　观看产品视频</button>','<a href="#evidence">核对合同与提单 ↗</a>'),encoding='utf8')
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
code+=block(server,'ROOT =','app = FastAPI')+block(server,'@contextmanager',"@app.middleware")
code+="""    initial.execute("insert or ignore into accounts values(100,'demo',500)")
"""
code+=block(server,'def visible','class Prediction')+block(server,'def operate','def deepseek')+block(server,'def weights','app.mount')
code+=block(sources,'def awards','    payload={')+"    raise HTTPException(404,'缺少合同快照')\n"
code+=block(sources,'def canonical',"@router.get('/api/finney')")
code+=(base/'pages/dispatch.py').read_text(encoding='utf8')
code=re.sub('^@(router|app).*$','',code,flags=re.M)
compile(code,'workspace.py','exec')
(data/'workspace.py').write_text(code,encoding='utf8')
