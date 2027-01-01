#!/usr/bin/env python3
"""test_night.py : the night's decisions, with an invented Claude, an invented cloud and a fast clock, in a temporary copy. Costs nothing, sends nothing."""
import sys, json, datetime as dt, os, pathlib, shutil, tempfile
P = pathlib.Path(__file__).resolve().parent.parent; F_ = tempfile.TemporaryDirectory(); F = pathlib.Path(F_.name); [shutil.copytree(P/x, F/x, ignore=shutil.ignore_patterns('logs', '__pycache__')) for x in ('studio', 'night')]; [(F/x).mkdir(parents=True) for x in ('brain', 'reels', 'outputs', 'voice/final')]; (F/'brain/topics.json').write_text(json.dumps(dict(topics=[dict(text=f'Why idea {i}?', score=60+i, why='w', state='open', added='2026-12-01T10:00') for i in range(12)]))); (F/'brain/reels.json').write_text('{}'); os.chdir(F); sys.path.insert(0, str(F/'night')); import night as N; from types import SimpleNamespace as O
calls=[]; N.D=dt.date(2026,12,27); N.P=dict(day=N.D,search=dt.datetime(2026,12,26,23,30),start=dt.datetime(2026,12,27,0,30),closes=dt.datetime(2026,12,27,1,15),ends=dt.datetime(2026,12,27,7,40),want=2,zone='Asia/Kolkata',voice='device'); N.COUNT=5; N.CAP.usage=lambda *a: None; N.CAP.FILE=pathlib.Path('/nonexistent/t.json'); N.A=O(part='all',reels=2,until='07:40',date=None,model='x',effort='low'); R=N.ROOT; state={}; mode={}
clk=[dt.datetime(2026,12,26,23,30)]; N.NOW=lambda: clk[0]; N.time=O(sleep=lambda s: clk.__setitem__(0,clk[0]+dt.timedelta(seconds=s)),time=N.time.time)      # only the night's own clock is fast, not the one of Python itself
def cloud(*a,t=0):
    calls.append(a); 
    if a[0]=='saved': return True,json.dumps(mode.get('saved',[]))
    if a[0]=='topics': state['T']=[t for t in state['T'] if t['state']=='chosen']+[dict(t,id=f"{mode.get('id','a')}{i}",state='offered',chosen_at=None) for i,t in enumerate(json.loads(pathlib.Path(a[1]).read_text()))]; return True,''
    if a[0]=='carry': return True,json.dumps(mode.get('carry',[]))
    if a[0]=='chosen':
        if clk[0].hour==1 and clk[0].minute>=15 or mode.get('fill'):
            if mode.get('mine'): state['T'][3].update(state='chosen', chosen_by='owner', chosen_at='2026-12-26T19:10:00+00:00')
            for t in state['T'][:1 if mode.get('mine') else 2]:
                if t['state']=='offered': t['state']='chosen'; t['chosen_at']='2026-12-26T19:45:00+00:00'
        return True,json.dumps([t for t in state['T'] if t['state'] in('chosen','making')])
    if a[0]=='topic': [t.__setitem__('state',a[2]) for t in state['T'] if t['id']==a[1]]
    if a[0]=='push' and mode.get('pushfail'): return False,'no connection'
    return True,''
N.cloud=cloud; ready=set(); N.finished=lambda n: n in ready
def session(name,prompt,until,n=None,turns=0):
    mode.setdefault('prompts',{})[name]=prompt
    clk[0]+=dt.timedelta(minutes=50 if n else 10); assert '{' not in prompt.replace('[{','').split('"question"')[0], 'a gap in the prompt was not filled'
    if name=='topics' and mode.get('topics'): f=R/f'brain/diary/{N.D}/topics.json'; f.write_text(json.dumps([dict(question=f'Why test {i}?',surprise='s',risk='r',source='javascript:alert(1)' if i==0 else 'https://a.b/c',score=90-i) for i in range(6)]))
    if n and mode.get('swap') and not mode.get('swapped'): mode['swapped']=1; state['T'][1].update(state='offered'); state['T'][4].update(state='chosen',chosen_by='owner',chosen_at='2026-12-26T20:00:00+00:00')     # the owner changes their mind while the first reel is made
    if n and mode.get('make','ok')=='ok': ready.add(n); (R/f'brain/diary/{N.D}/{n}.note').write_text('Look at 5 seconds.')
    if n and mode.get('make')=='stop': (R/f'brain/diary/{N.D}/{n}.stop').write_text('The story is not true.')
    mode['n']=mode.get('n',0)+1; return True
N.session=session
def night(title,**m):
    mode.clear(); mode.update(m); calls.clear(); ready.clear(); clk[0]=dt.datetime(2026,12,26,23,30); (R/'brain/reels.json').write_text('{}') if not m.get('keep') else None
    shutil.rmtree(R/'brain/diary',ignore_errors=True); [shutil.rmtree(p) for p in (R/'reels').glob('*')] if not m.get('keep') else None; state['T']=[dict(t) for t in m.get('before',[])]; N.topics(); N.make(); return [c for c in calls if c[0] in('push','topic','topics')], [t['state'] for t in state['T']], mode.get('n'), clk[0]
def ck(n,ok,x=''): print('ok   ' if ok else 'WRONG',n,'' if ok else x)
c,s,n,t=night('good',topics=1); ck('good night: 5 topics, 2 reels uploaded',len(s)==5 and s[:2]==['made','made'] and sum(x[0]=='push' for x in c)==2,(c,s)); ck('note goes along',any('Look at 5 seconds.' in x for x in c)); ck('dangerous link removed',state['T'][0]['source']==''); ck('waited for 1:15',t.hour>=2,t)
c,s,n,t=night('scout fails'); ck('scout fails: list fills up',len(s)==5 and s[:2]==['made','made'],(c,s))
c,s,n,t=night('untrue',topics=1,make='stop'); ck('untrue story: dropped, nothing uploaded',s[:2]==['dropped','dropped'] and not any(x[0]=='push' for x in c) and n==3,(c,s,n))
c,s,n,t=night('never ready',topics=1,make='bad'); ck('never ready: at most 3 tries each, nothing uploaded',n<=7 and not any(x[0]=='push' for x in c) and s[:2]==['making','making'],(s,n)); ck('ends by 7:40',t<=dt.datetime(2026,12,27,8,30),t)
c,s,n,t=night('goes on next night',topics=1,keep=1,id='b'); ck('unfinished reels are finished first, no new ones',sum(x[0]=='push' for x in c)==2 and s==['offered']*5,(c,s)); 
c,s,n,t=night('no upload',topics=1,pushfail=1); ck('upload fails: topic not called made',s[:2]==['making','making'],s)
N.A.reels=1; c,s,n,t=night('one',topics=1); ck('test night: one reel, the other topic given back',s[:2]==['made','offered'] and sum(x[0]=='push' for x in c)==1,s)
c,s,n,t=night('mine',topics=1,mine=1); ck('the topic the owner tapped wins over a higher score',s[3]=='made' and s[0]=='offered',s)
N.A.reels=2; c,s,n,t=night('swap',topics=1,swap=1); ck('a choice changed after 1:15 counts for the second reel',s[4]=='made' and s[1]=='offered',s)
N.A.reels=1; c,s,n,t=night('two mine',topics=1,mine=1); state['T'][0]['chosen_by']='owner'; ck('nothing of the owner\'s is lost',s[3]=='made',s)
N.A.reels=2; c,s,n,t=night('carry',topics=1,carry=[dict(question='Why a bug?',surprise='a moth',risk='',source='',score=60)]); T=state['T']; ck('a topic chosen but not made comes first the next night',T[0]['question']=='Why a bug?' and T[0]['surprise'].startswith('Your choice') and len(T)==5,T[0])
kept=lambda i: dict(id=f's{i}',question=f'Saved {i}?',surprise='s',risk='',source='',score=70,state='chosen',chosen_by='owner',chosen_at='2026-12-26T10:00:00+00:00')
c,s,n,t=night('saved',topics=1,before=[kept(1),kept(2)]); ck('both chosen from the saved ones: nothing is searched, both are made','topics' not in mode['prompts'] and s==['made','made'] and not any(x[0]=='topics' for x in c),(s,list(mode['prompts'])))
c,s,n,t=night('one saved',topics=1,before=[kept(1)],saved=['Why is the sky blue?','Why a bug?']); ck('one chosen before: it is made first, the search goes on for the other',s[0]=='made' and sum(x[0]=='push' for x in c)==2 and len(s)==6,s); ck('the search knows what is saved','not offered again: Why is the sky blue?; Why a bug?' in mode['prompts']['topics'],mode['prompts']['topics'][:600]); ck('and asks for the date and for trends',all(w in mode['prompts']['topics'] for w in ('For the date','Trending','this very week')))
ck('a label only says why now',[t['tag'] for t in N.clean_topics([dict(question=q,score=5,tag=g) for q,g in (('a','For 1 January'),('b','Trending: Winter Games'),('c','<b>'),('d','For '+'x'*60),('e',None))])]==['For 1 January','Trending: Winter Games','','For '+'x'*36,''])
N.cloud=lambda *a,**k:(True,'2027-01-01 09:00, 2027-01-01 19:00'); ck('topics are looked for on the day the reel is really seen',N.goes_out().startswith('2027-01-01 09:00')); N.cloud=lambda *a,**k:(False,'NO  no connection'); ck('no connection: the next day',N.goes_out()==str(N.D)); N.cloud=cloud
C0=N.cloud; J=lambda **k: json.dumps(dict(dict(day='2027-03-02',search='2027-03-01T18:00:00+00:00',start='2027-03-01T19:00:00+00:00',closes='2027-03-01T19:45:00+00:00',ends='2027-03-02T02:10:00+00:00',want=5,timezone='Europe/Paris',voice={'engine':'elevenlabs'}),**k))
N.cloud=lambda *a,**k:(True,J()); p=N.plan(); here=lambda s:dt.datetime.fromisoformat(s).astimezone().replace(tzinfo=None); ck('the night comes from the website, in the time of this Mac',(p['day'],p['start'],p['ends'],p['want'],p['zone'],p['voice'])==(dt.date(2027,3,2),here('2027-03-01T19:00:00+00:00'),here('2027-03-02T02:10:00+00:00'),5,'Europe/Paris','elevenlabs'),p)
for title,answer in (('no connection',(False,'NO  no connection')),('an odd answer',(True,'null'))): N.cloud=lambda *a,**k: answer; p=N.plan(dt.date(2026,12,27)); ck(f'{title}: the usual night',(p['start'],p['closes'],p['ends'],p['want'],p['voice'])==(dt.datetime(2026,12,27,0,30),dt.datetime(2026,12,27,1,15),dt.datetime(2026,12,27,7,40),2,'device'),p)
# the switch on the website
for title,k,want in (('on',{},False),('switched off',dict(night=False),True),('everything paused',dict(paused=True),True),('an older storeroom says nothing about it',dict(night=None,paused=None),False)): N.cloud=lambda *a,**q:(True,J(**k)); ck(f'the switch: {title}',N.resting() is want)
SW=N.LOGS/'.switch'; SW.parent.mkdir(parents=True,exist_ok=True); N.cloud=lambda *a,**k:(False,'NO  no connection')
for said,want in (('off',True),('on',False),(None,False)): SW.write_text(said) if said else SW.unlink(missing_ok=True); ck(f'no connection: the last known word counts ({said})',N.resting() is want)
N.cloud=C0; REST=N.resting; N.A.reels=None; N.resting=lambda: any(c[0]=='push' for c in calls)
c,s,n,t=night('off in between',topics=1); ck('switched off while the first reel is made: it is finished, no second one is begun',sum(x[0]=='push' for x in c)==1 and s[:2]==['made','offered'],(c,s)); ck('and the diary says why',any('switched off' in str(x) for x in calls),calls)
N.resting=lambda: True; c,s,n,t=night('off before the choice',topics=1); ck('switched off after the topics came: nothing is made, and nobody waits until 1:15',not any(x[0]=='push' for x in c) and t<dt.datetime(2026,12,27,0,30) and 'made' not in s,(c,s,t)); N.resting=REST; N.A.reels=2
OBEY=lambda *a: N.obeys(N.ap.parse_args(list(a))); ck('the alarm of every night obeys the switch',OBEY() and OBEY('--channel','x')); ck('a test night that somebody asked for does not',not OBEY('--reels','1') and not OBEY('--part','topics') and not OBEY('--date','2026-12-27'))
N.cloud=C0; ck('the lock is complete',N.locked()); LS=json.loads(N.lock_file().read_text())['sandbox']['filesystem']; ck('only this studio stays readable, Documents is shut',LS['allowRead'][0]=='/'+str(N.ROOT) and '~/Documents' in LS['denyRead'],LS)
RUN=N.subprocess.run
def tried(text):
    def run(*a,**k):
        if text is not None: (N.ROOT/'brain/.lock').write_text(text)
        return O(returncode=0)
    N.subprocess.run=run; r=N.doors(); N.subprocess.run=RUN; return r
ck('all doors right',tried('ok    a: shut\nok    b: open\nend\n')==(2,[])); ck('a forbidden door stands open: it is named',tried('ok    a: shut\nWRONG look into ~/Desktop: open (should be shut)\nend\n')==(1,['look into ~/Desktop'])); ck('a footage site that does not answer is no reason to stop',tried('ok    a: shut\nWRONG Wikimedia: shut (should be open)\nend\n')==(1,[])); ck('the check broke off: nothing is claimed',tried('ok    a: shut\n') is None and tried(None) is None)
s0=(N.N/'settings.json').read_text(); 
for a,b_ in (('"failIfUnavailable": true','"failIfUnavailable": false'),('"enabled": true','"enabled": false'),('"allowUnsandboxedCommands": false','"allowUnsandboxedCommands": true'),('"strictAllowlist": true','"strictAllowlist": false')): assert a in s0; (N.N/'settings.json').write_text(s0.replace(a,b_)); ck(f'without {a}: no night',not N.locked())
(N.N/'settings.json').write_text(s0)
clk[0]=dt.datetime(2026,12,27,3,29); L=lambda h,m,u: dict(used=u,resets=dt.datetime(2026,12,27,h,m).astimezone().isoformat()); ck('limit used up: it waits exactly until the reset',N.pause(dict(five=L(5,30,100),week=L(23,0,60)))==121*60+60 and N.pause(None)==1200 and N.pause(dict(five=L(5,30,40)))==1200)
N.meters({}); N.meter('m',60,dict(five=L(5,30,10),week=L(23,0,70)),dict(five=L(5,30,45),week=L(23,0,73))); N.meter('m',30,dict(five=L(5,30,45),week=L(23,0,73)),dict(five=L(5,30,60),week=L(23,0,75))); ck('minutes and limits of one reel add up, also over two nights',N.meters()['m']==dict(minutes=90,five=50,week=5),N.meters()); N.meter('m',5,None,None); ck('one unknown part makes the whole unknown, not wrong',N.meters()['m']['five'] is None)
S1=N.session
def timed(name,prompt,until,n=None,turns=0):
    if n: N.meter(n,95,dict(five=L(5,30,0),week=L(23,0,70)),dict(five=L(5,30,50),week=L(23,0,74)))
    return S1(name,prompt,until,n,turns)
N.meters({}); N.CAP.FILE=R/'brain/timings.json'; N.session=timed; c,s,n,t=night('learning',topics=1); T=N.CAP.load()['reels']; ck('every finished reel teaches something',len(T)==2 and all((x['minutes'],x['five'],x['week'],x['how'])==(95,50,4,'measured') for x in T),T); N.session=S1
N.P=dict(N.P,want=5); N.COUNT=8; N.A.reels=None; UT=[]
def five(name,prompt,until,n=None,turns=0): UT.append((name,(until-clk[0]).total_seconds()/60)); return S1(name,prompt,until,n,turns)
def cloud5(*a,t=0):
    if a[0]=='chosen' and clk[0].hour>=1:
        for x in state['T'][:5]:
            if x['state']=='offered': x['state']='chosen'; x['chosen_at']='2026-12-26T19:45:00+00:00'
        return True,json.dumps([x for x in state['T'] if x['state'] in('chosen','making')])
    return cloud(*a,t=t)
N.cloud=cloud5; N.session=five; N.time.sleep=lambda s: clk.__setitem__(0,clk[0]+dt.timedelta(seconds=s)); c,s,n,t=night('five a day',topics=1); ck('five a day: eight topics, as many reels as the night holds',len(s)==8 and s.count('made')==5,(s,UT)); ck('no reel is squeezed below what a reel really needs',all(m>=95*1.3-1 or m>300 for k,m in UT if k!='topics') ,UT); N.cloud=cloud; N.session=S1; N.P=dict(N.P,want=2); N.COUNT=5
N.A.reels=2; N.room=lambda:0; c,s,n,t=night('full',topics=1); ck('enough reels planned: no topics, no new reels',not c and not n,(c,n)); N.room=lambda:1; c,s,n,t=night('one place',topics=1); ck('one place left: one reel',sum(x[0]=='push' for x in c)==1,(c,s)); N.room=lambda:99
S0=N.session
def dated(name,prompt,until,n=None,turns=0):
    if n: (R/f'brain/diary/{N.D}/{n}.day').write_text(mode['day'])
    return S0(name,prompt,until,n,turns)
N.session=dated; c,s,n,t=night('dated',topics=1,day='2026-12-31\n'); ck('a reel about a day carries it',all('2026-12-31' in x for x in c if x[0]=='push'),c); c,s,n,t=night('odd date',topics=1,day='next week; rm'); ck('an odd date is left out',not any('--for-day' in x for x in c),c); N.session=S0
calls.clear(); N.tidy(); ck('nothing old to delete: the diary stays quiet',not calls,calls); T0=N.tool; N.tool=lambda *a,**k:(True,'old working files deleted: 926 MB from 07-x'); N.tidy(); ck('the diary says what was deleted',calls and calls[-1][:2]==('say','night') and '926 MB' in calls[-1][2],calls); N.tool=T0
os.chdir(P); shutil.rmtree(F)
