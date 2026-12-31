# Shared scores: two devices, one learner, against sync/Code.gs running with stand-ins for Google's services.
import asyncio,json,re,subprocess,urllib.request
from playwright.async_api import async_playwright
P='http://localhost:8791'
get=lambda u:urllib.request.urlopen(P+u).read().decode()
def ok(c,m):
  assert c,m
  print('ok',m)
async def main():
  srv=subprocess.Popen(['node','tests/sync_server.js','8791'])
  try:
    kit=open('index.html').read();gs=open('sync/Code.gs').read();f=lambda s:s[s.index('function mergeAsm'):].split('\n}\n')[0].rstrip('}\n')
    ok(f(kit)==f(gs),'kit and service merge the same way')
    async with async_playwright() as p:
      b=await p.chromium.launch();errs=[]
      async def dev(cfg=True):
        c=await b.new_context(viewport={'width':1180,'height':820},service_workers='block');g=await c.new_page();g.on('pageerror',lambda e:errs.append(str(e)))
        if not cfg: await c.route('**/sync-config.js',lambda r:r.fulfill(content_type='text/javascript',body="window.STIMKIT_SYNC={signIn:'',api:''}"))
        if cfg: await c.route('**/sync-config.js',lambda r:r.fulfill(content_type='text/javascript',body=f"window.STIMKIT_SYNC={{signIn:'{P}/page',api:'{P}/api'}}"))
        await g.goto('http://localhost:8765/index.html#outcomes');await g.select_option('#skin','ablls');await g.evaluate("location.hash='outcomes'");await g.wait_for_timeout(200);return g
      async def code(g): await g.click('#sybtn');await g.fill('#lvs [name=c]',get('/code'));await g.click('#lvs form button');await g.wait_for_selector('#lvs',state='detached')
      sync=lambda g:g.evaluate("window.dispatchEvent(new Event('online'))")
      async def settle(*gs):
        for g in gs: await sync(g);await g.wait_for_timeout(900)
      asm=lambda g:g.evaluate("JSON.parse(localStorage.getItem('vbk:outcomes')).KEL.asm.ablls")
      # off until it is set up
      z=await dev(False);ok(await z.locator('#sybtn').count()==0,'nothing about sharing until it is set up');await z.close()
      A=await dev();B=await dev()
      # a learner scored before sharing was on
      await A.fill('#learner','Kel');await A.click('#oform .acc');await A.click('[data-dom=B]');await A.click('[data-c=B5][data-v="3"]')
      ok(len(json.loads(get('/tabs'))['Data'])==1,'nothing leaves the device before sign-in')
      await code(A);await A.wait_for_timeout(1500);T=json.loads(get('/tabs'));ok(len(T['Data'])==2 and T['Data'][1][0]=='KEL','existing scores shared after sign-in')
      await B.fill('#learner','kel');await B.wait_for_timeout(1800);ok('No' in await B.inner_text('#stage') or 'no ABLLS-R assessment yet' in await B.inner_text('#stage'),'a device that is not signed in sees nothing')
      # the sign-in link
      c=get('/code');await B.evaluate("c=>location.hash='connect='+c",c);await B.wait_for_selector('.oas',timeout=8000);ok('connect' not in B.url,'sign-in link connects and leaves no code in the address')
      await B.click('[data-tab=score]');await B.click('[data-dom=B]');ok(await B.get_attribute('[data-c=B5][data-v="3"]','aria-pressed')=='true','same initials bring up the same scores on another device')
      r=json.loads(urllib.request.urlopen(urllib.request.Request(P+'/api',json.dumps({'op':'connect','code':c}).encode())).read());ok(r=={'ok':False,'error':'code'},'a code works once')
      # both score different items, and the same item
      await A.click('[data-c=B6][data-v="2"]');await B.click('[data-c=B7][data-v="1"]');await A.click('[data-c=B8][data-v="1"]');await B.wait_for_timeout(50);await B.click('[data-c=B8][data-v="4"]');await B.click('[data-c=B5][data-v="3"]')
      await settle(A,B,A);await A.wait_for_timeout(300);a,b2=(await asm(A))[0]['s'],(await asm(B))[0]['s'];ok(a==b2=={'B6':2,'B7':1,'B8':4},f'both people\'s scores kept, latest wins, clearing carries over {a}')
      ok(await A.get_attribute('[data-c=B7][data-v="1"]','aria-pressed')=='true','the open page shows the other device\'s score')
      # typing is not interrupted
      await A.click('[data-note=B6]');await A.keyboard.type('half a no');await B.click('[data-c=B9][data-v="2"]');await settle(B,A);await A.keyboard.type('te');ok(await A.input_value('[data-note=B6]')=='half a note','a note being typed is not lost');await A.keyboard.press('Tab');await settle(A,B)
      ok((await asm(B))[0]['n'].get('B6')=='half a note','note shared')
      # trials: shared, counted once, also after the session is archived
      await B.evaluate("location.hash='vpmts'");await B.select_option('[data-tg=A]','B');await B.select_option('[data-tg=N]','8');await B.wait_for_timeout(100);await B.click('#score [data-r="+"]');await B.click('#score [data-r="-"]')
      await settle(B,A);t=lambda g:g.inner_text('#oi-B8 .oev');ok('1/2' in await t(A),'trials from the other device show')
      await B.evaluate("location.hash='outcomes'");await B.wait_for_selector('#oi-B8');ok('1/2' in await t(B),'and count once on the device that ran them')
      await B.evaluate("location.hash='data'");await B.click('[data-a=new]');await B.click('[data-a=yes]');await settle(B,A);await B.evaluate("location.hash='outcomes'");await B.wait_for_selector('#oi-B8');ok('1/2' in await t(B) and '1/2' in await t(A),'still once after a new session starts')
      # service down, then back
      get('/down/1');await A.click('[data-c=B10][data-v="2"]');await settle(A);ok('tried again' in await A.inner_text('#synote'),'says when it could not share');await A.reload();await A.wait_for_selector('.oas');get('/down/0');await settle(A,B);ok((await asm(B))[0]['s'].get('B10')==2,'shared later, even after a reload')
      # quiet when nothing changes
      n=json.loads(get('/tabs'))['Data'];await settle(A,B,A,B);ok(json.loads(get('/tabs'))['Data']==n,'nothing is rewritten when nothing changed')
      # delete
      await B.click('[data-a=edit]');await B.click('[data-a=del]');await B.click('[data-a=delyes]');await settle(B,A,B);ok(await asm(A)==[] and await asm(B)==[],'a deleted assessment is gone everywhere and stays gone')
      T=json.loads(get('/tabs'));ok('half a note' not in json.dumps(T),'and its scores are gone from the sheet')
      # outsiders, blocked devices, sample learner, formulas
      post=lambda q:json.loads(urllib.request.urlopen(urllib.request.Request(P+'/api',json.dumps(q).encode())).read())
      ok(post({'op':'sync','learner':'KEL'})['error']=='auth' and post({'op':'sync','learner':'KEL','token':'x'*64})['error']=='auth','no token, no scores')
      get('/me/someone@else.test');ok(get('/code')=='refused' and 'id="b"' not in get('/page'),'other accounts cannot sign in');get('/me/lauren@act.test');ok('lauren@act.test' in get('/page'),'staff can')
      await A.fill('#learner','');await A.wait_for_timeout(200);await A.click('[data-a=sample]');await settle(A);ok(not any(r[0]=='SAMPLE' for r in json.loads(get('/tabs'))['Data']),'sample learner never shared')
      tok=json.loads(await A.evaluate("localStorage.getItem('vbk:sync')"))['t'];ok(tok not in json.dumps(json.loads(get('/tabs'))),'the sheet holds no usable token')
      ok(all(len(r[0])==65 and r[0][0]=='h' for r in json.loads(get('/tabs'))['Devices'][1:]),'the sheet cannot read a device id as a formula or number')
      post({'op':'sync','token':tok,'learner':'Q','asm':[{'id':'z1','sk':'ablls','date':'2026-12-01','label':'=HYPERLINK("x")','by':'','s':{'A1':1}}]});ok([r for r in json.loads(get('/tabs'))['Data'] if r[0]=='Q'][0][5].startswith("'="),'typed text cannot run as a formula')
      get('/block');await B.fill('#learner','KEL');await settle(B);ok('Sign in again' in await B.inner_text('#synote') and await B.evaluate("localStorage.getItem('vbk:sync')")=='null','a blocked device is signed out')
      await A.click('#sybtn');await A.screenshot(path='tests/shots/sync.png')
      await b.close();print('ERRORS:',*errs,sep='\n');assert not errs
  finally: srv.kill()
asyncio.run(main())
