#!/usr/bin/env python3
"""Exercise the redesigned page's existing client UI with network disabled."""
import asyncio,json,sys,os
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1]
TARGET=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT/'.clone-work/redesign-stage'
async def main():
 async with async_playwright() as p:
  executable=os.environ.get('CHROMIUM_PATH') or next((str(x) for x in (Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux64/chrome')),None)
  b=await p.chromium.launch(executable_path=executable,headless=True,args=['--no-sandbox'])
  results=[]
  for width in [1440,1280,390]:
   c=await b.new_context(viewport={'width':width,'height':1000},offline=True)
   page=await c.new_page();page.set_default_timeout(7000);errors=[];failed=[]
   page.on('pageerror',lambda e:errors.append(str(e)));page.on('requestfailed',lambda r:failed.append(r.url))
   await page.goto((TARGET/'index.html').as_uri());await page.wait_for_timeout(2400)
   checks={}
   await page.locator('#cookie-notice-accept').click();checks['cookieDismissed']=not await page.locator('#cookie-notice').is_visible()
   logo=page.locator('#site-header .header-mobile .logo-light' if width<1200 else '#site-header .header-main .logo-light')
   checks['logoVisible']=await logo.is_visible() and (await logo.bounding_box())['width']>=120
   checks['videoPlays']=await page.locator('.rd-hero video').evaluate('v=>!v.paused&&v.currentTime>0&&v.readyState>=3')
   checks['singleCtaArrow']=await page.locator('.lq-cta__go svg').count()==1
   checks['ctaHasPhoto']=await page.locator('.lq-cta').evaluate("e=>getComputedStyle(e).backgroundImage.includes('687c9cbcb1255ce63016.png')")
   checks['manropeLoaded']=await page.evaluate("document.fonts.check('600 18px Manrope','Шины и диски')")
   checks['manropeApplied']=await page.locator('.rd-hero-title h2').evaluate("e=>getComputedStyle(e).fontFamily.startsWith('Manrope')")
   checks['videoBehindHeader']=await page.evaluate("() => {let v=document.querySelector('.rd-hero video').getBoundingClientRect(),h=document.querySelector('#site-header').getBoundingClientRect();return v.top<=h.top+1&&v.bottom>=h.bottom}")
   if width>=1200:
    await page.mouse.move(width-10,850)
    hero_hit_checks=[]
    for x,y in [(400,375),(100,300),(650,500),(400,700)]:
     await page.mouse.move(x,y);await page.wait_for_timeout(300)
     hero_hit_checks.append(await page.evaluate('([x,y])=>!document.elementFromPoint(x,y)?.closest(".department-content,#primary-menu .dropdown-submenu")&&getComputedStyle(document.querySelector(".department-content")).opacity==="0"',[x,y]))
    checks['heroDoesNotOpenHiddenMenus']=all(hero_hit_checks)
    nav=page.locator('#primary-menu > ul > li')
    rects=await nav.evaluate_all('items=>items.map(e=>{let r=e.getBoundingClientRect();return{x:r.x,right:r.right,width:r.width}})')
    checks['navigationFits']=all(a['right']<=z['x']+1 for a,z in zip(rects,rects[1:]))
    checks['headerControlsFit']=await page.evaluate('''() => {let nodes=[document.querySelector('.department-icon'),...document.querySelectorAll('#primary-menu > ul > li > a'),...document.querySelectorAll('#site-header .header-bottom .header-right-items > div > a')];let rs=nodes.map(e=>e.getBoundingClientRect());return rs.every(r=>r.x>=0&&r.right<=innerWidth)&&rs.every((r,i)=>!i||r.x>=rs[i-1].right-1)}''')
    checks['contactsFirst']=await page.locator('#topbar-menu a').first.inner_text()=='Контакты'
    checks['deliveryLink']=await page.locator('.rd-delivery-link').get_attribute('href')=='https://linaris.ru/dostavka-tovarov-ot-internet-magazina-linaris/'
    await page.locator('#primary-menu .zapis > a').hover()
    checks['bookingWhiteOnHover']=await page.locator('#primary-menu .zapis > a').evaluate("e=>getComputedStyle(e).color==='rgb(255, 255, 255)'")
    await nav.first.hover();await page.wait_for_timeout(350)
    checks['storesDropdown']=await nav.first.locator('ul').first.evaluate("e=>getComputedStyle(e).opacity!=='0'&&getComputedStyle(e).visibility!=='hidden'")
    await page.mouse.move(50,220)
    await page.locator('.department-icon').hover();await page.wait_for_timeout(350)
    checks['catalogDropdown']=await page.locator('.department-content').evaluate("e=>getComputedStyle(e).opacity!=='0'&&getComputedStyle(e).visibility!=='hidden'")
    panels=[]
    for item in await page.locator('#department-menu > ul > li:has(> .dropdown-submenu)').all():
     await item.locator('> a').hover();await item.locator('> .dropdown-submenu').evaluate("e=>Promise.all(e.getAnimations().map(a=>a.finished.catch(()=>{})))")
     panels.append(await item.locator('> .dropdown-submenu').evaluate("e=>{let r=e.getBoundingClientRect();return getComputedStyle(e).opacity==='1'&&getComputedStyle(e).display!=='none'&&r.width>0&&r.right<=innerWidth&&r.bottom<=innerHeight+1}"))
    checks['catalogPanelsFit']=all(panels) and len(panels)==6
    await page.evaluate("scrollTo({top:0,behavior:'instant'})")
    promo=page.locator('.rd-promotions .wplb_promo_box > div > a').first
    await promo.hover();await page.wait_for_timeout(550)
    checks['promoNavyHover']=await promo.evaluate("e=>getComputedStyle(e).backgroundColor==='rgba(3, 23, 37, 0.79)'")
    checks['promoTransparent']=await page.locator('.rd-promotions').evaluate("e=>getComputedStyle(e).backgroundColor==='rgba(8, 35, 52, 0.44)'")
    await page.mouse.move(50,220)
    await page.locator('.dropbtn').select_option('TiresByAuto');checks['tireModeByCar']=await page.locator('#TiresByAuto').is_visible()
    await page.locator('.dropbtn').select_option('TiresBySpec');checks['tireModeByParameters']=await page.locator('#TiresBySpec').is_visible()
    await page.locator('.rims_dropbtn').select_option('RimsBySpec');checks['rimModeByParameters']=await page.locator('#RimsBySpec').is_visible()
    await page.locator('.rims_dropbtn').select_option('RimsByAuto')
    await page.locator('.wplb_open_login_form').first.click();await page.wait_for_timeout(400)
    checks['loginOpens']=await page.locator('.wplb_login_in_modal').is_visible();await page.keyboard.press('Escape');await page.locator('.wplb_login_in_modal').wait_for(state='hidden',timeout=2500)
    checks['loginCloses']=not await page.locator('.wplb_login_in_modal').is_visible()
    await page.locator('form.form-search input[name="s"]').first.fill('шины')
    await page.locator('form.form-search input[name="s"]').first.press('Enter')
    checks['searchBoundaryNotice']=await page.locator('#offline-notice').is_visible();await page.locator('#offline-notice button').click()
   else:
    await page.locator('.mobile-menu-toggle').click();await page.wait_for_timeout(350)
    checks['mobileMenuOpens']=await page.locator('#mobile-menu-modal').is_visible()
    toggle=page.locator('#mobile-menu-modal .menu-item-has-children > a > .toggle-menu-children').first
    await toggle.click();await page.wait_for_timeout(450)
    checks['mobileSubmenuOpens']=await toggle.evaluate("e=>getComputedStyle(e.closest('li').querySelector('.sub-menu')).display!=='none'")
    await page.locator('#mobile-menu-modal .button-close').click();await page.locator('#mobile-menu-modal').wait_for(state='hidden',timeout=2500)
    checks['mobileMenuCloses']=not await page.locator('#mobile-menu-modal').is_visible()
   slider=page.locator('.rd-campaigns-desktop .swiper' if width>=1200 else '.rd-campaigns-mobile .swiper')
   await slider.scroll_into_view_if_needed();before=await slider.evaluate('e=>{e.swiper.autoplay.stop();return e.swiper.realIndex}')
   await slider.locator('.elementor-swiper-button-next').click();await page.wait_for_timeout(650)
   checks['sliderNext']=(await slider.evaluate('e=>e.swiper.realIndex'))!=before
   result={'viewport':width,'checks':checks,'errors':errors,'failed_resources':failed};results.append(result)
   await c.close()
  await b.close()
  (ROOT/'.clone-work/redesign-check/interactions.json').write_text(json.dumps(results,ensure_ascii=False,indent=2));print(json.dumps(results,ensure_ascii=False,indent=2))
  assert all(all(r['checks'].values()) and not r['errors'] and not r['failed_resources'] for r in results)
asyncio.run(main())
