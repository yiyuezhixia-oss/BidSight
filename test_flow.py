import os
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient

temporary = tempfile.TemporaryDirectory()
os.environ['BIDSIGHT_DB'] = str(Path(temporary.name)/'test.sqlite')
import server
from engine import digest, check, tier
from verify import verify


class Flow(unittest.TestCase):
    def test_private_until_settlement(self):
        seller, buyer, visitor = [TestClient(server.app) for _ in range(3)]
        identity = seller.get('/api/state').json()['uid']
        identifier = seller.post('/api/publish/0',json={}).json()['id']
        def task(client):
            return next(item for item in client.get('/api/state').json()['tasks'] if item['id']==identifier)
        def operate(action,expected=200,**body):
            response=seller.post(f'/api/tasks/{identifier}/{action}',json={'version':task(seller)['version'],'bidder':task(seller)['candidates'][0],**body})
            self.assertEqual(response.status_code,expected,response.text[:120])
            return response.json()

        answers=[dict(hs=item['hs'],tier='3-9',p=70) for item in task(seller)['boq']]
        operate('submit',409,predictions=answers[:2])
        operate('submit',409,predictions=answers+[answers[0]])
        operate('submit',409,predictions=[dict(answer,p=77) for answer in answers])
        signed=operate('submit',predictions=answers)['mine']
        operate('submit',409,predictions=answers)
        operate('verify',409)
        self.assertIsNone(task(buyer)['mine'])
        self.assertNotIn('entries',task(buyer))
        self.assertNotIn('winner',operate('award'))
        self.assertEqual(buyer.post(f'/api/tasks/{identifier}/verify',
                                    json={'version':task(buyer)['version']}).status_code,409)
        self.assertNotIn('predictions',str(task(buyer)))
        def listing(client):
            return [lead for lead in client.get('/api/state').json()['leads']
                    if lead['task']==identifier and lead['uid']==identity]
        self.assertEqual(len(listing(buyer)),5)
        self.assertNotIn('tier',listing(buyer)[0])
        self.assertNotIn('hs',listing(buyer)[0])
        self.assertEqual({lead['sector'] for lead in listing(buyer)},{'暖通设备','电梯设备','电气控制','阀门五金','钢结构'})
        path='/api/unlock/'+next(lead for lead in listing(buyer) if lead['sector']=='暖通设备')['key']
        self.assertEqual(seller.post(path,json={'price':10}).status_code,409)
        for _ in range(2):
            self.assertEqual(buyer.post(path,json={'price':10}).status_code,200)
        self.assertEqual(buyer.get('/api/state').json()['balance'],490)
        self.assertEqual(seller.get('/api/state').json()['income'],7)
        self.assertNotIn('tier',listing(visitor)[0])
        self.assertEqual(sum('tier' in lead for lead in listing(buyer)),1)
        self.assertEqual(listing(buyer)[0]['p'],70)
        result=operate('verify')
        self.assertEqual(result['support'],75)
        self.assertEqual(result['actual']['841583'],6)
        package={'task':result,'publicKeys':buyer.get('/api/state').json()['validators']}
        self.assertEqual(verify(package),result['nodes'][0]['result'])
        self.assertEqual(len(result['results']),4)
        self.assertEqual(listing(visitor),[])
        self.assertEqual(len(buyer.get('/api/state').json()['orders']),1)
        self.assertEqual(visitor.get('/api/state').json()['orders'],[])
        self.assertEqual(task(visitor)['revealed'][-1]['proof'],signed['proof'])
        self.assertTrue(operate('audit')['audit']['passed'])
        self.assertEqual(buyer.post(path,json={'price':10}).status_code,409)
        self.assertAlmostEqual(sum(row['weight'] for row in seller.get('/api/state').json()['miners']),1)
        self.assertEqual(len(set(node['result'] for node in result['nodes'])),1)
        self.assertEqual([tier(value) for value in [0,1,2,3,9,10]],['0','1-2','1-2','3-9','3-9','10+'])
        signatures=signed.pop('signatures')
        self.assertEqual(signed.pop('proof'),digest(signed))
        self.assertTrue(check(server.keys,signed,signatures))
        signed['predictions'][0]['p']=90
        self.assertFalse(check(server.keys,signed,signatures))


if __name__=='__main__':
    unittest.main()

