import asyncio,sys
from playwright.async_api import async_playwright
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(args=['--no-sandbox'])
    errs=[]
    for vw in [(1280,800),(390,844)]:
      pg=await b.new_page(viewport={'width':vw[0],'height':vw[1]})
      pg.on('pageerror',lambda e:errs.append(str(e)))
      pg.on('console',lambda m:errs.append(m.text) if m.type=='error' and 'fonts' not in m.text else None)
      await pg.goto('file:///home/claude/vbmapp/index.html')
      doms=await pg.eval_on_selector_all('#nav a','els=>els.map(e=>e.dataset.id)')
      for d in doms:
        await pg.evaluate(f"location.hash='{d}'");await pg.wait_for_timeout(150)
        # enumerate first select (task/set) options
        sels=await pg.eval_on_selector_all('#tools select','els=>els.map(e=>[e.dataset.k,[...e.options].map(o=>o.value)])')
        variants=[(None,None)]
        if sels: variants=[(sels[0][0],v) for v in sels[0][1]]
        for k,v in variants:
          if k:
            await pg.select_option(f'#tools select[data-k="{k}"]',v);await pg.wait_for_timeout(120)
          txt=await pg.inner_text('#stage')
          if 'went wrong' in txt: errs.append(f'{d}/{v}: {txt[:200]}')
          # click some options / score buttons
          for _ in range(3):
            o=await pg.query_selector('.opt')
            if o: await o.click(); await pg.wait_for_timeout(500)
          sb=await pg.query_selector('#score [data-r="+"]')
          if sb: await sb.click(); await pg.wait_for_timeout(80)
          if vw[0]==1280 and d in('tact','listener','vpmts','lrffc','scenes','academic','mand','play','data') and v in (None,'objects','array','identical','nonid','pattern','sort','block','puzzle','seriation','mix','farm','street','count','trace','more','items','social',sels[0][1][0] if sels else None):
            await pg.screenshot(path=f'tests/shots/{d}-{v}.png')
      if vw[0]==390:
        await pg.evaluate("location.hash='listener'");await pg.wait_for_timeout(200)
        await pg.screenshot(path='tests/shots/mobile-listener.png',full_page=True)
        await pg.evaluate("location.hash='data'");await pg.wait_for_timeout(200)
        await pg.screenshot(path='tests/shots/mobile-data.png',full_page=True)
      n=await pg.evaluate("JSON.parse(localStorage.getItem('vbk:log')||'[]').length")
      print(vw,'logged',n)
    print('ERRORS:',*errs[:30],sep='\n')
    await b.close()
asyncio.run(main())
