import unittest, threading, json, time
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
from game import Game, DECKS
from server import Handler
class Rules(unittest.TestCase):
 def setUp(self):
  self.g=Game()
  for n in 'ABC': self.g.join(n)
  self.g.startturn()
 def test_loan_cap_payoff_reborrow(self):
  g=self.g;p=g.p[0];p['cash']=40000
  with self.assertRaises(ValueError): g.action(0,'borrow',{'amount':601})
  g.action(0,'borrow',{'amount':600});self.assertEqual((p['loan'],p['cash']),(60000,100000))
  with self.assertRaises(ValueError): g.action(0,'borrow',{'amount':1})
  for _ in range(4):g.startturn()
  self.assertEqual(p['loan'],36000);g.action(0,'payoff',{});self.assertEqual((p['loan'],p['cash']),(0,40000));g.action(0,'borrow',{'amount':251});self.assertEqual(p['loan'],25100)
 def test_loan_exact_cents_stop(self):
  g=self.g;p=g.p[0];g.action(0,'borrow',{'amount':251})
  for _ in range(9):g.startturn()
  self.assertEqual(p['loan'],2510);g.startturn();self.assertEqual((p['loan'],p['cash']),(0,150000));g.startturn();self.assertEqual(p['cash'],150000)
 def test_auction(self):
  g=self.g;g.p[0]['pos']=1;g.phase='buy';g.extra=True;g.action(0,'auction',{});g.action(1,'bid',{'amount':87})
  with self.assertRaises(ValueError):g.action(2,'bid',{'amount':87})
  with self.assertRaises(ValueError):g.action(0,'bid',{'amount':100})
  g.action(2,'bid',{'amount':88});g.action(0,'fold',{});g.action(1,'fold',{});self.assertEqual((g.d[1]['owner'],g.p[2]['cash'],g.phase,g.turn),(2,141200,'roll',0))
 def test_no_bids(self):
  g=self.g;g.auction(1,0)
  for i in (1,2,0):g.action(i,'fold',{})
  self.assertIsNone(g.d[1]['owner']);self.assertEqual(g.phase,'end')
 def test_cards(self):
  g=self.g;all_cards=sum(DECKS.values(),[]);self.assertEqual((all_cards.count(('target',0)),all_cards.count(('walk',0))),(2,1))
  g.p[0]['cards']=[('target','chance'),('walk','chest')];g.action(0,'target',{'target':1});self.assertEqual(g.p[1]['jail'],1)
  g.phase='buy';g.p[0]['pos']=1;g.action(0,'walk',{});self.assertIsNone(g.au);self.assertIsNone(g.d[1]['owner']);self.assertEqual(g.p[0]['cards'],[])
 def test_unpaid_installment(self):
  g=self.g;g.action(0,'borrow',{'amount':600});g.p[0]['cash']=0;g.startturn();self.assertEqual(g.phase,'debt');g.d[1]['owner']=0;g.action(0,'mortgage',{'j':1});g.d[3]['owner']=0;g.action(0,'mortgage',{'j':3});g.action(0,'pay',{});self.assertEqual((g.phase,g.p[0]['loan'],g.p[0]['cash']),('roll',54000,0))
class Multiplayer(unittest.TestCase):
 def test_two_clients(self):
  server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(server.server_address[1])
  def call(path,x=None,key=None):
   h={'Content-Type':'application/json'}
   if key:h['Authorization']='Bearer '+key
   with urlopen(Request(base+path,data=json.dumps(x).encode() if x is not None else None,headers=h),timeout=5) as r: return json.load(r)
  try:
   a=call('/api/create',{'name':'Ada'});room=a['room'];b=call('/api/join',{'name':'Ben','room':room});received=[]
   waiter=threading.Thread(target=lambda:received.append(call('/api/state?room='+room+'&rev='+str(b['state']['rev']),key=b['key'])),daemon=True);waiter.start();time.sleep(.05)
   st=call('/api/action',{'room':room,'action':'start','rev':b['state']['rev']},a['key']);waiter.join(3)
   self.assertTrue(received,'Second client did not receive an update.');self.assertEqual(received[0]['rev'],st['rev']);self.assertEqual(received[0]['turn'],st['turn']);self.assertEqual(received[0]['phase'],'roll')
   key=(a,b)[st['turn']]['key']; st=call('/api/action',{'room':room,'action':'borrow','amount':500,'rev':st['rev']},key);self.assertEqual(st['p'][st['turn']]['loan'],50000)
   with self.assertRaises(HTTPError):call('/api/action',{'room':room,'action':'roll','rev':st['rev']},(a,b)[1-st['turn']]['key'])
  finally:server.shutdown();server.server_close()
