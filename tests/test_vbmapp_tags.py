import asyncio
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPad; CPU OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':744,'height':1133},has_touch=True,user_agent=UA)
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto('http://localhost:8765/index.html#tact');await pg.wait_for_timeout(500)
    await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(400)
    # untagged trial
    await pg.tap('#score [data-r="+"]');await pg.wait_for_timeout(100)
    # tag Tact 5 and score 3 without resetting deck position
    pos1=await pg.inner_text('.pos')
    await pg.select_option('#tools select[data-tg="ms"]','Tact 5');await pg.wait_for_timeout(150)
    pos2=await pg.inner_text('.pos');pill=await pg.inner_text('#mspill')
    for r in ['+','P','-']: await pg.tap(f'#score [data-r="{r}"]');await pg.wait_for_timeout(60)
    print('deck kept position:',pos1==pos2,'| pill:',pill,'| last:',await pg.inner_text('#last'))
    # listener tagged Listener 8 with auto taps
    await pg.evaluate("location.hash='listener'");await pg.wait_for_timeout(300)
    await pg.select_option('#tools select[data-k="mode"]','array');await pg.wait_for_timeout(300)
    await pg.select_option('#tools select[data-tg="ms"]','Listener 8');await pg.wait_for_timeout(150)
    for i in range(3):
      o=await pg.query_selector('.opt');await o.tap();await pg.wait_for_timeout(550)
    # options per page
    await pg.evaluate("location.hash='academic'");await pg.wait_for_timeout(300)
    opts=await pg.eval_on_selector_all('#tools select[data-tg="ms"] option','e=>e.map(o=>o.value)')
    print('academic ms options:',opts[:2],'...',opts[-1],len(opts))
    await pg.evaluate("location.hash='play'");await pg.wait_for_timeout(300)
    print('play groups:',await pg.eval_on_selector_all('#tools select[data-tg="ms"] optgroup','e=>e.map(o=>o.label)'))
    # data page
    await pg.evaluate("location.hash='data'");await pg.wait_for_timeout(300)
    rows=await pg.eval_on_selector_all('.data table:first-of-type tbody tr','e=>e.map(r=>r.innerText.replace(/\\s+/g," "))')
    print('by milestone:',rows)
    # retag untagged
    await pg.select_option('.retag','Tact 4');await pg.wait_for_timeout(300)
    rows=await pg.eval_on_selector_all('.data table:first-of-type tbody tr','e=>e.map(r=>r.innerText.replace(/\\s+/g," "))')
    print('after retag:',rows,'| last:',await pg.inner_text('#last'))
    await pg.click('[data-a="sum"]');await pg.wait_for_timeout(200)
    print(await pg.input_value('#out'))
    await pg.click('[data-a="csv"]');await pg.wait_for_timeout(200)
    print((await pg.input_value('#out')).split('\n')[:3])
    await pg.screenshot(path='tests/shots/ms-data.png',full_page=True)
    await pg.evaluate("location.hash='tact'");await pg.wait_for_timeout(300)
    await pg.screenshot(path='tests/shots/ms-tact.png')
    print('errors',errs);await b.close()
asyncio.run(main())
