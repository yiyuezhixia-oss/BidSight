import csv
import io
import unittest
from datetime import date, timedelta
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient
from fastapi import FastAPI
import sources

app=FastAPI()
app.include_router(sources.router)


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(app)
        self.contract=self.client.get('/api/awards/HVAC').json()['rows'][0]
        self.start=date.fromisoformat(self.contract['details']['signed'])
        self.company=self.contract['winner']

    def check(self, rows, status=200, **changes):
        buffer=io.StringIO()
        writer=csv.writer(buffer)
        writer.writerow(['bill','importer','hs','arrival','units20','units40'])
        for bill,company,hs,day,small,large in rows:
            writer.writerow([bill,company,hs,(self.start+timedelta(days=day)).isoformat(),small,large])
        payload={'url':self.contract['url'],'date':self.start.isoformat(),'company':self.company,
                 'tier':'3-9','hs':'841583','csv':buffer.getvalue()}
        response=self.client.post('/api/check',json={**payload,**changes})
        self.assertEqual(response.status_code,status)
        return response.json()

    def test_contracts_and_details(self):
        for keyword in ('HVAC','Elevator','Electrical','Valve','Steel','Pump','Transformer','Roofing','Refrigeration'):
            data=self.client.get('/api/awards/'+keyword).json()
            self.assertEqual(len(data['rows']),8)
            for row in data['rows']:
                self.assertEqual(row['code'],row['code'])
                self.assertTrue(row['url'].startswith('https://www.usaspending.gov/award/'))

    def test_timeout_retains_source(self):
        with patch('sources.httpx.post',side_effect=httpx.ReadTimeout('test')):
            self.assertEqual(self.client.get('/api/awards/HVAC?refresh=true').json()['mode'],'fallback')

    def test_missing_never_zero(self):
        result=self.check([],tier='0')
        self.assertIsNone(result['amount'])
        self.assertEqual(result['volume'],'证据不足')

    def test_match_and_deduplicate(self):
        first=['BL001',self.company.lower(),'8415.83',0,1,1]
        last=['BL002',self.company,'841583',44,0,2]
        result=self.check([first,first,last])
        self.assertEqual(result['amount'],7)
        self.assertEqual(result['rows'][1]['reason'],'重复提单')
        self.assertEqual(result['volume'],'一致')
        self.assertEqual(result['hash'],self.check([first,first,last])['hash'])
        self.assertNotEqual(result['hash'],self.check([first,last])['hash'])

    def test_exclusions(self):
        result=self.check([['B1','unrelated','841583',4,1,1],
                           ['B2',self.company,'853710',4,1,1],
                           ['B3',self.company,'841583',-1,1,1],
                           ['B4',self.company,'841583',45,1,1]])
        self.assertEqual([row['reason'] for row in result['rows']],['主体不符','HS 不符','窗口外','窗口外'])
        self.assertIsNone(result['amount'])

    def test_conflicting_bill(self):
        result=self.check([['BL1',self.company,'841583',2,1,1],['BL1',self.company,'841583',2,1,2]])
        self.assertIsNone(result['amount'])
        self.assertIn('冲突',result['message'])

    def test_forecast_mismatch(self):
        result=self.check([['B1',self.company,'841583',5,0,5]],company='Another company')
        self.assertEqual(result['company'],'冲突')
        self.assertEqual(result['volume'],'冲突')

    def test_wrong_date(self):
        self.assertEqual(self.check([],date='2020-01-01')['source'],'日期有差异')

    def test_invalid_inputs(self):
        self.check([],422,csv='x,y,z')
        self.check([],422,date='invalid')
        self.check([],409,hs='12')
        self.check([],409,url='unknown')
        self.check([['BL',self.company,'841583',0,-1,1]],422)

    def test_contract_conflict(self):
        with patch.dict(sources.catalog[self.contract['url']]['details'],winner='Different'):
            self.assertEqual(self.check([])['source'],'冲突')


if __name__=='__main__':
    unittest.main()

