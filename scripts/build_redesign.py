#!/usr/bin/env python3
"""Create a standalone redesign while preserving every original content element."""
import json,shutil,re
from collections import Counter
from pathlib import Path
from bs4 import BeautifulSoup
try:
 from .redesign_icons import svg,SELECTORS,PATHS
 from .redesign_sections import apply_v4
 from .redesign_v5 import apply_v5
 from .redesign_v6 import apply_v6
 from .redesign_v7 import apply_v7
 from .redesign_logos import apply_company_logos
except ImportError:
 from redesign_icons import svg,SELECTORS,PATHS
 from redesign_sections import apply_v4
 from redesign_v5 import apply_v5
 from redesign_v6 import apply_v6
 from redesign_v7 import apply_v7
 from redesign_logos import apply_company_logos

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
  'text_tokens':Counter(re.findall(r'\S+',' '.join(str(x).strip() for x in soup.find_all(string=True) if x.parent.name not in ['script','style','title'] and str(x).strip()))),
  'links':Counter(x.get('href','') for x in soup.select('a')),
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
 shutil.copy2(ROOT/'scripts/offline-runtime.js',OUT/'offline-runtime.js')
 soup=BeautifulSoup((SOURCE/'index.html').read_text(),'html.parser');before=inventory(soup)
 soup.body['class']=soup.body.get('class',[])+['redesign','rd-v2','rd-v3']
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
 # An accent changes the hierarchy without changing the existing headline text.
 heading=soup.select_one('.rd-hero-title h2 a') or soup.select_one('.rd-hero-title h2')
 text=heading.get_text()
 if text.endswith('Nexen'):
  heading.clear();heading.append(text[:-5]);accent=soup.new_tag('span',attrs={'class':'rd-hero-accent'});accent.string='Nexen';heading.append(accent)
 replaced=0
 for selector,name in SELECTORS.items():
  for old in list(soup.select(selector)):
   classes=' '.join(old.get('class',[]));new=BeautifulSoup(svg(name,classes),'html.parser').svg
   old.replace_with(new);replaced+=1
 # Keep the source decorative image in the archive and use a clearer action icon.
 booking=soup.select_one('.tire_fitting a')
 if booking:
  for image in booking.select('img'):image['class']=image.get('class',[])+['rd-legacy-icon-image']
  booking.append(BeautifulSoup(svg('tire-service'),'html.parser').svg)
 for booking in soup.select('#primary-menu .zapis > a'):
  booking.insert(0,BeautifulSoup(svg('tire-service'),'html.parser').svg)
 # Keep the existing utility links, put contacts first and make delivery clickable.
 utility=soup.select_one('#topbar-menu > ul')
 contact=next(a for a in utility.select('a') if a.get_text(strip=True)=='Контакты')
 item=contact.parent.extract();utility.insert(0,item)
 contact.insert(0,BeautifulSoup(svg('location'),'html.parser').svg)
 delivery=soup.select_one('#topbar .merchant-topbar__text.text_1')
 delivery_link=soup.new_tag('a',href='https://linaris.ru/dostavka-tovarov-ot-internet-magazina-linaris/',target='_blank',rel='noopener',attrs={'class':'rd-delivery-link'})
 delivery.wrap(delivery_link)
 delivery.select_one('svg').replace_with(BeautifulSoup(svg('delivery'),'html.parser').svg)
 # Add clear category pictograms without changing the existing hover panels.
 for item,name in zip(soup.select('#department-menu > ul > li'),['tire','wheel','truck','tractor','battery','pressure','tools']):
  item.select_one('a').insert(0,BeautifulSoup(svg(name),'html.parser').svg)
 go=soup.select_one('.lq-cta__go')
 cta=soup.select_one('.lq-cta')
 cta['style']=cta.get('style','')+";--rd-cta-photo:url('assets/687c9cbcb1255ce63016.png')"
 if go:
  # The source already contains an SVG arrow. Replace it instead of appending two.
  for old in go.select('svg'):old.decompose()
  for node in list(go.find_all(string=True,recursive=False)):
   legacy=soup.new_tag('span',attrs={'class':'rd-legacy-icon-text','aria-hidden':'true'});legacy.string=str(node);node.replace_with(legacy)
  go.append(BeautifulSoup(svg('arrow'),'html.parser').svg)
 icon_data=soup.new_tag('script',id='redesign-icon-data',type='application/json')
 icon_data.string=json.dumps({'icons':{name:svg(name) for name in PATHS},'selectors':SELECTORS},ensure_ascii=False)
 soup.body.append(icon_data)
 style=soup.new_tag('link',rel='stylesheet',href='redesign.css');soup.head.append(style)
 style=soup.new_tag('link',rel='stylesheet',href='redesign-v2.css');soup.head.append(style)
 style=soup.new_tag('link',rel='stylesheet',href='redesign-v3.css');soup.head.append(style)
 fonts=soup.new_tag('link',rel='stylesheet',href='assets/fonts/manrope.css');soup.head.append(fonts)
 script=soup.new_tag('script',src='redesign.js');soup.body.append(script)
 # News and articles are already separate source widgets; give each its own section.
 editorial=json.loads((ROOT/'source/editorial-media.json').read_text())
 by_url={item['url']:item for item in editorial}
 for ident,kind,title,link_text in [('27f9479','news','Новости','Все новости'),('5b588e9','articles','Статьи','Все статьи')]:
  group=soup.select_one(f'[data-id="{ident}"]');group.name='section'
  group['class']+=['rd-editorial-group','rd-editorial-'+kind]
  group['id']='editorial-'+kind;group['aria-labelledby']='editorial-title-'+kind
  head=soup.new_tag('div',attrs={'class':'rd-editorial-head'})
  title_node=soup.new_tag('h2',id='editorial-title-'+kind);title_node.string=title;head.append(title_node)
  archive=soup.new_tag('a',href='https://linaris.ru/category/'+('stati' if kind=='articles' else 'novosti')+'/',target='_blank',rel='noopener')
  archive.append(link_text);archive.append(BeautifulSoup(svg('arrow'),'html.parser').svg);head.append(archive);group.insert(0,head)
  for post in group.select('.elementor-post'):
   post['class'].append('rd-story');anchor=post.select_one('.elementor-post__title a');item=by_url[anchor['href']]
   assert item['category']==kind
   photo_link=soup.new_tag('a',href=item['url'],target='_blank',rel='noopener',attrs={'class':'rd-story-image','aria-label':item['title']})
   image=soup.new_tag('img',src='assets/'+item['image_file'],alt=item['title'],width='800',height='500',decoding='async')
   if item.get('fit')=='contain':image['class']=['rd-cover-contain']
   photo_link.append(image);post.insert(0,photo_link)
   shutil.copy2(ROOT/'source/redesign-media'/item['image_file'],OUT/'assets'/item['image_file'])
 additions=apply_v4(soup,ROOT,OUT)
 refinements=apply_v5(soup,ROOT,SOURCE,OUT)
 latest=apply_v6(soup,ROOT,OUT)
 compact=apply_v7(soup,ROOT,OUT)
 company_logos=apply_company_logos(soup,ROOT,OUT)
 soup.head.append(soup.new_tag('link',rel='stylesheet',href='redesign-v11.css'))
 shutil.copy2(ROOT/'scripts/redesign-v11.css',OUT/'redesign-v11.css')
 soup.body['class'].append('rd-v12')
 soup.head.append(soup.new_tag('link',rel='stylesheet',href='redesign-v12.css'))
 shutil.copy2(ROOT/'scripts/redesign-v12.css',OUT/'redesign-v12.css')
 soup.body['class'].append('rd-v13')
 soup.head.append(soup.new_tag('link',rel='stylesheet',href='redesign-v13.css'))
 shutil.copy2(ROOT/'scripts/redesign-v13.css',OUT/'redesign-v13.css')
 for chip in soup.select('.rd-store-tags > span'):
  name={'Магазин':'location','Шиномонтаж':'tire-service','Автосервис':'tools'}[chip.get_text(strip=True)]
  chip.insert(0,BeautifulSoup(svg(name),'html.parser').svg)
 for link in soup.select('.rd-store-links a'):
  link.append(BeautifulSoup(svg('arrow' if link.get_text(strip=True)=='О центре' else 'location'),'html.parser').svg)
 arrow_links=[]
 for link in soup.select('a'):
  arrow=link.select_one('svg[data-rd-icon="arrow"]')
  if arrow and link.get_text(strip=True) and not {'rd-catalog-card','lq-cta'}.intersection(link.get('class',[])):
   link['class']=link.get('class',[])+['rd-arrow-link']
   arrow['class']=arrow.get('class',[])+['rd-link-arrow']
   arrow_links.append(link.get_text(' ',strip=True))
 additions['generated_images']=8
 manifest=json.loads((OUT/'manifest.json').read_text());manifest['editorial']=editorial;manifest['redesign_v4']=additions
 manifest['redesign_v5']=refinements
 manifest['redesign_v6']=latest
 manifest['redesign_v7']=compact
 manifest['redesign_company_logos']=company_logos
 manifest['redesign_v13']={'card_hover_borders':'neutral, same as idle','store_palette':'light neutral surfaces, navy text and orange selected filter','arrow_links':arrow_links}
 manifest['redesign_fonts']={'family':'Manrope','weight_range':'200 800','source':json.loads((ROOT/'source/redesign-fonts/source.json').read_text())}
 for item in editorial:manifest['assets'][item['image_url']]='assets/'+item['image_file']
 (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
 after=inventory(soup)
 for key in before:
  expected=before[key].copy()
  if key=='text_tokens':
   expected['—']-=3 # Three list bullets become illustrated cards.
   expected['-']-=latest['removed_list_dashes']
   for token in ['Читать','всё','→','ООО','"Линарис"']:expected[token]-=1
   expected['ООО']-=1;expected['Линарис']-=1 # Repeated company label in the legal footer.
   for token,count in latest['replaced_text_tokens'].items():expected[token]-=count
   expected['акб']-=1 # Header abbreviation is now uppercase.
  if key=='links':
   for change in additions['corrected_banner_links']:expected[change['from']]-=1
   expected['']-=5 # Removed archive control and four now-linked service titles.
  if key=='widgets':expected[('11f0676','heading.default')]-=1
  if key=='images':
   for (src,alt),count in list(expected.items()):
    if src in company_logos['source_to_vector']:
     del expected[(src,alt)]
     expected[(company_logos['source_to_vector'][src],alt)]+=count
  assert not (expected-after[key]),f'A source content element was lost: {key}: {expected-after[key]}'
 (OUT/'index.html').write_text(str(soup))
 shutil.copy2(ROOT/'scripts/redesign.css',OUT/'redesign.css')
 shutil.copy2(ROOT/'scripts/redesign.js',OUT/'redesign.js')
 shutil.copy2(ROOT/'scripts/redesign-v2.css',OUT/'redesign-v2.css')
 shutil.copy2(ROOT/'scripts/redesign-v3.css',OUT/'redesign-v3.css')
 shutil.copytree(ROOT/'source/redesign-fonts',OUT/'assets/fonts')
 (OUT/'README.md').write_text('''# Вариант нового дизайна главной Линарис

Откройте index.html напрямую. Содержание, изображения, формы, поля выбора,
виджеты и 14 исходных секций сохранены. Исходное фоновое видео и Manrope локальны.

Версия 13: оранжевая рамка карточек при наведении заменена исходной
нейтральной границей. Сохранены тени, плавность и смещение карточек.
Шинные центры оформлены в общей палитре: светлые заливки, тёмно-синие подписи,
оранжевый активный фильтр, иконки услуг и аккуратные кнопки ссылок.
Панель контактов выровнена по высоте карты, полоса прокрутки нейтральная.
Адреса, телефоны, часы и логика карты сохранены.
Ссылки на разделы используют плавное смещение стрелки на 5 px при наведении;
при включённом уменьшении движения смещение отключено.

Убрана заливка строк каталога, включая наведение, и подложка
иконок аккаунта, избранного и корзины. Белая панель меню, изменение цвета
ссылок и работа раскрывающихся списков сохранены.
Все три платёжных знака используются в SVG: Mastercard — исходный SVG,
Visa и Мир — контуры из официальных векторных материалов. Предыдущие PNG
сохранены рядом, происхождение и контрольные суммы — assets/payments/sources.json.

Логотипы «Линарис» в шапке (включая мобильную) и футере
переведены в SVG с векторными контурами. Сохранены исходные цвета, пропорции,
прозрачный фон и размеры на странице. Источники — assets/company/sources.json.
Надпись «Каталог» над «Диски, АКБ и автотовары» удалена.
Основной фон страницы белый; карточки отделены светлыми заливками и мягкими
тенями. Светлый футер использует нейтральные оттенки в общей палитре сайта.
У поля поиска центров убрана внутренняя обводка при фокусе.

График магазинов выровнен в две колонки — дни и часы. Диапазон
«сб — вс» сохраняется в одной строке; исходные часы и выходные сохранены.
Логотипы Mastercard, Visa и Мир размещены на одинаковых светлых плашках.
Источники и контрольные суммы —
assets/payments/sources.json. Скрытые меню не реагируют на наведение в первом
экране; наведение на кнопку каталога и пункты меню сохраняется.
Шинные центры перенесены сразу после подбора. Тёплые светлые фоны,
тёмно-синяя типографика и оранжевые акценты соответствуют остальному сайту.
«Партнерам» находится под ссылками «О компании» в той же колонке.
Сохранён компактный первый экран; подбор располагается серединой на границе
видеофона. Заголовок, телефоны, кнопка и акции уменьшены без потери содержания.
Выравнивание сохраняется при переключении режима подбора и изменении ширины.
В футере: «О компании», «Партнерам», «Каталог», «Покупателям»; в каталоге шесть
ссылок на основные категории. Отступы значка и надписи «Шины, диски и АКБ»
выровнены. Переходы плавные, настройка уменьшения движения поддерживается.

Сохранены поиск 50 px / 14 px, компактные выпадающие меню без прокрутки,
заметная ссылка «Акции», светлый футер с логотипом и оригинальными знаками оплаты.
Сразу после подбора расположены шинные центры, далее — плитки каталога
и исходные баннеры.
Изображения баннеров заполняют ширину без пустых полей и обрезки;
пропорции сохраняются, исходные файлы не пережимаются.
Меню выровнено и дополнено изображениями, карточки услуг ведут на страницы
основного сайта. Удалены «Читать всё», тире списков и название ООО в футере.
Добавлены иконки стрелок, запись закреплена слева, кнопка «Наверх» — справа.
Автомобиль в блоке вопросов обновлён встроенным image_gen; прозрачная
3D-иллюстрация и полный промпт находятся в assets/generated.

Сохранены два блока каталога, восемь иллюстраций товаров, отдельные новости
и статьи с обложками, восемь преимуществ и блок «Остались вопросы?».

Девять магазинов доступны в поиске и фильтре автосервиса. Контакты, телефоны
и график работают офлайн. Для карты требуется интернет; без него показывается
блок той же высоты. Карта повторно загружается при восстановлении соединения
или по кнопке. Библиотека Leaflet сохранена локально, тайлы OpenStreetMap
загружаются только для просматриваемой карты и не входят в архив.

Меню, слайдеры, локальные окна и фильтры продолжают работать. Каталог,
авторизация, чат и отправка данных требуют основного сайта; в этой копии данные
форм не отправляются. Все HTML-страницы содержат noindex, nofollow.
''')
 report={'all_content_preserved':True,'sections':14,'counts':{key:sum(value.values()) for key,value in before.items()},'video':'assets/1de27507fc306653a8f1.mp4','mobile_video':True,'icons_replaced':replaced+12,'design_version':5,'font':'Manrope','font_weights':'200–800','news':3,'articles':3,'editorial_images':len(editorial),'new_blocks':additions,'refinements':refinements,'reformatted_list_bullets':3}
 report.update(design_version=13,latest=latest,compact_layout=compact,company_logos=company_logos,arrow_links=arrow_links,all_content_preserved_except_requested_removals=True)
 (ROOT/'.clone-work/redesign-inventory.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
 print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
