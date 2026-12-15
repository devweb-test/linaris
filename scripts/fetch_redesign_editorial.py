#!/usr/bin/env python3
"""Download covers for exactly the six existing homepage publications."""
import concurrent.futures,hashlib,json
from pathlib import Path
from urllib.parse import urljoin,urlsplit
import requests
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'source/redesign-media'
def fetch(item):
 url,title=item
 response=requests.get(url,timeout=40);response.raise_for_status();soup=BeautifulSoup(response.text,'html.parser')
 meta=soup.select_one('meta[property="og:image"]')
 cover=soup.select_one('.entry-thumbnail img, .post-thumbnail img, img.attachment-full')
 image=urljoin(url,meta['content']) if meta else None
 if not image:
  if cover:image=urljoin(url,cover.get('data-src') or cover.get('src'))
 if not image:raise ValueError('Missing cover for '+url)
 extension=Path(urlsplit(image).path).suffix.lower()
 assert extension in ['.jpg','.jpeg','.png','.webp'],image
 path='editorial-'+hashlib.sha256(image.encode()).hexdigest()[:14]+extension
 photo=requests.get(image,timeout=40);photo.raise_for_status();assert photo.headers.get('content-type','').startswith('image/')
 (OUT/path).write_bytes(photo.content)
 width=int(cover.get('width',0)) if cover else 0;height=int(cover.get('height',0)) if cover else 0
 return {'url':url,'title':title,'image_url':image,'image_file':path,'category':'articles' if '/stati/' in url else 'news','fit':'contain' if height and width/height>2.7 else 'cover'}
def main():
 OUT.mkdir(parents=True,exist_ok=True)
 source=ROOT/'offline/index.html' if (ROOT/'offline/index.html').exists() else ROOT/'index.html'
 soup=BeautifulSoup(source.read_text(),'html.parser')
 items=[(a['href'],a.get_text(' ',strip=True)) for a in soup.select('.elementor-post__title a')]
 with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:result=list(pool.map(fetch,items))
 (ROOT/'source/editorial-media.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
 print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
