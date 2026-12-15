#!/usr/bin/env python3
"""Verify compact hero geometry, mode changes, footer navigation and smooth motion."""
import asyncio,json,os,sys
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1]
TARGET=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT/'.clone-work/redesign-stage'
OUT=ROOT/'.clone-work/redesign-v7-check'
GEOMETRY="""() => {
 let box=s=>document.querySelector(s).getBoundingClientRect();
 let h=box('.rd-hero'),f=box('.rd-filters'),copy=box('.rd-hero-copy'),cta=box('.lq-cta'),p=box('.rd-promotions');
 return {centerDelta:f.top+f.height/2-h.bottom,horizontalDelta:f.left+f.width/2-innerWidth/2,filterTop:f.top,filterHeight:f.height,filterBottom:f.bottom,heroHeight:h.height,copyHeight:copy.height,promoHeight:p.height,gap:f.top-Math.max(cta.bottom,innerWidth>=768?p.bottom:cta.bottom),columns:innerWidth<768||p.left>=copy.right+20,phoneAndCtaFit:[...document.querySelectorAll('.rd-hero-phones h3,.lq-cta')].every(e=>{let r=e.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth}),promoInsideHero:document.querySelector('.rd-hero').contains(document.querySelector('.rd-promotions'))};
}"""
async def main():
 OUT.mkdir(exist_ok=True)
 async with async_playwright() as p:
  exe=os.environ.get('CHROMIUM_PATH') or next(str(x) for x in (Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux64/chrome'))
  b=await p.chromium.launch(executable_path=exe,args=['--no-sandbox']);reports=[]
  for w in [1920,1440,1280,1200,1024,768,390,320]:
   page=await b.new_page(viewport={'width':w,'height':1000},offline=True,reduced_motion='reduce');errors=[];remote=[]
   page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:remote.append(r.url) if r.url.startswith('http') else None)
   await page.goto((TARGET/'index.html').as_uri());await page.wait_for_timeout(2400);await page.locator('#cookie-notice-accept').click();await page.add_style_tag(content='.tire_fitting,#gotop{display:none!important}')
   await page.evaluate('scrollTo(0,0)');geometry=await page.evaluate(GEOMETRY);checks={}
   checks['selectionCenteredOnVideoEdge']=abs(geometry['centerDelta'])<1 and abs(geometry['horizontalDelta'])<1
   checks['heroContentDoesNotOverlapSelection']=geometry['gap']>=24 and geometry['columns'] and geometry['phoneAndCtaFit']
   checks['responsivePromotionPlacement']=geometry['promoInsideHero']==(w>=768)
   checks['compactDesktopHero']=w<1200 or (geometry['copyHeight']<400 and geometry['promoHeight']<400 and geometry['filterHeight']<350)
   for modes in [('TiresByAuto','RimsBySpec'),('TiresBySpec','RimsByAuto')]:
    await page.locator('.dropbtn').select_option(modes[0]);await page.locator('.rims_dropbtn').select_option(modes[1]);await page.wait_for_timeout(120)
    g=await page.evaluate(GEOMETRY);checks['centerAfter'+''.join(modes)]=abs(g['centerDelta'])<1 and g['gap']>=24
   await page.evaluate('scrollTo(0,0)');await page.screenshot(path=str(OUT/f'opening-{w}.png'))
   if w>=1200:
    checks['catalogIconAndTextAligned']=await page.locator('.department-icon').evaluate("e=>{let r=e.getBoundingClientRect(),i=e.querySelector('.merchant-svg-icon').getBoundingClientRect(),t=e.querySelector('.department-text').getBoundingClientRect();return r.height===50&&Math.abs(i.y+i.height/2-t.y-t.height/2)<.5&&Math.abs(i.left-r.left-(r.right-t.right))<.5&&Math.abs(t.left-i.right-parseFloat(getComputedStyle(e).gap))<.5&&e.innerText.includes('АКБ')&&!e.innerText.includes('акб')}")
    checks['search50px14px']=await page.locator('#site-header form.form-search').evaluate("e=>e.getBoundingClientRect().height===50&&getComputedStyle(e.querySelector('input')).fontSize==='14px'")
    await page.locator('.department-icon').hover();await page.wait_for_timeout(280);await page.locator('#department-menu .this_is_rims > a').hover();await page.wait_for_timeout(280)
    checks['catalogOpens']=await page.locator('#department-menu .this_is_rims > ul').evaluate("e=>getComputedStyle(e).visibility==='visible'&&getComputedStyle(e).opacity==='1'")
   footer=page.locator('#site-footer');await footer.scroll_into_view_if_needed();await page.mouse.move(0,0);await page.wait_for_timeout(300)
   headings=await footer.locator('.widget-title').all_text_contents();checks['footerOrder']=headings==['О компании','Партнерам','Каталог','Покупателям']
   checks['footerCategoriesUseCatalogUrls']=await page.evaluate("() => {let known=new Set([...document.querySelectorAll('.rd-catalog-card')].map(e=>e.href)),links=[...document.querySelectorAll('#rd-footer-catalog-menu a')];return links.length===6&&links.every(e=>known.has(e.href))}")
   checks['footerColumnsFit']=await footer.locator('.footer-widgets-area').evaluate_all("es=>es.every(e=>{let r=e.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&e.scrollWidth<=e.clientWidth+1})")
   checks['reducedMotionRespected']=await page.locator('.rd-catalog-card').first.evaluate("e=>parseFloat(getComputedStyle(e).transitionDuration)<.001")
   checks['noHorizontalScroll']=await page.evaluate('document.documentElement.scrollWidth===innerWidth')
   await footer.screenshot(path=str(OUT/f'footer-{w}.png'))
   reports.append({'viewport':w,'geometry':geometry,'checks':checks,'errors':errors,'external_requests':remote});await page.close()
  # Exercise real transition progress and breakpoint changes in the same page.
  page=await b.new_page(viewport={'width':1440,'height':1000},offline=True,reduced_motion='no-preference')
  await page.goto((TARGET/'index.html').as_uri());await page.wait_for_timeout(2400);await page.locator('#cookie-notice-accept').click()
  card=page.locator('.rd-catalog-card').first;await card.scroll_into_view_if_needed();await page.wait_for_timeout(850);await page.mouse.move(0,0);await page.wait_for_timeout(500)
  await card.hover();await page.wait_for_timeout(100)
  mid=await card.evaluate("e=>new DOMMatrix(getComputedStyle(e).transform).m42");await page.wait_for_timeout(500)
  end=await card.evaluate("e=>new DOMMatrix(getComputedStyle(e).transform).m42");await page.mouse.move(0,0);await page.wait_for_timeout(550)
  reset=await card.evaluate("e=>new DOMMatrix(getComputedStyle(e).transform).m42")
  assert -4<mid<0 and abs(end+4)<.1 and abs(reset)<.1,(mid,end,reset)
  for w in [390,1440]:
   await page.set_viewport_size({'width':w,'height':1000});await page.evaluate('scrollTo(0,0)');await page.wait_for_timeout(400)
   g=await page.evaluate(GEOMETRY);assert abs(g['centerDelta'])<1 and g['promoInsideHero']==(w>=768),g
  await page.close();await b.close()
 (OUT/'layout.json').write_text(json.dumps({'viewports':reports,'motion':{'hoverMidY':mid,'hoverEndY':end,'resetY':reset,'responsiveReparenting':True}},ensure_ascii=False,indent=2))
 print(json.dumps([{'viewport':r['viewport'],'failed':[k for k,v in r['checks'].items() if not v],'errors':r['errors']} for r in reports],ensure_ascii=False))
 assert all(all(r['checks'].values()) and not r['errors'] and not r['external_requests'] for r in reports)
asyncio.run(main())
