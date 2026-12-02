import asyncio,json
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPad; CPU OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'
T='tests/img/'
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':744,'height':1133},has_touch=True,user_agent=UA,accept_downloads=True)
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto('http://localhost:8765/index.html#library');await pg.wait_for_timeout(600)
    await pg.evaluate("localStorage.clear();indexedDB.deleteDatabase('vbk')");await pg.reload();await pg.wait_for_timeout(600)
    # batch add: two dog photos + one new item 'Mom'
    await pg.set_input_files('input[data-add="pick"]',[T+'dog1.jpg',T+'dog2.jpg',T+'mom.jpg']);await pg.wait_for_timeout(1200)
    print('pending rows:',await pg.locator('.prow').count())
    # save without names -> error
    await pg.click('[data-a="savep"]');await pg.wait_for_timeout(200);print('validation:',await pg.inner_text('#perr'))
    await pg.fill('[data-pl="0"]','dog');await pg.fill('[data-pl="1"]','dog');await pg.fill('[data-pl="2"]','Mom')
    await pg.select_option('[data-pc="2"]','custom')
    await pg.click('[data-a="savep"]');await pg.wait_for_timeout(800)
    await pg.fill('#lq','dog');await pg.wait_for_timeout(300)
    card=pg.locator('.li').filter(has_text='dog').first
    print('dog exemplars:',await card.locator('.exb').count(),'(emoji + 3 variants + 2 photos expected = 6)')
    sizes=await pg.evaluate("Promise.all(__vbk.PH().map(p=>new Promise(r=>{const i=new Image();i.onload=()=>r([p.label,i.naturalWidth,i.naturalHeight,p.blob.size]);i.src=p.url})))")
    print('stored photo sizes:',sizes)
    # toggle emoji off for dog
    await card.locator('.exb').first.click();await pg.wait_for_timeout(200)
    print('dog sel:',await pg.evaluate("__vbk.SEL()['objects:dog']"))
    # per-item add photo to cat
    await pg.fill('#lq','cat');await pg.wait_for_timeout(300)
    await pg.locator('.li').filter(has_text='cat').first.locator('input[data-for]').set_input_files(T+'dog2.jpg');await pg.wait_for_timeout(800)
    print('cat photos:',await pg.evaluate("__vbk.PH().filter(p=>p.label==='cat').length"))
    # hide 'cat'
    await pg.locator('.li').filter(has_text='cat').first.locator('input[data-hide]').uncheck();await pg.wait_for_timeout(200)
    # reload -> persistence
    await pg.reload();await pg.wait_for_timeout(1200)
    print('after reload PH:',await pg.evaluate("__vbk.PH().map(p=>p.label).sort().join(',')"),'| cat hidden:',await pg.evaluate("__vbk.isHidden('objects',{label:'cat'})"))
    # tact deck: category animal shows photos for dog
    await pg.evaluate("location.hash='tact'");await pg.wait_for_timeout(300)
    await pg.select_option('#tools select[data-k="set"]','objects');await pg.select_option('#tools select[data-k="cat"]','animal');await pg.wait_for_timeout(300)
    pool=await pg.evaluate("__vbk.setPool('objects','animal').map(x=>x.label+':'+(x._ex&&x._ex.url?'photo':'pic'))")
    print('cat in pool:',any(x.startswith('cat:') for x in pool),'| dog uses:',[x for x in pool if x.startswith('dog:')])
    # custom item in My photos
    print('custom pool:',await pg.evaluate("__vbk.setPool('objects','custom').map(x=>x.label+':'+(x._ex&&x._ex.url?'photo':'pic'))"))
    # listener arrays render photo img
    await pg.evaluate("location.hash='listener'");await pg.wait_for_timeout(200)
    await pg.select_option('#tools select[data-k="mode"]','array');await pg.select_option('#tools select[data-k="set"]','objects');await pg.select_option('#tools select[data-k="cat"]','custom');await pg.wait_for_timeout(300)
    await pg.select_option('#tools select[data-k="n"]','2');await pg.wait_for_timeout(300)
    print('listener prompt:',await pg.inner_text('.prompt span'),'| imgs:',await pg.locator('.opt img.ph').count())
    # nonidentical uses photos
    await pg.evaluate("location.hash='vpmts'");await pg.wait_for_timeout(200)
    await pg.select_option('#tools select[data-k="mode"]','nonid');await pg.wait_for_timeout(300)
    seen=0
    for i in range(12):
      seen+=await pg.locator('.sample img.ph').count();await pg.click('#score [data-x="skip"]');await pg.wait_for_timeout(40)
    print('nonid trials with photo sample (of 12):',seen)
    await pg.screenshot(path='tests/shots/lib-nonid.png')
    # mand: add photo reinforcer
    await pg.evaluate("location.hash='mand'");await pg.wait_for_timeout(300)
    await pg.fill('#al','slime');await pg.set_input_files('#aph',T+'slime.jpg');await pg.click('#addf button.acc');await pg.wait_for_timeout(1000)
    print('mand slime photo tile:',await pg.locator('.mi').filter(has_text='slime').locator('img.ph').count())
    await pg.screenshot(path='tests/shots/lib-mand.png')
    # library export (download fallback) and import into fresh context
    await pg.evaluate("location.hash='library'");await pg.wait_for_timeout(400)
    async with pg.expect_download() as dl: await pg.click('[data-a="exp"]')
    d=await dl.value;path='tests/img/lib.json';await d.save_as(path)
    j=json.load(open(path));print('export photos:',len(j['photos']),'sel keys:',list(j['sel'].keys()))
    await pg.screenshot(path='tests/shots/lib-page.png',full_page=False)
    ctx2=await b.new_context(viewport={'width':1133,'height':744},has_touch=True,user_agent=UA)
    p2=await ctx2.new_page();p2.on('pageerror',lambda e:errs.append(str(e)))
    await p2.goto('http://localhost:8765/index.html#library');await p2.wait_for_timeout(800)
    await p2.set_input_files('input[data-imp]',path);await p2.wait_for_timeout(1500)
    print('import msg:',await p2.inner_text('#lmsg'),'| PH:',await p2.evaluate("__vbk.PH().length"),'| cat hidden:',await p2.evaluate("__vbk.isHidden('objects',{label:'cat'})"))
    await p2.set_input_files('input[data-imp]',path);await p2.wait_for_timeout(1500)
    print('re-import (dedupe):',await p2.inner_text('#lmsg'),'| PH:',await p2.evaluate("__vbk.PH().length"))
    # picture mode emoji only
    await p2.select_option('#pm','emoji');await p2.wait_for_timeout(100)
    print('emoji-only dog:',await p2.evaluate("__vbk.setPool('objects','animal').filter(x=>x.label==='dog').map(x=>x._ex.url?'photo':x._ex.e)"))
    print('errors',errs);await b.close()
asyncio.run(main())
