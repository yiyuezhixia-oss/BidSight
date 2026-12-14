import csv
import io
import os
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient

temporary = tempfile.TemporaryDirectory()
os.environ['BIDSIGHT_DB'] = str(Path(temporary.name)/'test.sqlite')
import server
from engine import digest, check, tier, REAL_PROJECTS
from verify import verify


class Flow(unittest.TestCase):
    def test_private_until_settlement(self):
        seller, buyer, visitor = [TestClient(server.app) for _ in range(3)]
        identity = seller.get('/api/state').json()['uid']
        start=seller.get('/api/state').json()
        with server.database() as connection:
            start_accounts={uid:(balance,earned,validator_earned) for uid,balance,earned,validator_earned in
                            connection.execute('select uid,balance,earned,validator_earned from accounts')}
        identifier = seller.post('/api/publish/0',json={}).json()['id']
        def task(client):
            return next(item for item in client.get('/api/state').json()['tasks'] if item['id']==identifier)
        def operate(action,expected=200,**body):
            response=seller.post(f'/api/tasks/{identifier}/{action}',json={'version':task(seller)['version'],'bidder':task(seller)['candidates'][0],**body})
            self.assertEqual(response.status_code,expected,response.text[:120])
            return response.json()

        answers=[dict(hs=item['hs'],tier='3-9',p=70) for item in task(seller)['boq'][:5]]
        real=next(row for row in seller.get('/api/state').json()['tasks'] if row['id']==identifier)['source']
        self.assertEqual(real,'USAspending')
        operate('submit',409,predictions=answers[:2])
        operate('submit',409,predictions=answers+[dict(answers[0],hs=answers[0]['hs'])])
        operate('submit',409,predictions=[dict(answer,p=77) for answer in answers])
        signed=operate('submit',predictions=answers)['mine']
        operate('submit',409,predictions=answers)
        operate('verify',409)
        self.assertIsNone(task(buyer)['mine'])
        self.assertNotIn('entries',task(buyer))
        self.assertTrue(operate('award')['winner'])
        operate('verify',409)
        signed_at='2023-03-20'
        buffer=io.StringIO()
        writer=csv.writer(buffer)
        writer.writerow(['bill','importer','hs','arrival','units20','units40'])
        for index,(hs,teu) in enumerate([(item['hs'],index*3) for index,item in enumerate(task(seller)['boq'][:5],1)],1):
            writer.writerow([f'BL{index}',task(seller)['winner'],hs,signed_at,0,teu])
        bills=buffer.getvalue()
        with server.database() as connection:
            stored=server.decode(connection.execute('select body from projects where id=?',(identifier,)).fetchone()[0])
            stored['disagreement']=True
            server.save(connection,stored)
        operate('evidence',csv=bills,bills=[{'hs':'841583'}])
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
        lead_key=path.rsplit('/',1)[1]
        self.assertEqual(seller.post(path,json={'price':10}).status_code,409)
        for _ in range(2):
            self.assertEqual(buyer.post(path,json={'price':10}).status_code,200)
        self.assertEqual(buyer.get('/api/state').json()['balance'],start['balance']-10)
        self.assertEqual(seller.get('/api/state').json()['income'],start['income']+7)
        flow=buyer.get('/api/state').json()['flow']
        self.assertEqual(flow['volume'],start['flow']['volume']+10)
        self.assertEqual(flow['minerIncome'],0)
        self.assertEqual(flow['reserve'],start['flow']['reserve']+2)
        self.assertEqual(flow['validatorIncome'],start['flow']['validatorIncome']+1)
        self.assertEqual(flow['buyerSpend'],start['flow']['buyerSpend']+10)
        self.assertEqual(flow['ledger'][0]['buyer'],buyer.get('/api/state').json()['uid'])
        self.assertNotIn('tier',listing(visitor)[0])
        self.assertEqual(sum('tier' in lead for lead in listing(buyer)),1)
        self.assertEqual(listing(buyer)[0]['p'],70)
        result=operate('verify')
        self.assertEqual(result['support'],75)
        self.assertEqual(result['actual']['841583'],6)
        package={'task':result,'publicKeys':buyer.get('/api/state').json()['validators']}
        self.assertEqual(verify(package),result['nodes'][0]['result'])
        self.assertEqual(len(result['results']),1)
        self.assertEqual(listing(visitor),[])
        self.assertEqual(len(buyer.get('/api/state').json()['orders']),1)
        self.assertEqual(visitor.get('/api/state').json()['orders'],[])
        self.assertEqual(task(visitor)['revealed'][-1]['proof'],signed['proof'])
        self.assertTrue(operate('audit')['audit']['passed'])
        with server.database() as connection:
            ledger=connection.execute('select entry,uid,kind,amount from ledger where entry like ? order by entry',(lead_key+'%',)).fetchall()
            accounts={uid:(balance,earned,validator_earned) for uid,balance,earned,validator_earned in
                      connection.execute('select uid,balance,earned,validator_earned from accounts')}
        by_kind={}
        for _,_,kind,amount in ledger:
            by_kind[kind]=by_kind.get(kind,0)+amount
        self.assertEqual(by_kind,{'buyer':-10,'miner':7,'reserve':2,'validator':1})
        self.assertEqual(sum(amount for _,_,_,amount in ledger),0)
        self.assertEqual(accounts[identity][1],start_accounts[identity][1]+7)
        self.assertEqual(accounts[100][0],start_accounts[100][0]+1)
        self.assertEqual(accounts[100][2],start_accounts[100][2]+1)
        flow=buyer.get('/api/state').json()['flow']
        self.assertEqual(flow['settledOrders'],start['flow']['settledOrders']+1)
        self.assertEqual(flow['winningOrders'],start['flow']['winningOrders']+1)
        self.assertEqual(flow['buyerValue'],start['flow']['buyerValue']+10)
        self.assertEqual(flow['buyerLoss'],start['flow']['buyerLoss'])
        self.assertEqual(buyer.post(path,json={'price':10}).status_code,409)
        self.assertAlmostEqual(sum(row['weight'] for row in seller.get('/api/state').json()['miners']),
                               1 if any(row['count'] for row in seller.get('/api/state').json()['miners']) else 0)
        self.assertEqual(len(set(node['result'] for node in result['nodes'])),1)
        self.assertEqual([tier(value) for value in [0,1,2,3,9,10]],['0','1-2','1-2','3-9','3-9','10+'])
        signatures=signed.pop('signatures')
        self.assertEqual(signed.pop('proof'),digest(signed))
        self.assertTrue(check(server.keys,signed,signatures))
        signed['predictions'][0]['p']=90
        self.assertFalse(check(server.keys,signed,signatures))

    def test_evidence_gates_economy(self):
        buyer=TestClient(server.app)
        owner=TestClient(server.app)
        start=buyer.get('/api/state').json()
        identifier=owner.post('/api/publish/1',json={}).json()['id']
        def task(client):
            return next(item for item in client.get('/api/state').json()['tasks'] if item['id']==identifier)
        answers=[dict(hs=item['hs'],tier='0',p=50) for item in task(owner)['boq'][:5]]
        owner.post(f'/api/tasks/{identifier}/submit',json={'version':task(owner)['version'],
            'bidder':task(owner)['candidates'][0],'predictions':answers,'note':''})
        owner.post(f'/api/tasks/{identifier}/award',json={'version':task(owner)['version']})
        lead=next(item for item in buyer.get('/api/state').json()['leads'] if item['task']==identifier)
        path='/api/unlock/'+lead['key']
        lead_key=lead['key']
        self.assertEqual(buyer.post(path,json={'price':10}).status_code,200)
        self.assertEqual(owner.post(f'/api/tasks/{identifier}/verify',
                                    json={'version':task(owner)['version']}).status_code,409)
        with server.database() as connection:
            before=connection.execute('select count(*) from ledger where entry like ?',(lead_key+'%',)).fetchone()[0]
        row=next(item for item in buyer.get('/api/state').json()['flow']['ledger'] if item['key']==lead_key)
        self.assertIsNone(row['hit'])
        signed=REAL_PROJECTS[1]['signed']
        buffer=io.StringIO()
        writer=csv.writer(buffer)
        writer.writerow(['bill','importer','hs','arrival','units20','units40'])
        for index,item in enumerate(task(owner)['boq'][:5],1):
            writer.writerow([f'BL{index}',task(owner)['winner'],item['hs'],signed,0,1])
        owner.post(f'/api/tasks/{identifier}/evidence',json={'version':task(owner)['version'],
                                                              'bills':[{'hs':answers[0]['hs']}],'csv':buffer.getvalue()})
        result=owner.post(f'/api/tasks/{identifier}/verify',json={'version':task(owner)['version']})
        self.assertEqual(result.status_code,200)
        self.assertEqual(result.json()['stage'],'settled')
        with server.database() as connection:
            after=connection.execute('select count(*) from ledger where entry like ?',(lead_key+'%',)).fetchone()[0]
        self.assertEqual(after,before)
        flow=buyer.get('/api/state').json()['flow']
        self.assertEqual(flow['settledOrders'],start['flow']['settledOrders']+1)
        row=next(item for item in flow['ledger'] if item['key']==lead_key)
        self.assertIn(row['hit'],(True,False))


if __name__=='__main__':
    unittest.main()

