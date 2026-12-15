#!/usr/bin/env python3
"""Create a standalone redesign while preserving every original content element."""
import json,shutil
from collections import Counter
from pathlib import Path
from bs4 import BeautifulSoup

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'offline' if (ROOT/'offline/index.html').exists() else ROOT
OUT=ROOT/'.clone-work/redesign-stage'
SECTIONS={
 '1747c90':'rd-hero','085f9c2':'rd-filters','0031786':'rd-categories',
 '75d8081':'rd-campaigns rd-campaigns-desktop','7c19700':'rd-campaigns rd-campaigns-mobile',
 '8f6ce75':'rd-service-heading','cac37fd':'rd-services','232cc24':'rd-extra-services',
 'dc2a484':'rd-all-services','534e038':'rd-news-heading','3578e1f':'rd-news',
 '5354f10':'rd-benefits','6fa5c60':'rd-bottom-decoration','a6ab98d':'rd-bottom-space',
 '9e52c94':'rd-hero-copy','81b02a7':'rd-hero-title','baa4b26':'rd-hero-phones',
 '1843880':'rd-hero-selector','9f50fda':'rd-hero-art','8ad6291':'rd-tire-filter',
 '77ace1d':'rd-wheel-image','15fc4f8':'rd-rim-filter','2fae9fc':'rd-benefits-copy',
 'f67c3f1':'rd-benefits-image','da8b420':'rd-benefits-contact'
}

def inventory(soup):
 return {
  'visible_text_nodes':Counter(str(x).strip() for x in soup.find_all(string=True) if x.parent.name not in ['script','style','title'] and str(x).strip()),
  'links':Counter((x.get('href',''),x.get_text(' ',strip=True)) for x in soup.select('a')),
  'forms':Counter((x.get('id',''),x.get('name',''),x.get('action','')) for x in soup.select('form')),
  'select_options':Counter((x.get('value',''),x.get_text(' ',strip=True)) for x in soup.select('option')),
  'widgets':Counter((x.get('data-id'),x.get('data-widget_type')) for x in soup.select('[data-widget_type]')),
  'images':Counter((x.get('src'),x.get('alt','')) for x in soup.select('img')),
 }

def main():
 if OUT.exists():shutil.rmtree(OUT)
 OUT.mkdir(parents=True)
 for name in ['assets','wp-content']:shutil.copytree(SOURCE/name,OUT/name)
 for name in ['index.html','404.html','offline-guard.js','offline-runtime.js','manifest.json','robots.txt','.nojekyll']:
  shutil.copy2(SOURCE/name,OUT/name)
 soup=BeautifulSoup((SOURCE/'index.html').read_text(),'html.parser');before=inventory(soup)
 soup.body['class']=soup.body.get('class',[])+['redesign']
 for ident,classes in SECTIONS.items():
  node=soup.select_one(f'[data-id="{ident}"]');assert node is not None,ident
  node['class']=node.get('class',[])+classes.split()
 for node in soup.select('.rd-services > .e-con-inner > .e-con'):node['class'].append('rd-service-card')
 for node in soup.select('.rd-categories > .e-con-inner > .e-con'):node['class'].append('rd-category-card')
 for node in soup.select('.rd-extra-services > .e-con-inner > .e-con'):node['class'].append('rd-extra-card')
 # The existing promotions become a hero card on desktop and a strip on mobile.
 promo=soup.select_one('#site-header .header-bottom .header-right-items > .header-custom-text')
 assert promo and promo.select_one('.wplb_promo_box')
 promo['class'].append('rd-promotions');promo.extract()
 soup.select_one('.rd-campaigns-desktop').insert_before(promo)
 hero=soup.select_one('.rd-hero');settings=json.loads(hero['data-settings'])
 settings['background_play_on_mobile']='yes';hero['data-settings']=json.dumps(settings,ensure_ascii=False,separators=(',',':'))
 assert settings['background_video_link']=='assets/1de27507fc306653a8f1.mp4'
 # Put the original illustration into the original empty central filter column.
 art=soup.select_one('.rd-hero-art');art.extract();soup.select_one('.rd-wheel-image').append(art)
 background=hero.select_one('.elementor-background-video-container')
 if background:
  background['class']=[c for c in background.get('class',[]) if c!='elementor-hidden-mobile']
  background.extract();hero.insert(0,background)
 style=soup.new_tag('link',rel='stylesheet',href='redesign.css');soup.head.append(style)
 script=soup.new_tag('script',src='redesign.js');soup.body.append(script)
 assert before==inventory(soup),'A source content element was lost'
 (OUT/'index.html').write_text(str(soup))
 shutil.copy2(ROOT/'scripts/redesign.css',OUT/'redesign.css')
 shutil.copy2(ROOT/'scripts/redesign.js',OUT/'redesign.js')
 (OUT/'README.md').write_text('''# Вариант нового дизайна главной Линарис

Откройте `index.html` напрямую. Сохранены все тексты, ссылки, изображения, формы,
поля выбора, виджеты и 14 исходных секций. Исходное фоновое видео сохранено,
включено также на мобильных устройствах. Акции перенесены из шапки в первый экран.

Новый внешний вид: графитовый и фирменный оранжевый, крупная типографика,
светлые блоки подбора, карточки услуг и новостей, тёмный подвал.
Меню, слайдеры и локальные окна продолжают работать. Серверные ограничения
сохранённой копии остаются: каталог, авторизация и отправка данных требуют
оригинального сайта. Все HTML-страницы содержат `noindex, nofollow`.
''')
 report={'all_content_preserved':True,'sections':14,'counts':{key:sum(value.values()) for key,value in before.items()},'video':'assets/1de27507fc306653a8f1.mp4','mobile_video':True}
 (ROOT/'.clone-work/redesign-inventory.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
 print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
