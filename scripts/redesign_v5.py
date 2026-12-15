"""Compact header, original campaign art, light footer and the store finder."""
import json,re,shutil
from bs4 import BeautifulSoup
try:
 from .redesign_icons import svg
except ImportError:
 from redesign_icons import svg

def apply_v5(soup,root,source,out):
 def tag(name,text=None,**attrs):
  n=soup.new_tag(name,attrs=attrs)
  if text is not None:n.string=text
  return n
 def icon(name):return BeautifulSoup(svg(name),'html.parser').svg
 def link(text,href,**attrs):return tag('a',text,href=href,target='_blank',rel='noopener',**attrs)
 soup.body['class'].append('rd-v5')
 # Existing images and their mobile counterparts remain the only campaign art.
 original=BeautifulSoup((source/'index.html').read_text(),'html.parser')
 banner_meta=json.loads((root/'source/redesign-banner-originals.json').read_text());original_meta=banner_meta['assets']
 cursor=soup.select_one('.rd-filters');banners=[]
 for group in soup.select('.rd-campaigns'):
  ident=group['data-id'];old=original.select_one('[data-id="'+ident+'"]')
  for slide in group.select('.swiper-slide'):
   key=next(c for c in slide['class'] if c.startswith('elementor-repeater-item-'))
   source_slide=old.select_one('.'+key);bg=slide.select_one('.swiper-slide-bg')
   bg['aria-label']=source_slide.select_one('.swiper-slide-bg').get('aria-label','Баннер Линарис')
   bg.attrs.pop('style',None)
   contents=slide.select_one('.swiper-slide-contents');contents.clear()
   slide['class'].append('rd-original-banner')
   path=banner_meta['slides'][ident][key]
   # A regular image preserves the native artwork ratio instead of cover-cropping.
   width,height=original_meta[path]['width'],original_meta[path]['height']
   image=tag('img',src=path,alt=slide.select_one('.swiper-slide-inner').get('aria-label',bg['aria-label']),width=str(width),height=str(height),decoding='async',**{'class':'rd-original-banner-image'})
   bg['style']='background-image:none!important';bg.append(image)
   banners.append({'group':ident,'slide':key,'file':path,'width':width,'height':height})
  group.extract();cursor.insert_after(group);cursor=group
 # Remove unused generated campaign photos from the delivered page package.
 for path in (out/'assets/generated').glob('banner-*.webp'):path.unlink()
 prompts=json.loads((out/'assets/generated/prompts.json').read_text());prompts['assets']=[x for x in prompts['assets'] if x['key'].startswith('catalog-')]
 (out/'assets/generated/prompts.json').write_text(json.dumps(prompts,ensure_ascii=False,indent=2))
 # A highlighted utility link occupies the space to the left of contacts.
 promo=link('Акции','https://linaris.ru/promotions/',**{'class':'rd-topbar-promotion'})
 promo.insert(0,icon('offer'));soup.select_one('#topbar .topbar-right-items').insert(0,promo)
 # Use the original tire illustration as a small corner detail in the compact menu.
 for item in soup.select('#department-menu .car_tires,#department-menu .this_is_rims'):
  panel=item.select_one('.dropdown-submenu')
  image=tag('img',src='assets/687c9cbcb1255ce63016.png',alt='',width='600',height='600',**{'class':'rd-menu-corner','aria-hidden':'true'})
  panel.insert(0,image)
 # Make long store links wrap at the phone number, without changing their text.
 for a in soup.select('#primary-menu > ul > li:first-child > ul > li > a'):
  text=a.get_text(' ',strip=True);parts=re.split(r'(\+7.*)',text,maxsplit=1)
  if len(parts)>1:
   a.clear();a.append(tag('span',parts[0].strip(),**{'class':'rd-menu-address'}));a.append(' ');a.append(tag('span',parts[1],**{'class':'rd-menu-phone'}))
 footer=soup.select_one('#site-footer #block-4')
 logo=tag('a',href='index.html',**{'class':'rd-footer-logo','aria-label':'Линарис — главная'})
 logo.append(tag('img',src='assets/9009bf45b83822974961.png',alt='Линарис',width='422',height='100'));footer.insert(0,logo)
 old_payment=footer.select_one('img:not(.rd-footer-logo img)');old_payment['class']=old_payment.get('class',[])+['rd-payment-legacy'];old_payment['aria-hidden']='true'
 payments=tag('div',**{'class':'rd-payments','aria-label':'Принимаем Mastercard, Visa и Мир'})
 marks=json.loads((root/'source/redesign-payment-logos/sources.json').read_text())['assets']
 for mark in marks:
  badge=tag('span',**{'class':'rd-payment','data-payment-brand':mark['key']})
  badge.append(tag('img',src='assets/payments/'+mark['file'],alt=mark['name'],width=str(round(mark['width'])),height=str(round(mark['height'])),decoding='async'));payments.append(badge)
 shutil.copytree(root/'source/redesign-payment-logos',out/'assets/payments')
 old_payment.insert_after(payments)
 # Store facts are fetched separately, so normal builds do not need a connection.
 data=json.loads((root/'source/redesign-stores.json').read_text());stores=data['stores']
 section=tag('section',id='stores',**{'class':'rd-stores','aria-labelledby':'stores-title'})
 head=tag('div',**{'class':'rd-block-head'})
 title=tag('div');title.append(tag('p','Магазины и сервис',**{'class':'rd-eyebrow'}));title.append(tag('h2','Шинные центры Линарис',id='stores-title'));head.append(title)
 archive=link('Все магазины',stores[0]['url']);archive.append(icon('arrow'));head.append(archive);section.append(head)
 layout=tag('div',**{'class':'rd-stores-layout'})
 side=tag('div',**{'class':'rd-stores-sidebar'})
 label=tag('label',**{'class':'rd-store-search'});label.append(icon('search'));label.append(tag('input',type='search',placeholder='Найти адрес или город',**{'aria-label':'Найти магазин по адресу или городу','autocomplete':'off'}));side.append(label)
 filters=tag('div',**{'class':'rd-store-filters','role':'group','aria-label':'Услуги центра'})
 for value,text in [('all','Все центры'),('auto','С автосервисом')]:filters.append(tag('button',text,type='button',**{'data-store-filter':value,'aria-pressed':str(value=='all').lower()}))
 side.append(filters);side.append(tag('p',str(len(stores))+' центров',**{'class':'rd-store-count','role':'status','aria-live':'polite'}))
 listing=tag('div',**{'class':'rd-store-list','aria-label':'Адреса шинных центров'})
 for record in stores:
  details=tag('details',**{'class':'rd-store','data-store-id':record['id']})
  summary=tag('summary');summary.append(tag('span',record['id'],**{'class':'rd-store-number'}));summary.append(tag('span',record['address'],**{'class':'rd-store-address'}));summary.append(icon('chevron'));details.append(summary)
  body=tag('div',**{'class':'rd-store-body'})
  for phone in record['phones']:body.append(tag('a',phone,href='tel:'+re.sub(r'[^+\d]','',phone),**{'class':'rd-store-phone'}))
  hours=tag('p',**{'class':'rd-store-hours'})
  source_hours=record['hours'].removeprefix('Магазин: ')
  day=r'(?:пн|вт|ср|чт|пт|сб|вс)';label=rf'{day}(?:\s*[—–-]\s*{day})?'
  periods=re.findall(rf'({label}):\s*(.*?)(?=\s+{label}:|$)',source_hours)
  assert ' '.join(f'{days}: {time}' for days,time in periods)==source_hours,source_hours
  for days,time in periods:
   row=tag('span',**{'class':'rd-store-hours-row'})
   row.append(tag('span',days+':',**{'class':'rd-store-days'}));row.append(' ')
   row.append(tag('span',time,**{'class':'rd-store-time'}));hours.append(row)
  body.append(hours)
  chips=tag('div',**{'class':'rd-store-tags'})
  for text in ['Магазин','Шиномонтаж']+(['Автосервис'] if record['auto_service'] else []):chips.append(tag('span',text))
  body.append(chips)
  links=tag('div',**{'class':'rd-store-links'});links.append(link('О центре',record['url']));links.append(link('Маршрут',record['map_url']));body.append(links)
  details.append(body);listing.append(details)
 side.append(listing)
 empty=tag('div',**{'class':'rd-store-empty','hidden':''});empty.append(tag('p','По этому запросу центры не найдены.'));empty.append(tag('button','Сбросить поиск',type='button'));side.append(empty)
 layout.append(side)
 shell=tag('div',**{'class':'rd-store-map-shell'})
 map_node=tag('div',id='store-map',**{'class':'rd-store-map','aria-label':'Карта шинных центров','inert':''});shell.append(map_node)
 fallback=tag('div',**{'class':'rd-map-fallback','role':'status'});fallback.append(icon('location'));fallback.append(tag('h3','Рядом с вашим автомобилем'));fallback.append(tag('p','Карта загружается при подключении к интернету. Адреса и телефоны доступны в списке.'));fallback.append(tag('button','Загрузить карту',type='button',**{'class':'rd-map-retry'}));fallback.append(link('Открыть адреса на сайте',stores[0]['url']));shell.append(fallback)
 layout.append(shell);section.append(layout);soup.select_one('.rd-advantages').insert_before(section)
 config=tag('script',id='redesign-store-data',type='application/json');config.string=json.dumps(data,ensure_ascii=False);soup.body.append(config)
 for name in ['leaflet.css']:
  soup.head.append(tag('link',rel='stylesheet',href='assets/leaflet/'+name))
 for name in ['leaflet.js']:
  soup.body.append(tag('script',src='assets/leaflet/'+name))
 soup.head.append(tag('link',rel='stylesheet',href='redesign-v5.css'));soup.body.append(tag('script',src='redesign-v5.js'))
 shutil.copytree(root/'source/leaflet',out/'assets/leaflet')
 for name in ['redesign-v5.css','redesign-v5.js']:shutil.copy2(root/'scripts'/name,out/name)
 csp=soup.select_one('meta[http-equiv="Content-Security-Policy"]')
 csp['content']=csp['content'].replace("img-src 'self' data: blob:","img-src 'self' data: blob: https://tile.openstreetmap.org")
 return {'stores':len(stores),'auto_services':sum(x['auto_service'] for x in stores),'banners':banners,'banner_artwork':'original source files, no recompression','search_height':50,'search_font':14,'map_provider':'OpenStreetMap / Leaflet 1.9.4','map_requires_internet':True}
