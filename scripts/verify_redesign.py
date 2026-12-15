#!/usr/bin/env python3
"""Browser verification of the preserved homepage content and redesigned layout."""
import asyncio,json,sys,os
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1]
TARGET=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT/'.clone-work/redesign-stage'
OUT=ROOT/'.clone-work/redesign-check'
async def main():
 OUT.mkdir(parents=True,exist_ok=True)
 async with async_playwright() as p:
  executable=os.environ.get('CHROMIUM_PATH') or next((str(x) for x in (Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux64/chrome')),None)
  b=await p.chromium.launch(executable_path=executable,headless=True,args=['--no-sandbox'])
  reports=[]
  for width in [1440,1024,768,390,320]:
   c=await b.new_context(viewport={'width':width,'height':1000},offline=True)
   page=await c.new_page();page.set_default_timeout(7000);errors=[];failed=[];remote=[]
   page.on('pageerror',lambda e:errors.append(str(e)));page.on('requestfailed',lambda r:failed.append({'url':r.url,'error':r.failure}));page.on('request',lambda r:remote.append(r.url) if r.url.startswith('http') else None)
   await page.goto((TARGET/'index.html').as_uri());await page.wait_for_timeout(2400)
   video_before=await page.locator('.rd-hero video').evaluate_all('(items)=>items.map(v=>({time:v.currentTime,paused:v.paused,ready:v.readyState,src:v.currentSrc}))')
   await page.wait_for_timeout(500)
   video_after=await page.locator('.rd-hero video').evaluate_all('(items)=>items.map(v=>({time:v.currentTime,paused:v.paused,ready:v.readyState,src:v.currentSrc}))')
   height=await page.evaluate('document.documentElement.scrollHeight')
   for y in range(0,height+800,800):
    await page.evaluate('(y)=>scrollTo({top:y,behavior:"instant"})',y);await page.wait_for_timeout(80)
   if await page.locator('#cookie-notice-accept').is_visible():await page.locator('#cookie-notice-accept').click()
   await page.evaluate('''() => {document.querySelectorAll('.swiper').forEach(e=>{e.swiper?.autoplay?.stop();e.swiper?.slideToLoop(0,0)});document.querySelectorAll('video').forEach(v=>{v.pause();v.currentTime=1});scrollTo({top:0,behavior:'instant'});}''')
   await page.evaluate('''() => document.getAnimations().forEach(a=>{if(Number.isFinite(a.effect?.getTiming().iterations))a.finish()})''')
   await page.wait_for_timeout(800)
   await page.screenshot(path=str(OUT/f'design-{width}.png'),full_page=True)
   await page.screenshot(path=str(OUT/f'first-screen-{width}.png'))
   data=await page.evaluate('''() => ({height:document.documentElement.scrollHeight,width:document.documentElement.scrollWidth,robots:document.querySelector('meta[name=robots]').content,brokenImages:[...document.images].filter(e=>!e.complete||!e.naturalWidth).map(e=>e.src),sliders:[...document.querySelectorAll('.swiper')].every(e=>!!e.swiper),overflow:[...document.querySelectorAll('body *')].filter(e=>{let r=e.getBoundingClientRect();return r.width>0&&getComputedStyle(e).position!=='fixed'&&r.right>innerWidth+2&&r.left>=0&&getComputedStyle(e).visibility!=='hidden'&&getComputedStyle(e).display!=='none'&&!e.closest('.wplb-modal,.swiper,.rd-hero-selector,.department-content,.main-navigation,.elementor-location-popup')}).slice(0,15).map(e=>({tag:e.tagName,class:e.className,width:e.getBoundingClientRect().width,right:e.getBoundingClientRect().right})),sections:[...document.querySelectorAll('.elementor-46344 > .elementor-element')].map(e=>({id:e.dataset.id,y:e.getBoundingClientRect().y+scrollY,height:e.getBoundingClientRect().height}))})''')
   if width==1440:(OUT/'rendered.html').write_text(await page.content())
   metrics=await page.evaluate('''() => ({fonts:Object.fromEntries(Object.entries({hero:'.rd-hero-title h2',field:'.rd-filters form > select',mode:'.rd-filters .dropbtn',category:'.rd-category-card .elementor-widget-html',story:'.rd-story .elementor-post__title',date:'.rd-story .elementor-post__meta-data',footer:'#site-footer .widget_nav_menu a'}).map(([k,s])=>[k,getComputedStyle(document.querySelector(s)).fontSize])),icons:document.querySelectorAll('svg.rd-icon').length,iconFill:getComputedStyle(document.querySelector('.rd-category-card svg.rd-icon')).fill,headerBackground:getComputedStyle(document.querySelector('#site-header')).backgroundColor,news:document.querySelectorAll('#editorial-news article').length,articles:document.querySelectorAll('#editorial-articles article').length,covers:document.querySelectorAll('.rd-story-image img').length})''')
   data.update(viewport=width,errors=errors,failed=failed,remote=remote,videoBefore=video_before,videoAfter=video_after,metrics=metrics)
   reports.append(data);await c.close()
  await b.close()
  (OUT/'browser.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2));print(json.dumps(reports,ensure_ascii=False,indent=2))
asyncio.run(main())
