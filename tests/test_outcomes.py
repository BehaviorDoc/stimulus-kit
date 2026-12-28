# Outcomes page: item structure, scoring, trial evidence, re-assessment, targets, export/import, every skin, iPad sizes.
import asyncio,json
from playwright.async_api import async_playwright
URL='http://localhost:8765/index.html'
def ok(c,m):
  assert c,m
  print('ok',m)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(args=['--no-sandbox']);errs=[]
    ctx=await b.new_context(viewport={'width':1024,'height':768},service_workers='block',accept_downloads=True)
    pg=await ctx.new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(URL);await pg.select_option('#skin','ablls');await pg.fill('#learner','ab')
    # trials tagged to G1 on the labeling page
    await pg.evaluate("location.hash='tact'");await pg.select_option('[data-tg=A]','G');await pg.select_option('[data-tg=N]','1')
    for r in ['+','+','-']: await pg.click(f'#score [data-r="{r}"]')
    await pg.evaluate("location.hash='outcomes'");await pg.wait_for_selector('#oform')
    ok('3 scored trials' in await pg.inner_text('#stage'),'trials found before an assessment exists')
    await pg.fill('#oform [name=date]','2026-01-10');await pg.click('#oform .acc')
    ok('/ 1484 points' in await pg.inner_text('.otb') and '/ 544 items' in await pg.inner_text('.otb'),'ABLLS-R has 544 items and 1484 points')
    tot=await pg.eval_on_selector_all('.odl button','e=>e.length');ok(tot==25,'25 domains')
    await pg.click('[data-dom=G]');ok('2/3 independent' in await pg.inner_text('#oi-G1'),'kit trials beside the item')
    await pg.click('[data-c=G1][data-v="2"]');ok((await pg.inner_text('.otb')).count('2 / 1484')==1,'score counted')
    await pg.click('[data-c=G2][data-v="4"]');await pg.click('[data-c=G2][data-v="4"]')
    ok(await pg.get_attribute('[data-c=G2][data-v="4"]','aria-pressed')=='false','second tap clears')
    await pg.click('[data-c=G2][data-v="4"]');await pg.click('[data-c=G3][data-v=NT]');await pg.click('[data-star=G1]')
    await pg.fill('[data-note=G1]','=1+1');await pg.press('[data-note=G1]','Tab')
    # second assessment carries scores forward, one gain and one loss
    await pg.click('[data-a=newa]');await pg.fill('#oform [name=label]','6 months');await pg.click('#oform .acc')
    await pg.click('[data-c=G1][data-v="4"]');await pg.click('[data-c=G2][data-v="3"]')
    ok('Last time: 2' in await pg.inner_text('#oi-G1'),'previous score shown')
    await pg.click('[data-tab=summary]');t=await pg.inner_text('.kp');ok('+1' in t and '7 / 1484' in t.replace('\n',' '),'gain since baseline')
    await pg.click('[data-tab=grid]')
    ok(await pg.eval_on_selector('[data-go=G1]',"e=>new Set([...e.querySelectorAll('i')].map(i=>i.style.background)).size")==2,'grid colours each point by assessment')
    ok(await pg.locator('[data-go=G2] i.lost').count()==1,'lost point drawn hollow')
    ok(await pg.locator('.ogc').count()==544,'all items on the grid')
    await pg.click('[data-tab=targets]');ok('G2' in await pg.inner_text('.otg'),'suggestions');ok('(1)' in await pg.inner_text('.otg'),'target carried forward')
    await pg.click('.ort [data-pr=G1]');await pg.wait_for_selector('#mspill');ok(await pg.inner_text('#mspill')=='G1' and pg.url.endswith('#own'),'practise opens the plain scorer for an item that needs real objects')
    # clearing the session keeps the trial counts
    await pg.evaluate("location.hash='data'");await pg.click('[data-a=new]');await pg.click('[data-a=yes]')
    await pg.evaluate("location.hash='outcomes'");await pg.reload();await pg.wait_for_selector('.oas')
    await pg.click('[data-tab=score]')
    ok('2/3 independent' in await pg.inner_text('#oi-G1'),'trial counts survive a new session')
    # a trial for another learner does not leak in
    await pg.fill('#learner','zz');await pg.evaluate("location.hash='tact'");await pg.click('#score [data-r="+"]');await pg.fill('#learner','ab')
    await pg.evaluate("location.hash='outcomes'");await pg.wait_for_selector('#oi-G1');ok('2/3' in await pg.inner_text('#oi-G1'),'other learner kept apart')
    # export, wipe, import
    async with pg.expect_download() as d: await pg.click('[data-a=csv]')
    c=open(await (await d.value).path()).read();ok("'=1+1" in c and 'G1' in c,'CSV export, formulas neutralised')
    async with pg.expect_download() as d: await pg.click('[data-a=file]')
    f=await (await d.value).path();raw=open(f).read();before=await pg.inner_text('.otb')
    await pg.evaluate("localStorage.removeItem('vbk:outcomes')");await pg.reload();await pg.wait_for_selector('#oform')
    await pg.set_input_files('#oimp',{'name':'o.json','mimeType':'application/json','buffer':raw.encode()});await pg.wait_for_selector('.oas')
    ok(await pg.inner_text('.otb')==before,'import restores the learner')
    await pg.set_input_files('#oimp',{'name':'o.json','mimeType':'application/json','buffer':raw.encode()});await pg.wait_for_timeout(200)
    ok(await pg.locator('[data-asm]').count()==2,'importing twice does not duplicate')
    bad=json.loads(raw);bad['learner']['asm']['ablls'][0]['label']='<img src=x onerror=window.bad=1>';bad['learner']['name']='<b>x'
    await pg.set_input_files('#oimp',{'name':'o.json','mimeType':'application/json','buffer':json.dumps(bad).encode()});await pg.wait_for_timeout(300)
    ok(not await pg.evaluate('window.bad'),'imported text is escaped')
    await pg.set_input_files('#oimp',{'name':'o.json','mimeType':'application/json','buffer':b'{}'});await pg.wait_for_timeout(100);ok('Could not import' in await pg.inner_text('#last'),'bad file refused')
    # complete locks, delete asks
    await pg.fill('#learner','ab');await pg.click('[data-a=done]');await pg.click('[data-tab=score]');ok(await pg.is_disabled('[data-c=G1][data-v="0"]'),'complete assessment is locked')
    await pg.click('[data-a=edit]');await pg.click('[data-a=del]');await pg.click('[data-a=delyes]');ok(await pg.locator('[data-asm]').count()==1,'delete one assessment')
    # open skin: add an item by hand
    await pg.select_option('#skin','peak');await pg.click('#oform .acc');await pg.click('[data-dom="PEAK-E"]');await pg.fill('#oadd input','4b');await pg.click('#oadd .acc')
    await pg.click('[data-c="PEAK-E 4B"][data-v="2"]');ok('2 / 2 points' in await pg.inner_text('.otb'),'PEAK item added and scored')
    # sample learner in every skin and size
    await pg.fill('#learner','')
    for sk in ['vbmapp','ablls','afls','peak']:
      await pg.set_viewport_size({'width':1024,'height':768});await pg.select_option('#skin',sk);await pg.fill('#learner','SAMPLE')
      await pg.click('[data-a=sample]');await pg.wait_for_selector('.oas')
      if sk=='vbmapp': ok('/ 170 points' in await pg.inner_text('.otb'),'VB-MAPP has 170 milestones')
      for w,h in [(1024,768),(744,1133),(390,844)]:
        await pg.set_viewport_size({'width':w,'height':h})
        for tab in ['summary','grid','score','targets']:
          await pg.click(f'[data-tab={tab}]');await pg.wait_for_timeout(60)
          over=await pg.evaluate("(()=>{const s=document.querySelector('#stage');return Math.max(s.scrollWidth-s.clientWidth,document.documentElement.scrollWidth-innerWidth)})()")
          if over>1: errs.append(f'overflow {sk} {w} {tab} {over}')
          await pg.screenshot(path=f'tests/shots/out-{sk}-{w}-{tab}.png')
    await pg.click('[data-a=rmsample]');ok('Whose outcomes' in await pg.inner_text('#stage'),'sample removed')
    print('ERRORS:',*errs,sep='\n');await b.close();assert not errs
asyncio.run(main())
