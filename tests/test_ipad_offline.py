import asyncio
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPad; CPU OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(args=['--no-sandbox'])
    for name,vp in [('portrait',(744,1133)),('landscape',(1133,744))]:
      ctx=await b.new_context(viewport={'width':vp[0],'height':vp[1]},has_touch=True,is_mobile=True,user_agent=UA,device_scale_factor=2)
      pg=await ctx.new_page();errs=[]
      pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.goto('http://localhost:8765/index.html#listener');await pg.wait_for_timeout(800)
      await pg.select_option('#tools select[data-k="mode"]','array');await pg.wait_for_timeout(300)
      # tap an option via touch
      o=await pg.query_selector('.opt');await o.tap();await pg.wait_for_timeout(600)
      sb=await pg.query_selector('#score');box=await sb.bounding_box()
      print(name,'score bar bottom',box['y']+box['height'],'viewport',vp[1])
      await pg.screenshot(path=f'tests/shots/ipad-{name}-listener.png')
      for h,f in [('vpmts','puzzle'),('scenes',None),('data',None),('tact',None)]:
        await pg.evaluate(f"location.hash='{h}'");await pg.wait_for_timeout(300)
        if f: await pg.select_option('#tools select[data-k="mode"]',f);await pg.wait_for_timeout(300)
        await pg.screenshot(path=f'tests/shots/ipad-{name}-{h}.png')
      # present mode
      await pg.evaluate("location.hash='tact'");await pg.wait_for_timeout(200)
      await pg.tap('#present');await pg.wait_for_timeout(300)
      await pg.screenshot(path=f'tests/shots/ipad-{name}-present.png')
      await pg.tap('#present');await pg.wait_for_timeout(200)
      still=await pg.evaluate("document.body.classList.contains('present')")
      print(name,'present after quick tap (should stay true):',still)
      # offline test
      await pg.wait_for_timeout(1500)
      sw=await pg.evaluate("navigator.serviceWorker&&navigator.serviceWorker.controller?'controlled':'not yet'")
      await pg.reload();await pg.wait_for_timeout(800)
      sw=await pg.evaluate("navigator.serviceWorker.controller?'controlled':'no'")
      await ctx.set_offline(True)
      await pg.reload();await pg.wait_for_timeout(800)
      t=await pg.inner_text('#nav')
      print(name,'sw',sw,'offline reload ok:', 'Tact' in t, 'errors',errs)
      await ctx.close()
    await b.close()
asyncio.run(main())
