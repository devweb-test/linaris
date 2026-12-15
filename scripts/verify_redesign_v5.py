#!/usr/bin/env python3
"""Check compact navigation, original artwork, light footer and offline store finder."""
import asyncio,json,os,sys
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1]
TARGET=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT/'.clone-work/redesign-stage'
OUT=ROOT/'.clone-work/redesign-v5-check'
async def main():
 OUT.mkdir(exist_ok=True)
 async with async_playwright() as p:
  executable=os.environ.get('CHROMIUM_PATH') or next(str(x) for x in (Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux64/chrome'))
  browser=await p.chromium.launch(executable_path=executable,args=['--no-sandbox']);reports=[]
  for width in [1440,1280,1200,768,390,320]:
   context=await browser.new_context(viewport={'width':width,'height':1000},offline=True,reduced_motion='reduce')
   page=await context.new_page();page.set_default_timeout(10000);errors=[];remote=[]
   page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:remote.append(r.url) if r.url.startswith('http') else None)
   await page.goto((TARGET/'index.html').as_uri());await page.wait_for_timeout(2400);await page.locator('#cookie-notice-accept').click()
   await page.add_style_tag(content='.tire_fitting,#gotop{display:none!important}')
   checks={}
   if width>=1200:
    form=page.locator('#site-header form.form-search')
    metrics=await form.evaluate('''e=>{let r=e.getBoundingClientRect();return {height:r.height,controls:[...e.querySelectorAll('.search-field,.product-cat,.product-cat-label,.search-submit')].map(n=>{let q=n.getBoundingClientRect();return {height:q.height,inside:q.top>=r.top&&q.bottom<=r.bottom,font:getComputedStyle(n).fontSize}})}}''')
    checks['search50px14px']=metrics['height']==50 and all(x['inside'] and x['font']=='14px' for x in metrics['controls'])
    checks['catalogAligned50px']=await page.evaluate("() => {let a=document.querySelector('.department-icon').getBoundingClientRect(),b=document.querySelector('.header-main .site-branding').getBoundingClientRect();return a.height===50&&Math.abs(a.x-b.x)<1}")
    checks['clearPhoneLabels']=await page.locator('#site-header .header-custom-text_2 .wplb_op').first.evaluate("e=>getComputedStyle(e).opacity==='1'&&getComputedStyle(e).color==='rgb(238, 245, 248)'")
    checks['promotionsLink']=await page.locator('.rd-topbar-promotion').get_attribute('href')=='https://linaris.ru/promotions/'
    await page.screenshot(path=str(OUT/f'opening-{width}.png'))
    panels=[]
    for item in await page.locator('#primary-menu > ul > li:has(> ul)').all():
     await item.hover();await page.wait_for_timeout(300)
     panels.append(await item.locator('> ul').evaluate("e=>{let r=e.getBoundingClientRect();return {width:r.width,fits:e.scrollWidth<=e.clientWidth+1&&e.scrollHeight<=e.clientHeight+1,right:r.right,whiteSpace:getComputedStyle(e.querySelector('a')).whiteSpace}}"))
    checks['primaryMenus380pxNoScroll']=all(x['width']==380 and x['fits'] and x['right']<=width and x['whiteSpace']=='normal' for x in panels)
    await page.locator('#primary-menu > ul > li').first.hover();await page.wait_for_timeout(250);await page.screenshot(path=str(OUT/f'navigation-{width}.png'))
    await page.locator('.department-icon').hover();await page.wait_for_timeout(300)
    catalog=[]
    for item in await page.locator('#department-menu > ul > li:has(> .dropdown-submenu)').all():
     await item.locator('> a').hover();await page.wait_for_timeout(200)
     catalog.append(await item.locator('> .dropdown-submenu').evaluate("e=>{let r=e.getBoundingClientRect();return {width:r.width,fits:e.scrollWidth<=e.clientWidth+1&&e.scrollHeight<=e.clientHeight+1,right:r.right,italic:[...e.querySelectorAll('.menu_get_car_tiers')].some(n=>getComputedStyle(n).fontStyle!=='normal')}}"))
    checks['catalogMenus490pxNoScroll']=all(x['width']==490 and x['fits'] and x['right']<=width and not x['italic'] for x in catalog)
    await page.locator('#department-menu > ul > li > a').first.hover();await page.wait_for_timeout(200);await page.screenshot(path=str(OUT/f'catalog-navigation-{width}.png'))
   await page.mouse.move(0,0)
   cta=page.locator('.lq-cta');before=await cta.evaluate('e=>getComputedStyle(e).backgroundImage');await cta.hover();after=await cta.evaluate('e=>getComputedStyle(e).backgroundImage')
   checks['tireImageKeptOnHover']=before==after and '687c9cbcb1255ce63016.png' in after
   checks['bannersImmediatelyAfterSelection']=await page.evaluate("() => document.querySelector('.rd-filters').nextElementSibling.classList.contains('rd-campaigns-desktop')")
   slider=page.locator('.rd-campaigns-desktop .swiper' if width>=768 else '.rd-campaigns-mobile .swiper')
   await slider.scroll_into_view_if_needed();await slider.evaluate('e=>e.swiper.autoplay.stop()');art=[]
   for i in range(9):
    await slider.evaluate('(e,i)=>e.swiper.slideToLoop(i,0)',i);await page.wait_for_timeout(100)
    art.append(await slider.locator('.swiper-slide-active .rd-original-banner-image').evaluate("e=>{let r=e.getBoundingClientRect();return {loaded:e.complete&&e.naturalWidth>0,native:r.width<=e.naturalWidth+1,proportions:Math.abs(r.width/r.height-e.naturalWidth/e.naturalHeight)<.02,original:!e.src.includes('/generated/'),inside:r.left>=0&&r.right<=innerWidth}}"))
   checks['nineOriginalBannersUncropped']=all(all(x.values()) for x in art)
   await slider.evaluate('e=>e.swiper.slideToLoop(0,0)');await page.wait_for_timeout(150);await page.mouse.move(0,0);await slider.screenshot(path=str(OUT/f'campaign-{width}.png'))
   store=page.locator('.rd-stores');await store.scroll_into_view_if_needed();await page.wait_for_timeout(200)
   input=store.locator('input[type="search"]');await input.fill('Раевского')
   visible=store.locator('.rd-store:not([hidden])');checks['addressSearch']=await visible.count()==1 and 'Раевского' in await visible.inner_text()
   await visible.locator('summary').click();checks['storeDetailsWork']=await visible.locator('.rd-store-phone').first.is_visible()
   checks['storePhoneLink']=bool((await visible.locator('.rd-store-phone').first.get_attribute('href')).startswith('tel:'))
   await input.fill('несуществующий адрес');checks['noResultsAndReset']=await store.locator('.rd-store-empty').is_visible();await store.locator('.rd-store-empty button').click()
   checks['allNineStoresRestored']=await visible.count()==9
   await store.locator('[data-store-filter="auto"]').click();expected=sum(x['auto_service'] for x in json.loads((ROOT/'source/redesign-stores.json').read_text())['stores'])
   checks['autoServiceFilter']=await visible.count()==expected
   await store.locator('[data-store-filter="all"]').click();await store.locator('.rd-store summary').first.click();await page.wait_for_timeout(100)
   checks['offlineMapFallback']=await store.locator('.rd-map-fallback').is_visible() and (await store.locator('.rd-store-map-shell').bounding_box())['height']==(430 if width<768 else 600)
   await store.screenshot(path=str(OUT/f'contacts-{width}.png'))
   footer=page.locator('#site-footer');await footer.scroll_into_view_if_needed();await page.mouse.move(0,0);await page.wait_for_timeout(400)
   checks['lightFooterAndLogo']=await footer.evaluate("e=>getComputedStyle(e).backgroundColor==='rgb(248, 250, 246)'&&e.querySelector('.rd-footer-logo img').naturalWidth>0")
   checks['threeModernPaymentMarks']=await footer.locator('.rd-payment svg').count()==3
   if width>=768:
    a=footer.locator('.widget_nav_menu a').first;await a.hover();checks['footerOrangeHover']=await a.evaluate("e=>getComputedStyle(e).color==='rgb(194, 73, 21)'")
   await page.mouse.move(0,0);await footer.screenshot(path=str(OUT/f'footer-{width}.png'))
   checks['noHorizontalScroll']=await page.evaluate('document.documentElement.scrollWidth===innerWidth')
   reports.append({'viewport':width,'checks':checks,'errors':errors,'external_requests':remote})
   await context.close()
  await browser.close()
 (OUT/'ui.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2));print(json.dumps(reports,ensure_ascii=False,indent=2))
 assert all(all(x['checks'].values()) and not x['errors'] and not x['external_requests'] for x in reports)
asyncio.run(main())
