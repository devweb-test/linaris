#!/usr/bin/env python3
"""Read the nine linked store pages and their own map positions."""
import json,re,concurrent.futures,hashlib
from pathlib import Path
from urllib.parse import urlparse,parse_qs,quote
import requests
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1]
def collect(item):
 number,url,menu=item
 response=requests.get(url,timeout=45);response.raise_for_status()
 soup=BeautifulSoup(response.text,'html.parser');main=soup.select_one('#content')
 texts=[x.get_text(' ',strip=True) for x in main.select('.elementor-widget-text-editor')]
 opening=next((x for x in texts if re.search(r'\d{1,2}:\d{2}',x)),None)
 contact=next((x for x in texts if re.search(r'\+7',x)),None)
 assert opening and contact,(url,texts)
 phones=re.findall(r'\+7[\d()\s-]{9,24}',contact)
 phones=[x.strip() for x in phones]
 email=re.search(r'[\w.\-]+@[\w.\-]+',contact)
 services=[]
 for x in main.select('.elementor-icon-list-text'):
  text=x.get_text(' ',strip=True)
  if text and len(text)<65:services.append(text)
 iframe=next(i for i in main.select('iframe') if '/map-widget/' in (i.get('data-litespeed-src','')+i.get('src','')))
 map_url=iframe.get('data-litespeed-src') or iframe['src']
 mapped=requests.get(map_url,timeout=45);mapped.raise_for_status();query=parse_qs(urlparse(mapped.url).query)
 ll=query.get('ll',[None])[0]
 if ll is None:
  matches=re.findall(r'"coordinates"\s*:\s*\[\s*([\d.]+)\s*,\s*([\d.]+)',mapped.text)
  assert matches,(url,mapped.url)
  longitude,latitude=map(float,matches[0])
 else:longitude,latitude=map(float,ll.split(','))
 assert 42<longitude<46 and 54<latitude<58,(url,longitude,latitude)
 org=next((a['href'] for a in main.select('a[href]') if 'yandex.ru/maps/org/' in a['href']),None)
 address=re.split(r'\s*\+7',menu)[0].strip()
 return {'id':str(number),'address':address,'url':url,'phone':phones[0],'phones':phones,'email':email.group() if email else None,'hours':opening,'services':services,'auto_service':'Автосервис' in services,'lat':latitude,'lng':longitude,'coordinate_source':mapped.url,'map_url':org or mapped.url}
def main():
 soup=BeautifulSoup((ROOT/'redesign/index.html').read_text(),'html.parser')
 anchors=soup.select('#primary-menu > ul > li:first-child > ul > li > a')
 items=[(i+1,a['href'],a.get_text(' ',strip=True)) for i,a in enumerate(anchors)];assert len(items)==9
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:records=list(pool.map(collect,items))
 overrides_path=ROOT/'source/redesign-store-overrides.json';overrides=json.loads(overrides_path.read_text()) if overrides_path.exists() else {}
 for record in records:
  record.update(overrides.get(record['id'],{}))
  record['map_url']='https://yandex.ru/maps/?rtext=~'+quote(record['address'])+'&rtt=auto'
 out=ROOT/'source/redesign-stores.json';out.write_text(json.dumps({'retrieved':'2026-12-15','stores':records,'tile_url':'https://tile.openstreetmap.org/{z}/{x}/{y}.png'},ensure_ascii=False,indent=2))
 for x in records:print(x['id'],x['address'],x['hours'],x['lat'],x['lng'],x['auto_service'])
if __name__=='__main__':main()
