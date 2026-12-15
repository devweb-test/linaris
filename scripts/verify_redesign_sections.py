#!/usr/bin/env python3
"""Check real carousel states, card geometry and the new content sections offline."""
import asyncio,json,os,sys
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1]
TARGET=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT/'.clone-work/redesign-stage'
async def main():
 out=ROOT/'.clone-work/redesign-check';out.mkdir(exist_ok=True)
 reports=[]
 async with async_playwright() as p:
  executable=os.environ.get('CHROMIUM_PATH') or next(str(x) for x in (Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux64/chrome'))
  b=await p.chromium.launch(executable_path=executable,args=['--no-sandbox'])
  for width in [1440,1280,768,390,320]:
   c=await b.new_context(viewport={'width':width,'height':1000},offline=True,reduced_motion='reduce')
   page=await c.new_page();await page.goto((TARGET/'index.html').as_uri());await page.wait_for_timeout(2400)
   await page.locator('#cookie-notice-accept').click()
   await page.add_style_tag(content='.tire_fitting,#gotop{display:none!important}')
   checks={}
   checks['catalogLinksFromMenu']=await page.evaluate("() => {let known=new Set([...document.querySelectorAll('#department-menu a')].map(e=>e.href));let cards=[...document.querySelectorAll('.rd-catalog-card')];return cards.length===8&&cards.every(e=>known.has(e.href))}")
   checks['catalogGroups']=await page.locator('.rd-catalog').count()==2
   checks['separateAdvantages']=await page.evaluate("document.querySelectorAll('.rd-advantages .rd-advantage').length===8&&!document.querySelector('.rd-questions .rd-advantages-copy')&&!document.querySelector('.rd-questions .rd-advantage')")
   checks['callablePhones']=await page.locator('.rd-questions-phones a[href^="tel:"]').count()==2
   await page.locator('.rd-questions [data-offline-chat]').click()
   await page.locator('#offline-notice').wait_for(state='visible')
   checks['chatBoundaryExplained']='Чат доступен' in await page.locator('#offline-notice').inner_text()
   await page.locator('#offline-notice button').click()
   slider=page.locator('.rd-campaigns-desktop .swiper' if width>=1200 else '.rd-campaigns-mobile .swiper')
   await slider.scroll_into_view_if_needed();await slider.evaluate('e=>e.swiper.autoplay.stop()')
   campaigns=[]
   for i in range(9):
    await slider.evaluate('(e,i)=>e.swiper.slideToLoop(i,0)',i);await page.wait_for_timeout(110)
    campaigns.append(await slider.locator('.swiper-slide-active').evaluate('''e=>{let r=e.getBoundingClientRect(),c=e.querySelector('.rd-banner-copy').getBoundingClientRect();return {campaign:e.dataset.campaign,fits:c.top>=r.top&&c.bottom<=r.bottom-12&&c.left>=r.left&&c.right<=r.right,height:c.height,slideHeight:r.height,source:getComputedStyle(e.querySelector('.swiper-slide-bg')).backgroundImage}}'''))
   checks['allBannerCopyFits']=len(campaigns)==9 and all(x['fits'] for x in campaigns)
   checks['allBannersHaveNewArtwork']=all('/generated/banner-' in x['source'] for x in campaigns)
   checks['arrowsCentered']=await slider.evaluate('''e=>{let bs=[...e.querySelectorAll('.elementor-swiper-button')].map(b=>{let r=b.getBoundingClientRect(),i=b.querySelector('svg').getBoundingClientRect();return {y:r.y+r.height/2,iconCentered:Math.abs(r.x+r.width/2-i.x-i.width/2)<1&&Math.abs(r.y+r.height/2-i.y-i.height/2)<1}});return bs.length===2&&bs.every(b=>b.iconCentered)&&Math.abs(bs[0].y-bs[1].y)<1}''')
   await slider.evaluate('e=>e.swiper.slideToLoop(0,0)');await page.wait_for_timeout(150)
   await page.evaluate('document.getAnimations().forEach(a=>{if(Number.isFinite(a.effect?.getTiming().iterations))a.finish()})')
   await slider.screenshot(path=str(out/f'banner-v4-{width}.png'))
   await page.locator('.rd-services').scroll_into_view_if_needed();await page.wait_for_timeout(900)
   await page.mouse.move(0,0)
   services=await page.locator('.rd-service-card').evaluate_all('''es=>es.map(e=>{let r=e.getBoundingClientRect(),p=e.querySelector('.rd-service-price .elementor-heading-title').getBoundingClientRect(),t=e.querySelector('.rd-service-title').getBoundingClientRect(),h=e.querySelector('.rd-service-title h3').getBoundingClientRect();return {top:r.top,height:r.height,priceY:p.top-r.top,priceH:p.height,titleY:t.top-r.top,textY:h.top-r.top,textFits:h.bottom<=r.bottom-12}})''')
   checks['serviceBadgesAligned']=max(x['priceY'] for x in services)-min(x['priceY'] for x in services)<1 and max(x['priceH'] for x in services)-min(x['priceH'] for x in services)<1
   checks['serviceTitlesAligned']=max(x['textY'] for x in services)-min(x['textY'] for x in services)<1 and all(x['textFits'] for x in services)
   row_size=4 if width>=1200 else 2 if width>=768 else 1
   checks['serviceRowsAligned']=all(max(x['top'] for x in services[i:i+row_size])-min(x['top'] for x in services[i:i+row_size])<1 for i in range(0,len(services),row_size))
   await page.locator('.rd-services').screenshot(path=str(out/f'services-v4-{width}.png'))
   for name,selector in [('catalog','.rd-catalog-tires'),('advantages','.rd-advantages'),('questions','.rd-questions')]:
    await page.locator(selector).scroll_into_view_if_needed();await page.wait_for_timeout(700)
    await page.mouse.move(0,0)
    await page.evaluate('document.getAnimations().forEach(a=>{if(Number.isFinite(a.effect?.getTiming().iterations))a.finish()})')
    await page.locator(selector).screenshot(path=str(out/f'{name}-v4-{width}.png'))
   reports.append({'viewport':width,'checks':checks,'campaigns':campaigns,'services':services})
   await c.close()
  await b.close()
 (out/'sections.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2))
 print(json.dumps([{'viewport':r['viewport'],'checks':r['checks']} for r in reports],indent=2))
 assert all(all(r['checks'].values()) for r in reports)
asyncio.run(main())
