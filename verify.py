import json
import sys
from collections import Counter
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from engine import STAKES, digest, match, normalize, require, score


def verify(package):
    task = package['task']
    public = {name:Ed25519PublicKey.from_public_bytes(bytes.fromhex(value))
              for name,value in package['publicKeys'].items()}
    require(set(public)==set(STAKES), '节点清单错误')
    require(len(task['nodes'])==len(STAKES) and {node['name'] for node in task['nodes']}==set(STAKES),
            '节点重复或缺失')
    votes = Counter()
    for node in task['nodes']:
        require(digest(node['records'])==node['raw'], '原始记录哈希错误')
        require(digest(normalize(node['records']))==node['snapshot'], '节点快照不一致')
        votes[node['snapshot']] += STAKES[node['name']]
    fingerprint = digest(task['rows'])
    require(fingerprint==task['snapshot'] and votes[fingerprint]>=50 and
            votes[fingerprint]==task['support'], '规范快照未通过')
    actual = match(task,task['rows'])
    require(actual==task['actual'], '柜量错误')
    results = []
    for entry in task['revealed']:
        payload = {key:value for key,value in entry.items() if key not in ('proof','signatures')}
        require(payload['task']==task['id'] and payload['rules']==digest(task['boq'])
                and digest(payload)==entry['proof'], '提交内容不一致')
        valid=0
        for name,signature in entry['signatures'].items():
            public[name].verify(bytes.fromhex(signature),entry['proof'].encode())
            valid+=1
        require(valid>=2,'签名数量不足')
        results.append(score(task,actual,entry))
    require(results==task['results'],'逐项得分错误')
    signed = dict(task=task['id'],snapshot=fingerprint,result=digest(results))
    for node in task['nodes']:
        require(node['result']==signed['result'],'节点得分不一致')
        public[node['name']].verify(bytes.fromhex(node['signature']),digest(signed).encode())
    return signed['result']


if __name__=='__main__':
    print('Verified:',verify(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))))

