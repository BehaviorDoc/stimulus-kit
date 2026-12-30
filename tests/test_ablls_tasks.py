# ABLLS-R: item points, picking an item sets up its task, scores saved under the old points, session list and its link.
import asyncio,json,re
from playwright.async_api import async_playwright
URL='http://localhost:8765/index.html'
def ok(c,m):
  assert c,m
  print('ok',m)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(args=['--no-sandbox']);errs=[]
    ctx=await b.new_context(viewport={'width':1024,'height':768},service_workers='block',permissions=['clipboard-read','clipboard-write'])
    pg=await ctx.new_page();pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:errs.append(m.text) if m.type=='error' and 'loading this' in m.text else None)
    await pg.goto(URL);await pg.select_option('#skin','ablls');await pg.fill('#learner','ab')
    hash_=lambda:pg.evaluate('location.hash')
    val=lambda k:pg.input_value(f'#tools select[data-k="{k}"]')
    async def item(a,n):
      await pg.select_option('[data-tg=A]',a);await pg.select_option('[data-tg=N]',str(n));await pg.wait_for_timeout(120)
    # the item list stops at each letter's last item
    await pg.evaluate("location.hash='listener'");await pg.wait_for_timeout(100)
    for a,n in [('A',19),('R',29),('S',10),('C',57)]:
      await pg.select_option('[data-tg=A]',a);ok(await pg.locator('[data-tg=N] option').count()==n+1,f'{a} has {n} items')
    # same page: task changes, field size stays with the assessor
    await pg.select_option('[data-k=n]','6');await item('C',35)
    ok(await val('set')=='actions' and await val('n')=='6','C35 sets the actions set and keeps the field size')
    ok('Set up for C35' in await pg.inner_text('#tnote'),'says what it set up')
    await item('C',15);ok(await val('mode')=='body','C15 switches to body parts')
    # another page: opens it, tag carried, way back
    await item('G',42);ok(await hash_()=='#tact' and await val('set')=='emotions' and await pg.inner_text('#mspill')=='G42','G42 opens labeling with emotions')
    await pg.click('[data-tn=stay]');await pg.wait_for_timeout(100);ok(await hash_()=='#listener' and await pg.inner_text('#mspill')=='G42','can go back to the page they were on')
    ok('Open it' in await pg.inner_text('#tnote'),'offers the matching task instead')
    await item('C',15);await item('G',42);await pg.evaluate("location.hash='listener'");await pg.wait_for_timeout(100);ok(await pg.inner_text('#mspill')=='C15','the page left behind keeps its own tag')
    # no pictures for it
    await item('B',2);await pg.wait_for_selector('#otgt');ok(await hash_()=='#own' and await pg.inner_text('.ocode')=='B2' and 'real items' in await pg.inner_text('#tnote'),'B2 has no ready-made task, so the plain scorer opens')
    await pg.fill('#otgt','cube');await pg.click('#score [data-r="+"]');await pg.click('#score [data-r="-"]');ok('1 of 2' in await pg.inner_text('#otal'),'own-material trials counted')
    for n,by in [(17,'fn'),(18,'feat'),(19,'class')]:
      await item('B',n);await pg.wait_for_selector('.bin .bs');ok(await hash_()=='#vpmts' and await val('by')==by and await pg.locator('.bs').count()==3 and await pg.locator('.chip').count()==9,f'B{n} opens sorting by {by}')
    await pg.select_option('[data-k=bins]','4');await pg.select_option('[data-k=per]','5')
    for by in ['fn','feat','class']:
      await pg.select_option('[data-k=by]',by);ok(await pg.locator('.bin').count()==4 and await pg.locator('.chip').count()==20,f'4 groups of 5 by {by}')
    # sort a whole set: try bins until each picture stays
    await pg.select_option('[data-k=by]','fn');await pg.select_option('[data-k=bins]','2');await pg.select_option('[data-k=per]','2')
    for _ in range(20):
      n=await pg.locator('.chip').count()
      if not n: break
      for k in range(2):
        await pg.click('.chip >> nth=0');await pg.click(f'.bin >> nth={k}');await pg.wait_for_timeout(420)
        if await pg.locator('.chip').count()<n: break
    ok('Done' in await pg.inner_text('#stage'),'a sort can be finished')
    await pg.select_option('[data-k=bins]','3');await pg.select_option('[data-k=per]','3')
    await pg.evaluate("location.hash='bank'");await pg.wait_for_timeout(600);await item('B',17);await pg.wait_for_selector('.bin .bs');ok(await hash_()=='#vpmts' and await val('by')=='fn','picking B17 in the picture bank opens its task too')
    await pg.click('[data-tn=stay]');await pg.wait_for_timeout(150);ok(await hash_()=='#bank' and await pg.inner_text('#mspill')=='B17','and leads back to the photos with the tag kept')
    # every mapped item opens without error and matches its own settings
    codes=await pg.evaluate("""()=>{const o=[];for(let i=65;i<91;i++)for(let n=1;n<58;n++)o.push(String.fromCharCode(i)+n);return o}""")
    await pg.evaluate("location.hash='bank'");await pg.wait_for_timeout(600);seen=0
    for a in 'ABCDEFGHIJKLMNPQRSTUVWXYZ':
      await pg.evaluate("location.hash='bank'");await pg.wait_for_timeout(60);await pg.select_option('[data-tg=A]',a);N=await pg.locator('[data-tg=N] option').count()-1
      for n in range(1,N+1):
        if a in 'LMN' and n>2: seen+=1;continue
        await pg.select_option('[data-tg=N]',str(n));await pg.wait_for_timeout(40)
        if await hash_()=='#own':
          await pg.evaluate("location.hash='bank'");await pg.wait_for_timeout(40);await pg.select_option('[data-tg=A]',a);continue
        seen+=1;t=await pg.inner_text('#tnote');st=await pg.inner_text('#stage')
        opts=await pg.evaluate("[...document.querySelectorAll('#tools select[data-k]')].every(s=>s.selectedIndex>=0&&[...s.options].some(o=>o.defaultSelected||s.options.length))")
        bad=await pg.evaluate("()=>{const c=JSON.parse(localStorage.getItem('vbk:cfg'))[location.hash.slice(1)]||{};return [...document.querySelectorAll('#tools select[data-k]')].filter(s=>c[s.dataset.k]!==undefined&&String(c[s.dataset.k])!==s.value).map(s=>s.dataset.k+'='+c[s.dataset.k])}")
        if f'Set up for {a}{n}:' not in t or 'went wrong' in st or not st.strip() and not await pg.locator('#stage *').count() or await pg.inner_text('#mspill')!=f'{a}{n}' or bad: errs.append(f'{a}{n}: {t[:60]} | {st[:60]} | {bad}')
        await pg.evaluate("location.hash='bank'");await pg.wait_for_timeout(40);await pg.select_option('[data-tg=A]',a)
    print(seen,'items with a ready task');ok(seen>150,'most taught items are mapped')
    # scores saved under the old points
    old={'AB':{'name':'ab','asm':{'ablls':[{'id':'x1','date':'2026-12-23','made':1,'upd':1,'by':'','label':'Baseline','col':0,'done':False,'s':{'A4':4,'A5':4,'B4':2,'C28':3,'R35':2,'G1':4},'t':{'G4':1,'C15':1,'B2':1},'n':{}}]},'ev':[]}}
    await pg.evaluate("o=>{localStorage.setItem('vbk:outcomes',JSON.stringify(o));location.hash='outcomes'}",old);await pg.reload();await pg.wait_for_selector('.obar')
    t=await pg.inner_text('.obar');ok('2 scores to redo' in t and 'A4, C28' in t and 'R35 (scored 2)' in t,'old scores that no longer fit are flagged')
    await pg.click('[data-a=showold]');ok('Scored 4 on the old levels' in await pg.inner_text('#oi-A4') and await pg.locator('[data-c=A4]').count()==5,'A4 now 0 to 2, asks for a new score')
    s=await pg.evaluate("JSON.parse(localStorage.getItem('vbk:outcomes')).AB.asm.ablls[0].s");ok(s=={'A5':4,'B4':2,'C28':3,'G1':4},'scores that still fit are untouched')
    await pg.click('[data-c=A4][data-v="2"]');await pg.click('[data-a=dropold]');await pg.click('[data-dom=C]');await pg.click('[data-c=C28][data-v="4"]');ok(await pg.locator('.obar').count()==0,'flags clear once rescored')
    await pg.reload();await pg.wait_for_selector('.oas');ok(await pg.locator('.obar').count()==0,'not flagged again after a reload')
    # from a score row to the task and back
    await pg.click('[data-tab=score]');await pg.select_option('#oshow','all');await pg.click('[data-dom=C]');await pg.click('#oi-C38 [data-pr]');await pg.wait_for_timeout(150)
    ok(await hash_()=='#lrffc' and await val('type')=='feat','score row opens the task');await pg.click('[data-tn=score]');await pg.wait_for_selector('#oi-C38.hit');ok(True,'back to the same row')
    # session list, link, therapist's side
    await pg.click('[data-tab=targets]');await pg.click('[data-a=plan]');await pg.wait_for_selector('.pl');ok(await pg.locator('.pl').count()==3,'targets become a session list')
    await pg.click('[data-a=share]');await pg.wait_for_timeout(150);txt=await pg.evaluate('navigator.clipboard.readText()');print(txt);link=re.search(r'http\S+',txt).group(0)
    ok('ab' not in link.split('#')[1].replace('ablls',''),'link does not name the learner')
    await pg.click('[data-open="0"]');await pg.wait_for_timeout(150);first=await pg.inner_text('#mspill');await pg.click('#score [data-r="+"]');await pg.click('[data-tn=next]');await pg.wait_for_timeout(150);ok(await pg.inner_text('#mspill')!=first,'next target opens')
    await pg.click('[data-tn=plan]');await pg.wait_for_selector('.pl');ok('2 of 3' in await pg.inner_text('#stage'),'list shows what was run today')
    # build the list on its own page; the button also shows beside the score tabs
    await pg.select_option('#padd [name=A]','B');await pg.select_option('#padd [name=N]','5');await pg.click('#padd .acc');ok(await pg.locator('.pl').count()==4 and 'B5' in await pg.inner_text('#stage'),'item added on the session list page')
    await pg.click('[data-a=clear]');await pg.click('[data-a=stars]');ok(await pg.locator('.pl').count()==3,'starred targets added in one tap')
    await pg.evaluate("location.hash='outcomes'");await pg.click('[data-tab=score]');ok(await pg.is_visible('.otb [data-a=plan]'),'make session list is on the Score tab')
    await pg.evaluate("location.hash='plan'");await pg.wait_for_selector('.pl')
    c2=await b.new_context(viewport={'width':744,'height':1133},service_workers='block');q=await c2.new_page();q.on('pageerror',lambda e:errs.append(str(e)))
    await q.goto(link.replace('C15','C17~4').replace('#plan?ablls=','#plan?ablls=Z99,%3Cimg%3E,'));await q.wait_for_selector('#pin');ok('Z99' not in await q.inner_text('#pin'),'unknown codes in a link are dropped')
    await q.fill('#pin input','tt');await q.click('#pin .acc');ok(await q.input_value('#skin')=='ablls' and await q.locator('.pl').count()==3,'therapist gets the list')
    i=await q.evaluate("[...document.querySelectorAll('.pl')].findIndex(e=>e.innerText.includes('C17'))");await q.click(f'[data-open="{i}"]');await q.wait_for_timeout(200)
    ok(await q.input_value('#tools [data-k=n]')=='4' and await q.locator('.opt').count()==4,'field size from the list is used')
    for w,h in [(1024,768),(744,1133),(390,844)]:
      await q.set_viewport_size({'width':w,'height':h})
      for d in ['plan','own','listener']:
        await q.evaluate(f"location.hash='{d}'");await q.wait_for_timeout(150)
        o=await q.evaluate("(()=>{const s=document.querySelector('#stage');return Math.max(s.scrollWidth-s.clientWidth,document.documentElement.scrollWidth-innerWidth)})()")
        if o>1: errs.append(f'overflow {d} {w} {o}')
        await q.screenshot(path=f'tests/shots/task-{d}-{w}.png')
    await pg.evaluate("location.hash='outcomes'");await pg.click('[data-tab=score]');await pg.click('[data-dom=C]');await pg.screenshot(path='tests/shots/task-score.png')
    # score levels come only from a file loaded on the device (blank pages here; the real PDF is never in the repo)
    import io
    from PIL import Image
    def pdf(n):
      f=io.BytesIO();im=[Image.new('L',(110,85),200) for _ in range(n)];im[0].save(f,'PDF',save_all=True,append_images=im[1:],resolution=10);return {'name':'a.pdf','mimeType':'application/pdf','buffer':f.getvalue()}
    await pg.click('[data-lv=C17]');await pg.set_input_files('#olvf',pdf(3));await pg.wait_for_function("document.querySelector('#olvm').textContent.includes('93-page')");ok(True,'a different PDF is refused')
    await pg.set_input_files('#olvf',pdf(93));await pg.wait_for_selector('.olc canvas');await pg.reload();await pg.wait_for_selector('.oas');await pg.wait_for_timeout(200);await pg.click('[data-lv=C18]');await pg.wait_for_selector('.olc canvas');ok(await pg.locator('.olc canvas').count()==1,'levels shown, file kept after a reload')
    n=await pg.evaluate("performance.getEntriesByType('resource').filter(r=>!r.name.startsWith(location.origin)&&!r.name.startsWith('blob:')&&!r.name.includes('fonts.g')).length");ok(n==0,'nothing sent elsewhere')
    # the same row opens over the task page while scoring
    await pg.click('[data-pr=C17]');await pg.click('[data-tn=lv]');await pg.wait_for_selector('#lvs .olc canvas');await pg.keyboard.press('1')
    ok(await pg.locator('#lvs').is_visible() and 'C17' in await pg.inner_text('#lvs h2'),'goal and levels open on the task page')
    await pg.click('#lvs [data-l=score]');await pg.wait_for_selector('.oas');ok(await pg.locator('#lvs').count()==0 and await pg.is_visible('#oi-C17'),'sheet leads to the item score')
    await pg.click('[data-lv=C18]');await pg.wait_for_selector('.olc canvas')
    await pg.click('[data-a=lvdrop]');await pg.wait_for_selector('#olvf',state='attached');ok(True,'file removed from the device')
    await pg.evaluate("location.hash='plan'");await pg.wait_for_timeout(100);await pg.screenshot(path='tests/shots/task-plan.png')
    print('ERRORS:',*errs,sep='\n');await b.close();assert not errs
asyncio.run(main())
