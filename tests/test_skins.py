import asyncio,json
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPad; CPU OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':1133,'height':744},has_touch=True,user_agent=UA)
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto('http://localhost:8765/index.html');await pg.wait_for_timeout(500)
    await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(500)
    bad=[]
    for skin in ['vbmapp','ablls','afls','peak']:
      await pg.select_option('#skin',skin);await pg.wait_for_timeout(300)
      navs=await pg.eval_on_selector_all('#nav a','e=>e.map(a=>a.dataset.id)')
      title=await pg.title();acc=await pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--acc')")
      print(skin,'|',title,'| accent',acc.strip(),'| nav:',len(navs))
      for d in navs:
        await pg.evaluate(f"location.hash='{d}'");await pg.wait_for_timeout(150)
        sels=await pg.eval_on_selector_all('#tools select[data-k]','els=>els.map(e=>[e.dataset.k,[...e.options].map(o=>o.value)])')
        variants=[(None,None)] + ([(sels[0][0],v) for v in sels[0][1]] if sels and d not in('library','data') else [])
        for k,v in variants:
          if k: await pg.select_option(f'#tools select[data-k="{k}"]',v);await pg.wait_for_timeout(100)
          txt=await pg.inner_text('#stage')
          if 'went wrong' in txt: bad.append(f'{skin}/{d}/{v}: {txt[:160]}')
          o=await pg.query_selector('.opt')
          if o:
            await o.click();await pg.wait_for_timeout(120)
          sb=await pg.query_selector('#score [data-r="+"]')
          if sb: await sb.click();await pg.wait_for_timeout(60)
    print('render failures:',bad)
    # tagging per skin
    await pg.select_option('#skin','ablls');await pg.evaluate("location.hash='tact'");await pg.wait_for_timeout(300)
    await pg.select_option('#tools select[data-tg="A"]','G');await pg.select_option('#tools select[data-tg="N"]','12');await pg.wait_for_timeout(100)
    print('ABLLS pill:',await pg.inner_text('#mspill'))
    for r in ['+','+','-']: await pg.click(f'#score [data-r="{r}"]');await pg.wait_for_timeout(40)
    await pg.select_option('#skin','afls');await pg.evaluate("location.hash='money'");await pg.wait_for_timeout(300)
    await pg.select_option('#tools select[data-k="task"]','make');await pg.wait_for_timeout(200)
    await pg.select_option('#tools select[data-tg="A"]','Community: Money');await pg.select_option('#tools select[data-tg="N"]','4');await pg.wait_for_timeout(100)
    print('AFLS pill:',await pg.inner_text('#mspill'))
    # make an amount correctly
    tgt=await pg.inner_text('.prompt span');print('money prompt:',tgt)
    await pg.click('[data-a="done"]');await pg.wait_for_timeout(100)
    await pg.select_option('#skin','peak');await pg.evaluate("location.hash='equiv'");await pg.wait_for_timeout(300)
    await pg.select_option('#tools select[data-tg="A"]','E');await pg.fill('#tools input[data-tg="N"]','4b');await pg.wait_for_timeout(100)
    print('PEAK pill:',await pg.inner_text('#mspill'))
    for i in range(4):
      o=await pg.query_selector('.opt');await o.click();await pg.wait_for_timeout(1000)
    print('equiv foot:',await pg.inner_text('.trial .note'))
    await pg.screenshot(path='tests/shots/s-equiv.png')
    await pg.select_option('#tools select[data-k="ph"]','CA');await pg.wait_for_timeout(200)
    o=await pg.query_selector('.opt');await o.click();await pg.wait_for_timeout(200)
    print('test phase feedback hidden:',await pg.locator('.opt.good,.opt.bad').count()==0)
    # data page grouping
    await pg.evaluate("location.hash='data'");await pg.wait_for_timeout(300)
    rows=await pg.eval_on_selector_all('.data table:first-of-type tbody tr','e=>e.slice(0,8).map(r=>r.innerText.replace(/\\s+/g," ").slice(0,90))')
    print('PEAK data header:',await pg.locator('.data h2').nth(1).inner_text());print(rows)
    await pg.click('[data-a="csv"]');await pg.wait_for_timeout(150)
    lines=(await pg.input_value('#out')).split('\n');print(lines[0]);print([l for l in lines if 'G12' in l or 'Money 4' in l or 'PEAK-E 4B' in l][:3])
    # screenshots of new pages
    shots=[('ablls','routines',None),('afls','money','count'),('afls','time','read'),('afls','signs','lr'),('ablls','spelling',None),('peak','frames','derived'),('afls','sequence',None),('vbmapp','pref',None)]
    for skin,d,task in shots:
      await pg.select_option('#skin',skin);await pg.evaluate(f"location.hash='{d}'");await pg.wait_for_timeout(250)
      if task: await pg.select_option('#tools select[data-k="task"]',task);await pg.wait_for_timeout(250)
      await pg.screenshot(path=f'tests/shots/s-{skin}-{d}.png')
    print('errors',errs[:10]);await b.close()
asyncio.run(main())
