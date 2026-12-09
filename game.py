import secrets, random, copy
rng=random.SystemRandom()
P=lambda n,c,v,r,b: dict(n=n,k='property',g=c,v=v,r=r,b=b)
S=lambda n,k,**kw: dict(n=n,k=k,**kw)
def rail(n): return S(n,'rail',v=200)
def util(n): return S(n,'utility',v=150)
B=[S('GO','go'),P('Copper Lane',0,60,[2,10,30,90,160,250],50),S('Community Chest','chest'),P('Foundry Road',0,60,[4,20,60,180,320,450],50),S('Income Tax','tax',v=200),rail('West Station'),P('Skyline Walk',1,100,[6,30,90,270,400,550],50),S('Chance','chance'),P('Cloud Street',1,100,[6,30,90,270,400,550],50),P('Horizon Avenue',1,120,[8,40,100,300,450,600],50),S('Jail / Visiting','visit'),P('Orchid Grove',2,140,[10,50,150,450,625,750],100),util('Power Company'),P('Rose Court',2,140,[10,50,150,450,625,750],100),P('Violet Square',2,160,[12,60,180,500,700,900],100),rail('North Station'),P('Amber Cross',3,180,[14,70,200,550,750,950],100),S('Community Chest','chest'),P('Cedar Market',3,180,[14,70,200,550,750,950],100),P('Saffron Place',3,200,[16,80,220,600,800,1000],100),S('Free Parking','park'),P('Ruby Ridge',4,220,[18,90,250,700,875,1050],150),S('Chance','chance'),P('Scarlet Street',4,220,[18,90,250,700,875,1050],150),P('Ember Boulevard',4,240,[20,100,300,750,925,1100],150),rail('East Station'),P('Gold Coast',5,260,[22,110,330,800,975,1150],150),P('Sunbeam Terrace',5,260,[22,110,330,800,975,1150],150),util('Water Works'),P('Marigold Park',5,280,[24,120,360,850,1025,1200],150),S('Go to Jail','jail'),P('Fern Crescent',6,300,[26,130,390,900,1100,1275],200),P('Garden Avenue',6,300,[26,130,390,900,1100,1275],200),S('Community Chest','chest'),P('Evergreen Drive',6,320,[28,150,450,1000,1200,1400],200),rail('South Station'),S('Chance','chance'),P('Sapphire Quay',7,350,[35,175,500,1100,1300,1500],200),S('Luxury Tax','tax',v=100),P('Crown Point',7,400,[50,200,600,1400,1700,2000],200)]
DECKS={'chance':[('target',0),('target',0),('free',0),('jail',0),('go',0),('move',39),('move',24),('move',11),('back',3),('cash',50),('cash',150),('cash',-15),('cash',-50),('rail',0),('utility',0),('repair',25)],'chest':[('walk',0),('free',0),('jail',0),('go',0),('cash',200),('cash',50),('cash',100),('cash',20),('cash',10),('cash',25),('cash',-50),('cash',-100),('cash',-150),('cash',45),('cash',100),('repair',40)]}
def need(v,m):
 if not v: raise ValueError(m)
def dollars(v):
 need(type(v) is int and 0<v<=100000000,'Enter a positive whole-dollar amount.'); return 100*v
def money(c): return f'${c/100:,.2f}'.removesuffix('.00')
def member(name): return dict(name=name, cash=150000,pos=0,jail=0,tries=0,out=False,cards=[],loan=0,part=0)
class Game:
 def __init__(self):
  self.p=[]; self.keys={}; self.turn=0; self.phase='lobby'; self.d=[dict(owner=None,level=0,mort=False) if b['k'] in ('property','rail','utility') else None for b in B]; self.deck=copy.deepcopy(DECKS)
  for deck in self.deck.values(): rng.shuffle(deck)
  self.log=[]; self.dice=[]; self.streak=0; self.extra=False; self.fresh=True; self.played=False; self.debt=None; self.au=None; self.queue=[]; self.trade=None; self.rev=0
 def join(self,name):
  need(self.phase=='lobby' and len(self.p)<6,'This room is full or has already started.'); name=str(name).strip()[:24]; need(name,'Enter a name.'); need(not any(p['name'].casefold()==name.casefold() for p in self.p),'That name is already used.'); key=secrets.token_urlsafe(24); self.keys[key]=len(self.p); self.p.append(member(name)); self.rev+=1; return key
 def say(self,s): self.log=(self.log+[s])[-40:]
 def nm(self,i): return self.p[i]['name']
 def alive(self): return [i for i,p in enumerate(self.p) if not p['out']]
 def next(self,i,allowed): return min(allowed,key=lambda j:(j-i-1)%len(self.p))
 def view(self,i):
  players=copy.deepcopy(self.p)
  for j,p in enumerate(players):
   p['cardCount']=len(p['cards'])
   if j!=i: p.pop('cards')
  return dict(you=i,p=players,board=B,d=self.d,turn=self.turn,phase=self.phase,dice=self.dice,log=self.log,auction=self.au,debt=self.debt,trade=self.trade,fresh=self.fresh,played=self.played,rev=self.rev)
 def startturn(self):
  self.phase='roll'; self.dice=[]; self.streak=0; self.extra=False; self.fresh=True; self.played=False
  p=self.p[self.turn]; self.say(f'{p["name"]} starts their turn.')
  if p['loan']: self.charge(self.turn,min(p['loan'],p['part']),None,'loan installment','loan')
 def settle(self): self.phase='roll' if self.extra else 'end'
 def lockup(self,i):
  p=self.p[i]; p.update(pos=10,jail=1,tries=0); self.say(f'{p["name"]} goes to jail.')
  if i==self.turn: self.extra=False; self.phase='end'
 def charge(self,i,amt,to,label,after='settle',step=0):
  self.debt=dict(i=i,amt=amt,to=to,label=label,after=after,step=step,old=self.phase)
  if self.p[i]['cash']>=amt: self.pay()
  else: self.phase='debt'; self.say(f'{self.nm(i)} needs {money(amt)} for {label}.')
 def pay(self):
  z=self.debt; p=self.p[z['i']]; need(p['cash']>=z['amt'],'Not enough cash to pay.'); p['cash']-=z['amt']; self.debt=None
  if z['to'] is not None: self.p[z['to']]['cash']+=z['amt']
  self.say(f'{p["name"]} pays {money(z["amt"])} for {z["label"]}.'); self.phase=z['old']
  if z['after']=='loan': p['loan']-=z['amt']; self.phase='roll'
  elif z['after'] in ('exit','exitmove'):
   p.update(jail=0,tries=0); self.phase='roll'
   if z['after']=='exitmove': self.move(z['step'])
  elif z['after']=='bank_auctions': self.advance_queue()
  else: self.settle()
 def group(self,j): return [k for k,b in enumerate(B) if b.get('g',-1)==B[j].get('g',-2)]
 def move(self,step,bonus=1,cardutil=False):
  p=self.p[self.turn]; dest=p['pos']+step
  if dest>=40: p['cash']+=20000; self.say(f'{p["name"]} collects $200 for passing GO.')
  p['pos']=dest%40; self.land(bonus,cardutil)
 def land(self,bonus=1,cardutil=False):
  i=self.turn;p=self.p[i];j=p['pos'];b=B[j];d=self.d[j];k=b['k'];self.say(f'{p["name"]} lands on {b["n"]}.')
  if d:
   o=d['owner']
   if o is None: self.phase='buy';return
   if o!=i and not d['mort']:
    count=sum(bool(y and y['owner']==o and B[t]['k']==k) for t,y in enumerate(self.d))
    if k=='rail': rent=25*2**(count-1)*bonus
    elif k=='utility': rent=10*sum(rng.randint(1,6) for _ in range(2)) if cardutil else (10 if count==2 else 4)*sum(self.dice)
    else: rent=b['r'][d['level']]*(2 if not d['level'] and all(self.d[t]['owner']==o for t in self.group(j)) else 1)
    self.charge(i,rent*100,o,f'rent on {b["n"]}');return
  elif k=='tax': self.charge(i,b['v']*100,None,b['n']);return
  elif k=='jail': self.lockup(i);return
  elif k in self.deck: self.card(k);return
  self.settle()
 def card(self,deck):
  kind,v=self.deck[deck].pop(0);p=self.p[self.turn];i=self.turn
  if kind in ('free','target','walk'):
   p['cards'].append((kind,deck)); self.say(f'{p["name"]} keeps '+{'free':'Get Out of Jail Free','target':'Send a Rival to Jail','walk':'Walk Away'}[kind]+'.'); self.settle();return
  self.deck[deck].append((kind,v))
  if kind=='jail': self.lockup(i);return
  if kind in ('go','move'): self.move(((0 if kind=='go' else v)-p['pos'])%40);return
  if kind=='back': self.move(-v);return
  if kind in ('rail','utility'):
   dist=min((j-p['pos'])%40 for j,b in enumerate(B) if b['k']==kind);self.move(dist,2,kind=='utility');return
  if kind=='repair':
   amt=sum((v*y['level'] if y['level']<5 else (100 if deck=='chance' else 115)) for y in self.d if y and y['owner']==i)
   if amt: self.charge(i,amt*100,None,'card repairs');return
  elif v<0: self.charge(i,-v*100,None,'card payment');return
  else: p['cash']+=100*v;self.say(f'{p["name"]} receives {money(100*v)} from a card.')
  self.settle()
 def use(self,p,k):
  c=next((c for c in p['cards'] if c[0]==k),None);need(c,'You do not have this card.');p['cards'].remove(c)
  if k=='free': self.deck[c[1]].append(('free',0))
 def auction(self,j,origin,bank=False):
  self.au=dict(j=j,bid=0,leader=None,bidder=None,active=self.alive(),bank=bank);self.phase='auction';self.say(f'Auction opens for {B[j]["n"]}.');self.au_next(origin)
 def minimum(self): return (self.au['bid']//100+1)*100
 def au_next(self,previous):
  a=self.au; low=self.minimum();a['active']=[i for i in a['active'] if i==a['leader'] or self.p[i]['cash']>=low]
  opts=[i for i in a['active'] if i!=a['leader']]
  if opts: a['bidder']=self.next(previous,opts);return
  w=a['leader'];j=a['j']
  if w is not None: self.p[w]['cash']-=a['bid'];self.d[j]['owner']=w;self.say(f'{self.nm(w)} wins {B[j]["n"]} for {money(a["bid"])}.')
  else: self.say('No bids. The property remains unowned.')
  self.au=None
  if a['bank']: self.advance_queue()
  else: self.settle()
 def advance_queue(self):
  if self.queue: self.auction(self.queue.pop(0),self.turn,True)
  else: self.advance()
 def advance(self): self.turn=self.next(self.turn,self.alive());self.startturn()
 def supply(self): return (32-sum(y['level'] for y in self.d if y and y['level']<5),12-sum(y['level']==5 for y in self.d if y))
 def transfer(self,j,i):
  self.d[j]['owner']=i
 def bankrupt(self):
  z=self.debt;i=z['i'];o=z['to'];p=self.p[i];need(p['cash']<z['amt'],'You can afford the payment.');self.say(f'{p["name"]} is bankrupt.');p['out']=True
  lots=[]; fees=0
  for j,y in enumerate(self.d):
   if not y or y['owner']!=i: continue
   if y['level']: p['cash']+=B[j]['b']*50*y['level']; y['level']=0
   if o is None: y.update(owner=None,mort=False);lots.append(j)
   else:
    self.transfer(j,o)
    if y['mort']: fees+=B[j]['v']*5
  for k,deck in p['cards']:
   if k=='free':
    if o is None: self.deck[deck].append(('free',0))
    else: self.p[o]['cards'].append((k,deck))
  if o is not None: self.p[o]['cash']+=p['cash']
  p.update(cash=0,loan=0,cards=[]); self.debt=None; self.trade=None
  if len(self.alive())==1: self.phase='won'; self.turn=self.alive()[0];self.say(f'{self.nm(self.turn)} wins the game!');return
  if fees:
   self.charge(o,fees,None,'transferred mortgage interest','bank_auctions');return
  self.queue=lots; self.advance_queue()
 def action(self,i,a,data):
  p=self.p[i]; now=self.phase
  if a=='start':
   need(now=='lobby' and i==0 and len(self.p)>=2,'The host can start once at least two players join.'); contenders=self.alive()
   while len(contenders)>1:
    rolls={k:rng.randint(1,6)+rng.randint(1,6) for k in contenders};self.say('Starting rolls: '+', '.join(f'{self.nm(k)} {v}' for k,v in rolls.items())+'.');contenders=[k for k,v in rolls.items() if v==max(rolls.values())]
   self.turn=contenders[0];self.startturn();return
  need(now not in ('lobby','won') and not p['out'],'No active turn for this player.')
  if now=='auction':
   z=self.au;need(i==z['bidder'],'Wait for your bidding turn.')
   if a=='bid':
    v=dollars(data.get('amount'));need(self.minimum()<=v<=p['cash'],'Bid must beat the standing bid and fit your cash.');z.update(bid=v,leader=i);self.say(f'{p["name"]} bids {money(v)}.')
   elif a=='fold': z['active'].remove(i);self.say(f'{p["name"]} folds.')
   else: raise ValueError('Finish the auction first.')
   self.au_next(i);return
  if self.trade:
   t=self.trade;need(a in ('accept','decline') and (i==t['to'] or (i==t['from'] and a=='decline')),'A trade response is pending.')
   if a=='accept':
    f,to=t['from'],t['to'];gf,gt=t['giveCash'],t['wantCash'];a1,a2=t['give'],t['want'];fee1=B[a2]['v']*5 if a2>=0 and self.d[a2]['mort'] else 0;fee2=B[a1]['v']*5 if a1>=0 and self.d[a1]['mort'] else 0
    need(self.p[f]['cash']>=gf and self.p[to]['cash']>=gt and self.p[f]['cash']-gf+gt>=fee1 and self.p[to]['cash']-gt+gf>=fee2,'A player cannot fund the trade and mortgage fees.')
    self.p[f]['cash']+=gt-gf-fee1;self.p[to]['cash']+=gf-gt-fee2
    if a1>=0:self.transfer(a1,to)
    if a2>=0:self.transfer(a2,f)
    self.say(f'{self.nm(f)} and {self.nm(to)} complete a trade.')
   self.trade=None;return
  need(i==(self.debt['i'] if now=='debt' else self.turn),'Wait for your turn.')
  def idx(key,negative=False):
   j=data.get(key);need(type(j) is int and ((negative and j==-1) or 0<=j<40),'Select a valid deed.');return j
  def target():
   t=data.get('target');need(type(t) is int and t in self.alive() and t!=i,'Choose another active player.');return t
  if a in ('borrow','payoff'):
   if a=='borrow':
    v=dollars(data.get('amount'));need(not p['loan'] and v<=p['cash']*3//2,'Borrow up to 150% of cash with no open loan.');p.update(cash=p['cash']+v,loan=v,part=v//10);self.say(f'{p["name"]} borrows {money(v)}.')
   else:
    need(now!='debt' and 0<p['loan']<=p['cash'],'You cannot pay off this loan now.');p['cash']-=p['loan'];p['loan']=0;self.say(f'{p["name"]} pays off their loan.')
   return
  if a=='trade':
   t=target();g,w=idx('give',True),idx('want',True)
   for j,o in [(g,i),(w,t)]:
    if j>=0: need(self.d[j] and self.d[j]['owner']==o and not any(self.d[k]['level'] for k in self.group(j)),'Trade eligible deeds only. Sell all group buildings first.')
   def side(key):
    v=data.get(key);return 0 if type(v) is int and v==0 else dollars(v)
   gc,wc=side('giveCash'),side('wantCash');need(gc<=p['cash'],'You cannot offer more cash than you have.');need(g>=0 or w>=0 or gc or wc,'Offer something to trade.');self.trade=dict(**{'from':i,'to':t},give=g,want=w,giveCash=gc,wantCash=wc);self.say(f'{p["name"]} proposes a trade to {self.nm(t)}.');return
  if a in ('build','sell','mortgage','redeem'):
   j=idx('j');y=self.d[j];b=B[j];g=self.group(j);need(y and y['owner']==i,'You do not own that deed.');lev=y['level'];h,hot=self.supply()
   if a=='build':
    need(now!='debt' and b['k']=='property' and lev<5 and all(self.d[k]['owner']==i and not self.d[k]['mort'] for k in g),'Complete and unmortgage the group before building.');need(lev==min(self.d[k]['level'] for k in g) and (h>0 if lev<4 else hot>0 and all(self.d[k]['level']>=4 for k in g)),'Build evenly; hotels require four houses on every deed and bank inventory.');cost=b['b']*100;need(p['cash']>=cost,'Not enough cash.');p['cash']-=cost;y['level']+=1
   elif a=='sell':
    need(lev and lev==max(self.d[k]['level'] for k in g) and (lev!=5 or h>=4),'Sell evenly. Downgrading a hotel requires four available houses.');y['level']-=1;p['cash']+=b['b']*50
   elif a=='mortgage':
    need(not y['mort'] and not any(self.d[k]['level'] for k in g),'Sell the group buildings before mortgaging.');y['mort']=True;p['cash']+=b['v']*50
   else:
    cost=b['v']*55;need(now!='debt' and y['mort'] and p['cash']>=cost,'Cannot lift this mortgage now.');p['cash']-=cost;y['mort']=False
   self.say(f'{p["name"]}: {a} on {b["n"]}.');return
  if now=='debt':
   if a=='pay': self.pay();return
   if a=='bankrupt': self.bankrupt();return
   raise ValueError('Settle the outstanding debt first.')
  if a=='target':
   t=target();need(now=='roll' and self.fresh and not self.played and not p['jail'] and not self.p[t]['jail'],'Jail a rival before rolling; they must not already be jailed.');self.use(p,'target');self.played=True;self.lockup(t);return
  if now=='buy':
   j=p['pos'];v=B[j]['v']*100
   if a=='buy': need(p['cash']>=v,'You cannot afford the listed price.');p['cash']-=v;self.d[j]['owner']=i;self.say(f'{p["name"]} buys {B[j]["n"]} for {money(v)}.');self.settle();return
   if a=='auction': self.auction(j,i);return
   if a=='walk': self.use(p,'walk');self.say(f'{p["name"]} uses Walk Away. No auction opens.');self.settle();return
  if now=='end' and a=='end': self.advance();return
  if now=='roll':
   if p['jail'] and a=='free': self.use(p,'free');p.update(jail=0,tries=0);return
   if p['jail'] and a=='fine': self.charge(i,5000,None,'jail release','exit');return
   if a=='roll':
    self.fresh=False;self.dice=[rng.randint(1,6),rng.randint(1,6)];double=self.dice[0]==self.dice[1];step=sum(self.dice);self.say(f'{p["name"]} rolls {self.dice[0]} + {self.dice[1]}.')
    if p['jail']:
     self.extra=False
     if double: p.update(jail=0,tries=0);self.move(step)
     else:
      p['tries']+=1
      if p['tries']==3: self.charge(i,5000,None,'third jail attempt','exitmove',step)
      else: self.phase='end'
     return
    self.streak=self.streak+1 if double else 0;self.extra=double
    if self.streak>=3: self.lockup(i)
    else: self.move(step)
    return
  raise ValueError('That action is not available right now.')
