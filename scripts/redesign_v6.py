"""Revision 6: aligned catalog panels, full-width source campaigns and linked services."""
import json,re,shutil
from bs4 import BeautifulSoup
try:
 from .redesign_icons import svg
except ImportError:
 from redesign_icons import svg

MENU_ART=[
 ('car_tires','catalog-winter','Шины для легкового автомобиля'),
 ('this_is_rims','catalog-wheels','Легковые диски'),
 ('this_is_trucks','catalog-truck','Грузовые шины и диски'),
 ('this_is_selhoz','catalog-agri','Сельхоз шины и диски'),
 ('this_is_akb','catalog-battery','Аккумуляторы'),
 ('menu-item-43405','catalog-autogoods','Автотовары')]
SERVICE_URLS=[
 'https://linaris.ru/legkovoj-shinomontazh-nizhniy-novgorod/',
 'https://linaris.ru/sezonnoe-hranenie-shin/',
 'https://linaris.ru/pravka-lityh-diskov/',
 'https://linaris.ru/uslugi-po-remontu-mestnyh-povrezhdenij-shin-i-ezdovyh-kamer/']

def apply_v6(soup,root,out):
 def tag(name,text=None,**attrs):
  n=soup.new_tag(name,attrs=attrs)
  if text is not None:n.string=text
  return n
 def icon(name):return BeautifulSoup(svg(name),'html.parser').svg
 soup.body['class'].append('rd-v6')
 # A real header row reserves space for the illustration, rather than overlaying text.
 for old in soup.select('#department-menu .rd-menu-corner'):old.decompose()
 for cls,key,title in MENU_ART:
  item=soup.select_one('#department-menu > ul > .'+cls);panel=item.select_one(':scope > .dropdown-submenu')
  header=tag('li',**{'class':'rd-menu-overview','role':'presentation'})
  header.append(tag('img',src='assets/generated/'+key+'.webp',alt='',width='1254',height='1254',decoding='async',**{'aria-hidden':'true'}))
  caption=tag('div',**{'class':'rd-menu-heading'})
  old_title=panel.select_one('.menu_mega_title')
  if old_title:
   old_title.string=old_title.get_text().replace('Подоборать','Подобрать')
   old_title.extract();caption.append(old_title)
   parent=panel.select_one('.menu_get_car_tiers')
   # Move the existing subtitle, leaving action buttons and selectors in place.
   for node in list(parent.find_all(string=True,recursive=False)):
    if node.strip():caption.append(tag('p',str(node).strip()));node.extract()
  else:caption.append(tag('div',title,**{'class':'rd-menu-title'}))
  header.append(caption);panel.insert(0,header)
 # Equal-height truck choices, with no inherited floats, columns or margins.
 for menu in soup.select('#department-menu .this_is_trucks li.menu-item-has-children > ul'):
  menu['class'].append('rd-truck-axis')
  for anchor in menu.select('a'):
   anchor.string=anchor.get_text().replace('униваерсальная','универсальная').replace('…','Все варианты')
 # Strip only the visible list punctuation requested in the screenshots.
 removed_dashes=0
 for box in soup.select('.rd-categories .elementor-widget-html .elementor-widget-container,.rd-extra-services .elementor-widget-html .elementor-widget-container'):
  for node in list(box.find_all(string=True,recursive=False)):
   cleaned=re.sub(r'^\s*[-–—]\s*','',str(node))
   if cleaned!=str(node):removed_dashes+=1;node.replace_with(cleaned)
 # Repair the source's empty battery anchor while preserving its existing URL.
 battery=soup.select_one('.rd-categories .show_akb_popup .elementor-widget-html a')
 if battery and not battery.get_text(strip=True):
  next_text=battery.next_sibling
  if next_text and str(next_text).strip():battery.string=str(next_text).strip();next_text.extract()
 categories=soup.select_one('.rd-categories');categories.extract();soup.select_one('.rd-filters').insert_after(categories)
 for group in soup.select('.rd-campaigns'):
  for slide in group.select('.swiper-slide'):
   image=slide.select_one('.rd-original-banner-image')
   slide['style']=f"--rd-banner-ratio:{image['width']} / {image['height']}"
 # Remove the redundant archive control; news and articles keep their own links.
 read_all=soup.select_one('.rd-news-heading [data-id="11f0676"]');read_all.decompose()
 for title,href in zip(soup.select('.rd-service-title h3 a'),SERVICE_URLS):
  title['href']=href;title['target']='_blank';title['rel']='noopener'
  card=title.find_parent(class_='rd-service-card')
  overlay=tag('a',href=href,target='_blank',rel='noopener',**{'class':'rd-service-card-link','aria-label':title.get_text(' ',strip=True)})
  card.append(overlay)
  # The entire card is one keyboard target; the visible title remains a real link.
  title['tabindex']='-1'
 promo=soup.select_one('.rd-promotions .all_a');promo.append(icon('arrow'))
 all_services=soup.select_one('.rd-all-services .elementor-button-content-wrapper');all_services.append(icon('arrow'))
 company=soup.select_one('#site-footer #block-4 > p');assert 'ООО' in company.get_text();company.decompose()
 for node in soup.select_one('#site-footer .copyright').find_all(string=True):
  if 'ООО Линарис' in node:node.replace_with(str(node).replace('ООО Линарис ','').strip()+' ')
 gotop=soup.select_one('#gotop');gotop['aria-label']='Наверх';gotop['title']='Наверх'
 # Preserve the original car files in the package; the visible picture uses the new asset.
 car=soup.select_one('.rd-benefits-image img')
 car['class']=car.get('class',[])+['rd-original-car-archive'];car['hidden']='';car['aria-hidden']='true'
 data=json.loads((root/'source/redesign-car-v6.json').read_text())
 path='assets/generated/questions-car-v6.png'
 new_car=tag('img',src=path,alt='Автомобиль Линарис рядом с шинами, диском и домкратом',width=str(data['width']),height=str(data['height']),loading='lazy',decoding='async',**{'class':'rd-questions-car'})
 car.insert_after(new_car);shutil.copy2(root/'source/redesign-generated/questions-car-v6.png',out/path)
 manifest=json.loads((out/'assets/generated/prompts.json').read_text());manifest['assets'].append(data)
 (out/'assets/generated/prompts.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
 soup.head.append(tag('link',rel='stylesheet',href='redesign-v6.css'))
 shutil.copy2(root/'scripts/redesign-v6.css',out/'redesign-v6.css')
 return {'menu_illustrations':len(MENU_ART),'service_links':SERVICE_URLS,'removed_list_dashes':removed_dashes,'replaced_text_tokens':{'Подоборать':3,'униваерсальная':1,'…':1},'banner_artwork':'original source files, full-width with preserved proportions','category_position':'immediately after the selection forms, before campaigns','car_image':data['file'],'store_palette':'blue','removed_controls':['Читать всё','ООО "Линарис" in footer']}
