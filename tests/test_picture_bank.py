import asyncio, json
from playwright.async_api import async_playwright
BANK=json.load(open('bank/bank.json'))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--no-sandbox'])
        pg = await b.new_page(viewport={'width':1180,'height':820})
        errs=[]
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append('console:'+m.text) if m.type=='error' else None)
        await pg.goto('http://localhost:8765/#bank'); await pg.wait_for_timeout(1500)
        modes={'noun':['browse','tact','lr','match','nonid'],'text':['browse','tact','lr','match'],'pair':['browse','pairs','tact','lr'],'seq':['browse','seq','tact']}
        problems=[]; n=0
        for t in BANK['topics']:
            for m in modes[t['kind']]:
                await pg.select_option('#tools select[data-k=topic]', t['id']); await pg.wait_for_timeout(120)
                await pg.select_option('#tools select[data-k=mode]', m); await pg.wait_for_timeout(300)
                txt = await pg.inner_text('#stage')
                imgs = await pg.eval_on_selector_all('#stage img', 'e=>e.length')
                if 'went wrong' in txt or (imgs==0 and 'No item in this topic has two' not in txt and 'No pairs' not in txt and 'No sequences' not in txt):
                    problems.append((t['id'],m,txt[:80],imgs))
                if m in ('lr','match','nonid','pairs') and imgs:
                    nopt = await pg.eval_on_selector_all('#stage .opt','e=>e.length')
                    if nopt<2: problems.append((t['id'],m,'options:',nopt,txt[:60]))
                    else:
                        await pg.click('#stage .opt', timeout=3000); n+=1
                if m=='seq' and imgs:
                    # solve the sequence in order using the data
                    for _ in range(8):
                        ok = await pg.evaluate("""()=>{const o=[...document.querySelectorAll('#stage .opt')];return o.length}""")
                        if not ok: break
                        await pg.click('#stage .opt', timeout=3000)
                        await pg.wait_for_timeout(60)
        print('topic/mode problems:', problems)
        log = await pg.evaluate("()=>JSON.parse(localStorage.getItem('vbk:log')||'[]').length")
        print('trials logged:', log, 'taps:', n)
        # built-in pages show bank photos
        res={}
        for page in ['tact','listener','vpmts','lrffc']:
            await pg.evaluate(f"location.hash='#{page}'"); await pg.wait_for_timeout(600)
            res[page]=await pg.eval_on_selector_all('#stage img.ph','e=>e.map(x=>x.getAttribute("src")).filter(s=>s.startsWith("bank/")).length')
        print('bank photos visible on built-in pages:', res)
        info = await pg.evaluate("()=>{const B=window.__vbk.BMAP;return Object.fromEntries(Object.entries(B).map(([k,m])=>[k,{items:m.size,photos:[...m.values()].reduce((a,v)=>a+v.length,0)}]))}")
        print('linked to built-in items:', info)
        # offline save
        await pg.evaluate("location.hash='#bank'"); await pg.wait_for_timeout(500)
        await pg.click('#bkoff')
        for _ in range(120):
            t = await pg.inner_text('#bkoffn')
            if 'Saved on this' in t or 'failed' in t or 'Could not' in t: break
            await pg.wait_for_timeout(500)
        print('offline:', t, await pg.evaluate("async()=>{const c=await caches.open('vbk-bank-v1');return (await c.keys()).length}"))
        await pg.evaluate("location.hash='#data'"); await pg.wait_for_timeout(500)
        await pg.screenshot(path='tests/out_bank_data.png')
        await pg.evaluate("location.hash='#tact'"); await pg.wait_for_timeout(500)
        await pg.screenshot(path='tests/out_bank_tact.png')
        print('ERRORS', errs[:10])
        await b.close()
asyncio.run(main())
