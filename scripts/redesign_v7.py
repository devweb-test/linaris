"""Compact the hero, center the selector over its edge and reorganize footer navigation."""
import shutil

def apply_v7(soup,root,out):
 def tag(name,text=None,**attrs):
  n=soup.new_tag(name,attrs=attrs)
  if text is not None:n.string=text
  return n
 soup.body['class']+=['rd-v7','rd-v8','rd-v9','rd-v10']
 promo=soup.select_one('.rd-promotions')
 promo.insert_before(tag('span',id='rd-promotion-position',hidden='',**{'aria-hidden':'true'}))
 promo.extract();soup.select_one('.rd-hero > .e-con-inner').append(promo)
 for text in soup.select('.department-text'):
  text.string=text.get_text().replace('акб','АКБ')
 company=soup.select_one('#nav_menu-1').parent
 partners=soup.select_one('#nav_menu-3');old_column=partners.parent
 partners.extract();company.append(partners);old_column.decompose()
 column=tag('div',**{'class':'footer-widgets-area footer-widgets-catalog col-flex'})
 widget=tag('div',id='rd-footer-catalog',**{'class':'widget widget_nav_menu'})
 widget.append(tag('h2','Каталог',**{'class':'widget-title'}));menu=tag('ul',id='rd-footer-catalog-menu',**{'class':'menu'})
 categories=[('Летние шины','catalog-summer'),('Зимние шины','catalog-winter'),('Легковые диски','catalog-wheels'),('Грузовые шины','catalog-truck'),('Сельхозшины','catalog-agri'),('Аккумуляторы','catalog-battery')]
 for title,key in categories:
  card=next(a for a in soup.select('.rd-catalog-card') if a.select_one('img')['src'].endswith('/'+key+'.webp'))
  item=tag('li',**{'class':'menu-item'});item.append(tag('a',title,href=card['href'],target='_blank',rel='noopener'));menu.append(item)
 container=tag('div',**{'class':'menu-rd-footer-catalog-container'});container.append(menu)
 widget.append(container);column.append(widget);company.insert_after(column)
 stores=soup.select_one('.rd-stores');stores.extract();soup.select_one('.rd-filters').insert_after(stores)
 soup.head.append(tag('link',rel='stylesheet',href='redesign-v7.css'))
 soup.head.append(tag('link',rel='stylesheet',href='redesign-v8.css'))
 soup.head.append(tag('link',rel='stylesheet',href='redesign-v9.css'))
 soup.head.append(tag('link',rel='stylesheet',href='redesign-v10.css'))
 soup.body.append(tag('script',src='redesign-v7.js'))
 for name in ['redesign-v7.css','redesign-v8.css','redesign-v9.css','redesign-v10.css','redesign-v7.js']:shutil.copy2(root/'scripts'/name,out/name)
 return {'hero':'compact two-column content, promotions in normal document flow','selection_position':'vertical midpoint aligned with hero bottom; horizontal center aligned with content','catalog_label':'Шины, диски и АКБ','footer_order':['О компании','Партнерам','Каталог','Покупателям'],'footer_partner_position':'below company links, in the same column','footer_categories':[x[0] for x in categories],'stores_position':'immediately after the selection forms','stores_palette':'warm light backgrounds, dark navy typography and orange accents','motion':'shared ease-out hover transitions; reduced-motion support'}
