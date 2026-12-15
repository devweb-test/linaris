"""Revision 4 content blocks, using the existing catalog and native carousel."""
import json,shutil
from pathlib import Path
from bs4 import BeautifulSoup
try:
 from .redesign_icons import svg
except ImportError:
 from redesign_icons import svg

CATALOG=[
 ('tires','Шины для ваших задач',[
  ('Зимние шины','Зимние шины','catalog-winter','Для уверенной зимы'),
  ('Летние шины','Летние шины','catalog-summer','Для города и трассы'),
  ('Для грузовых авто','— Все грузовые шины','catalog-truck','Шины для работы'),
  ('Для сельхозтехники','— Сельхоз шины','catalog-agri','Для больших задач')]),
 ('parts','Диски, АКБ и автотовары',[
  ('Легковые диски','Легковые диски','catalog-wheels','Новый образ автомобиля'),
  ('Аккумуляторы','Аккумуляторы','catalog-battery','Энергия для старта'),
  ('Датчики давления','Датчики давления в шинах','catalog-pressure','Контроль в каждой поездке'),
  ('Автотовары','Автотовары','catalog-autogoods','Всё для ухода и сервиса')])]

ADVANTAGES=[
 ('Максимальный ассортимент','Шины, диски, аккумуляторы и товары для автомобиля в одном месте.','catalog'),
 ('Бесплатное консультирование','Поможем разобраться в характеристиках и выбрать подходящий вариант.','support'),
 ('Быстрая бесплатная доставка','По Нижнему Новгороду. Условия доставки — на сайте компании.','delivery'),
 ('Работаем с 1992 года','Опыт на нижегородском шинном рынке и внимание к каждому клиенту.','history'),
 ('Сеть шинных центров','Магазины в Нижнем Новгороде и городах области.','location'),
 ('Шиномонтаж в центрах','Можно подобрать товары и обслужить колёса в одном месте.','tire-service'),
 ('Собственная логистика','Транспортная компания и экспедиторская служба для отправки в регионы.','truck'),
 ('Интернет-магазин 24/7','Выбирайте и оформляйте заказ на основном сайте в удобное время.','clock')]

# The image-based source copy is now real text. Nine campaign topics are retained.
BANNERS=[
 {'id':'99d8ec1','image':'banner-winter','tag':'Специальное предложение · Nexen','title':'Скидка равна стоимости шиномонтажа','text':'При покупке комплекта шин Nexen.','fine':'Подробные условия предложения — на основном сайте.','cta':'Подобрать шины'},
 {'id':'91491d3','image':'banner-winter','tag':'Безусловная гарантия · Cordiant','title':'Любые дороги. Одна гарантия.','text':'Компенсация до 100% от стоимости шин.','fine':'Условия сервисной программы Cordiant — на основном сайте.','cta':'Выбрать Cordiant'},
 {'id':'9c18747','image':'banner-winter','tag':'Зимние шины · Gislaved','title':'Безусловная гарантия Gislaved','text':'Лучший шинный бренд года по версии «Коммерсантъ».*','fine':'*По исследованию 2026 года. Условия гарантии — на сайте производителя.','cta':'Выбрать Gislaved'},
 {'id':'17de506','image':'banner-manager','tag':'Карьера в Линарис','title':'Приглашаем менеджера по продажам','text':'От 70 до 200 тыс. ₽ · Высокая зарплата · Полный соцпакет.','fine':'+7 (920) 252-57-18','cta':'Смотреть вакансии','href':'https://linaris.ru/vakansii/'},
 {'id':'420b2a0','image':'banner-technician','tag':'Работа с обучением','title':'Автослесари и шиномонтажники','text':'От 70 до 200 тыс. ₽ · Высокая зарплата · Полный соцпакет.','fine':'+7 (920) 252-57-18','cta':'Смотреть вакансии','href':'https://linaris.ru/vakansii/'},
 {'id':'399b04b','image':'banner-winter','tag':'Обновление с выгодой','title':'Шинный трейд-ин','text':'Меняем старое на новое.','fine':'ул. Ларина, 19А · (831) 262-12-62','cta':'Узнать о трейд-ин'},
 {'id':'77e7e75','image':'banner-fleet','tag':'Для бизнеса','title':'Корпоративный автопарк под заботой','text':'Обслуживание грузового и легкового транспорта под ключ. ТО и ремонт с НДС, ЭДО и отчётами.','fine':'Дмитрий · +7 (987) 741-69-82','cta':'Обслуживание автопарков'},
 {'id':'32e7b73','mobile_id':'5e5919b','image':'banner-technician','tag':'Работа с обучением','title':'Грузовой шиномонтаж: приглашаем в команду','text':'От 80 до 250 тыс. ₽ · Высокая зарплата · Полный соцпакет.','fine':'Ларина, 19Г, к. 6 · Электровозная, 7А, к. 1 · +7 (920) 252-57-18','cta':'Смотреть вакансии','href':'https://linaris.ru/vakansii/'},
 {'id':'13b5680','mobile_id':'f1e6ef7','image':'banner-holiday','tag':'Новый год · 2026–2027','title':'График работы в праздники','text':'Работаем 4, 5, 6, 8, 9 и 10 января 2027. Выходные: 31 декабря, 1, 2, 3 и 7 января.','fine':'Ларина, 19Г, к. 6: 8:00–18:00 и 9:00–18:00 · Коминтерна, 47Б: 9:00–19:00. Уточняйте часы перед визитом.','cta':'Адреса и контакты','href':'https://linaris.ru/kontakty-i-kniga-zhalob/'}]

def apply_v4(soup,root,out):
 def tag(name,text=None,**attrs):
  node=soup.new_tag(name,attrs=attrs)
  if text is not None:node.string=text
  return node
 def icon(name):return BeautifulSoup(svg(name),'html.parser').svg
 def link(text,href,**attrs):return tag('a',text,href=href,target='_blank',rel='noopener',**attrs)
 def picture(key,alt):
  photo=tag('img',src='assets/generated/'+key+'.webp',alt=alt,width='1254',height='1254',loading='lazy',decoding='async')
  return photo
 soup.body['class'].append('rd-v4')
 department=soup.select_one('#department-menu')
 catalog=[]
 cursor=soup.select_one('.rd-promotions')
 for kind,title,items in CATALOG:
  section=tag('section',id='catalog-'+kind,**{'class':'rd-catalog rd-catalog-'+kind,'aria-labelledby':'catalog-title-'+kind})
  header=tag('div',**{'class':'rd-block-head'})
  words=tag('div')
  if kind!='parts':words.append(tag('p','Каталог',**{'class':'rd-eyebrow'}))
  words.append(tag('h2',title,id='catalog-title-'+kind));header.append(words)
  archive=link('Все товары','https://linaris.ru/shop/');archive.append(icon('arrow'));header.append(archive);section.append(header)
  grid=tag('div',**{'class':'rd-catalog-grid'})
  for title,menu_text,key,description in items:
   source=next(a for a in department.select('a[href]') if a.get_text(' ',strip=True)==menu_text)
   href=source['href'];assert href.startswith('https://linaris.ru/')
   card=link(None,href,**{'class':'rd-catalog-card'})
   caption=tag('div',**{'class':'rd-catalog-caption'});caption.append(tag('h3',title));caption.append(tag('span',description));card.append(caption)
   card.append(picture(key,title));arrow=tag('span',**{'class':'rd-catalog-arrow','aria-hidden':'true'});arrow.append(icon('arrow'));card.append(arrow)
   grid.append(card);catalog.append({'title':title,'href':href,'image':key+'.webp'})
  section.append(grid);cursor.insert_after(section);cursor=section
 # Give price badges and service titles explicit, shared positioning hooks.
 for card in soup.select('.rd-service-card'):
  headings=card.select('.elementor-widget-heading')
  headings[0]['class'].append('rd-service-price');headings[-1]['class'].append('rd-service-title')
 # Move the original advantages out of the questions block, preserving its widgets.
 questions=soup.select_one('.rd-benefits');questions['class'].append('rd-questions')
 benefits=tag('section',id='advantages',**{'class':'rd-advantages','aria-labelledby':'advantages-title'})
 original=soup.select_one('.rd-benefits-copy');original.extract()
 original['class']=[c for c in original['class'] if c!='rd-benefits-copy']+['rd-advantages-copy']
 original.select_one('h3')['id']='advantages-title'
 intro=tag('p','Линарис — рядом с вашим автомобилем',**{'class':'rd-eyebrow'});original.insert(0,intro)
 widget=original.select_one('.elementor-widget-text-editor .elementor-widget-container');widget.clear();widget['class'].append('rd-advantages-grid')
 for title,description,name in ADVANTAGES:
  card=tag('article',**{'class':'rd-advantage'})
  badge=tag('span',**{'class':'rd-advantage-icon'});badge.append(icon(name));card.append(badge)
  card.append(tag('h4',title));card.append(tag('p',description));widget.append(card)
 benefits.append(original)
 note=tag('p',**{'class':'rd-advantages-note'});note.append('Больше о компании: ');note.append(link('история и шинные центры','https://linaris.ru/o-kompanii/'));benefits.append(note)
 questions.insert_before(benefits)
 contact=soup.select_one('.rd-benefits-contact')
 contact.select_one('.elementor-button')['data-offline-chat']=''
 contact.select_one('h3')['id']='questions-title'
 label=tag('p','Поможем с выбором',**{'class':'rd-eyebrow'});contact.insert(0,label)
 help_text=tag('p','Расскажите о вашем автомобиле — подберём шины, диски и подходящий сервис.',**{'class':'rd-questions-intro'});contact.select_one('.elementor-widget-heading').insert_after(help_text)
 phones=contact.select_one('.elementor-widget-text-editor .elementor-widget-container');phone_text=phones.get_text(' ',strip=True).split('|');assert len(phone_text)==2
 phones.clear();phones['class'].append('rd-questions-phones')
 for i,(text,number,label_text) in enumerate(zip(phone_text,['+78312621262','+78312621176'],['Розница','Для бизнеса'])):
  if i:phones.append(tag('span','|',**{'class':'rd-phone-separator','aria-hidden':'true'}))
  a=tag('a',href='tel:'+number);a.append(tag('small',label_text));a.append(text.strip());phones.append(a)
 # Retain both native sliders and all nine campaign topics, replace raster copy.
 banner_link_changes=[]
 for group in soup.select('.rd-campaigns'):
  mobile='rd-campaigns-mobile' in group.get('class',[])
  for data in BANNERS:
   ident=data.get('mobile_id',data['id']) if mobile else data['id']
   slide=group.select_one('.elementor-repeater-item-'+ident);assert slide,ident
   slide['class'].append('rd-banner');slide['data-campaign']=data['id']
   bg=slide.select_one('.swiper-slide-bg');bg['aria-label']=data['title']
   bg['style']="background-image:url('assets/generated/"+data['image']+".webp')!important"
   inner=slide.select_one('.swiper-slide-inner')
   if data.get('href'):
    if inner.name=='a':
     if inner.get('href')!=data['href']:banner_link_changes.append({'from':inner.get('href'),'to':data['href']})
     inner['href']=data['href']
    else:inner.name='a';inner['href']=data['href']
    inner['target']='_blank';inner['rel']='noopener'
   contents=inner.select_one('.swiper-slide-contents');contents.clear();contents['class'].append('rd-banner-copy')
   contents.append(tag('p',data['tag'],**{'class':'rd-banner-tag'}));contents.append(tag('h2',data['title']));contents.append(tag('p',data['text'],**{'class':'rd-banner-description'}));contents.append(tag('p',data['fine'],**{'class':'rd-banner-fine'}))
   action=tag('span',data['cta'],**{'class':'rd-banner-cta'});action.append(icon('arrow'));contents.append(action)
   inner['aria-label']=data['title']
  for control in group.select('.elementor-swiper-button'):
   control['aria-label']='Предыдущий баннер' if 'elementor-swiper-button-prev' in control['class'] else 'Следующий баннер'
 shutil.copytree(root/'source/redesign-generated',out/'assets/generated')
 style=tag('link',rel='stylesheet',href='redesign-v4.css');soup.head.append(style)
 shutil.copy2(root/'scripts/redesign-v4.css',out/'redesign-v4.css')
 return {'catalog':catalog,'advantages':len(ADVANTAGES),'advantage_source':'https://linaris.ru/o-kompanii/','campaigns':len(BANNERS),'corrected_banner_links':banner_link_changes,'generated_images':13}
