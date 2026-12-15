#!/usr/bin/env python3
"""Rebuild the single-page archive from a cached upstream HTML and asset manifest."""
import concurrent.futures, hashlib, json, os, re, shutil, time
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit, unquote
import requests
from bs4 import BeautifulSoup

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'.clone-work'; OUT=WORK/'stage'; CACHE=WORK/'asset-cache'
BASE='https://linaris.ru/'
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36'
EXT=re.compile(r'\.(?:css|js|png|jpe?g|gif|webp|svg|ico|woff2?|ttf|eot|mp4|webm|avif|json)$',re.I)
URL=re.compile(r'''(?:https?:)?//[a-zA-Z0-9.-]+(?::\d+)?/[^\s"'<>\\(){};]+|(?<=["'])/wp-(?:content|includes)/[^\s"'<>\\(){};]+''')
CSSURL=re.compile(r'''url\(\s*(?:"([^"]*)"|'([^']*)'|([^)]*?))\s*\)''',re.I)
assets={}; failures={}

def canonical(url):
 p=urlsplit(urljoin(BASE,url.replace('\\/','/')))
 return urlunsplit((p.scheme,p.netloc,p.path,'',''))
def add(url,base=BASE):
 if not url or url.startswith(('data:','#','blob:')):return
 try:
  u=urljoin(base,url.strip(' \t\r\n\"\''));p=urlsplit(u)
 except ValueError:return
 if p.netloc not in ['linaris.ru','fonts.googleapis.com','fonts.gstatic.com']:return
 if p.scheme not in ['https','http'] or not EXT.search(p.path):return
 u=canonical(u)
 if u not in assets:
  # Keep runtime loader directories; flatten static media to avoid long extracted paths.
  if ('/plugins/elementor' in p.path and p.path.endswith(('.js','.css'))) or p.path.endswith('/custom-lightbox.min.css'):
   target=unquote(p.path).lstrip('/')
  else:target='assets/'+hashlib.sha256(u.encode()).hexdigest()[:20]+Path(p.path).suffix.lower()
  assets[u]=target
 return u
def scan(text,base):
 for m in CSSURL.finditer(text): add(next(x for x in m.groups() if x is not None),base)
 for m in URL.finditer(text.replace('\\/','/')): add(m.group().replace('&amp;','&'),base)
 for m in re.finditer(r'''@import\s+["']([^"']+)["']''',text):add(m.group(1),base)
def download(u):
 cached=CACHE/hashlib.sha256(u.encode()).hexdigest()
 if cached.exists():return u,cached.read_bytes(),None
 for attempt in range(3):
  try:
   r=requests.get(u,headers={'User-Agent':UA},timeout=50);r.raise_for_status()
   if 'text/html' in r.headers.get('content-type','') and not u.endswith('.svg'):raise ValueError('HTML instead of asset')
   cached.write_bytes(r.content);return u,r.content,None
  except Exception as e:
   if attempt==2:return u,None,str(e)
   time.sleep(attempt+1)

def relative(path,basepath='index.html'):
 return os.path.relpath(path,str(Path(basepath).parent)).replace(os.sep,'/')
def rewrite(text,base=BASE,basepath='index.html'):
 def css(m):
  val=next(x for x in m.groups() if x is not None)
  if not val.strip() or val.startswith(('data:','#')):return m.group()
  key=canonical(urljoin(base,val))
  return 'url("'+relative(assets[key],basepath)+'")' if key in assets and key not in failures else m.group()
 text=CSSURL.sub(css,text)
 # Exact URLs in settings, CSS, JS and lazy attributes, including JSON-escaped variants.
 def url(m):
  value=m.group(); key=canonical(urljoin(base,value.replace('&amp;','&')))
  return relative(assets[key],basepath) if key in assets and key not in failures else value
 text=URL.sub(url,text)
 # Elementor's webpack loader resolves relative to the document, not its JS file.
 for prefix in ['wp-content/plugins/elementor/assets/','wp-content/plugins/elementor-pro/assets/']:
  text=text.replace('https://linaris.ru/'+prefix,'./'+prefix)
  text=text.replace('https:\\/\\/linaris.ru\\/'+prefix.replace('/','\\/'),('./'+prefix).replace('/','\\/'))
 text=text.replace('"uploadUrl":"https://linaris.ru/wp-content/uploads"','"uploadUrl":"./wp-content/uploads"')
 return text

def main():
 CACHE.mkdir(parents=True,exist_ok=True)
 if OUT.exists():shutil.rmtree(OUT)
 OUT.mkdir(parents=True,exist_ok=True)
 source=(ROOT/'source/page.snapshot').read_text()
 soup=BeautifulSoup(source,'html.parser')
 for i,t in enumerate(soup.find_all('script')):
  # Authentication, tracking, server prefetch and LiteSpeed guest negotiation are not UI.
  if i in [0,5,13,14,19,20,21,22,25,26,27,29,30,31,42,44,48]:t.decompose()
 for t in soup.select('link'):
  if not any(x in t.get('rel',[]) for x in ['stylesheet','icon','apple-touch-icon']):t.decompose()
 for t in soup.select('noscript'):
  if any(x in str(t) for x in ['mc.yandex','top-fwz','analytics3']):t.decompose()
 for t in soup.select('meta[name="robots"]'):t.decompose()
 robots=soup.new_tag('meta',attrs={'name':'robots','content':'noindex, nofollow'});soup.head.insert(0,robots)
 for t in soup.find_all(True):
  for attr in ['src','data-src','data-lazy-src','poster','data-poster','data-bg']:
   if t.get(attr):add(t[attr])
  for attr in ['srcset','data-srcset','data-lazy-srcset']:
   if t.get(attr):
    for candidate in t[attr].split(','):add(candidate.strip().split(' ')[0])
  if t.name=='link':add(t.get('href'))
  for value in t.attrs.values():
   if isinstance(value,str):scan(value,BASE)
 scan(str(soup),BASE)
 for u in json.loads((ROOT/'source/network.json').read_text()):
  if urlsplit(u).netloc=='linaris.ru':add(u)
 extra=ROOT/'source/extra-assets.json'
 if extra.exists():
  for u in json.loads(extra.read_text()):add(u)
 downloaded={}
 while pending:=set(assets)-set(downloaded)-set(failures):
  print('Fetching',len(pending),'assets',flush=True)
  with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
   for u,data,error in pool.map(download,sorted(pending)):
    if error:failures[u]=error
    else:
     downloaded[u]=data
     if urlsplit(u).path.endswith(('.css','.js')):scan(data.decode('utf-8','replace'),u)
 for u,data in downloaded.items():
  path=OUT/assets[u];path.parent.mkdir(parents=True,exist_ok=True)
  if u.endswith('.css'):data=rewrite(data.decode('utf-8'),u,assets[u]).encode()
  elif u.endswith('.js'):
   js=rewrite(data.decode('utf-8'),u)
   # Remove the bundled click-fraud loader, leaving theme UI code intact.
   js=re.sub(r"var _mtm=window\._mtm=window\._mtm\|\|\[\];.*?s\.parentNode\.insertBefore\(g,s\)\}\)\(\);",'',js,flags=re.S)
   data=js.encode()
  path.write_bytes(data)
 # Eagerly hydrate LiteSpeed placeholders; native lazy/background classes remain intact.
 for t in soup.find_all(True):
  for lazy,normal in [('data-src','src'),('data-lazy-src','src'),('data-srcset','srcset'),('data-lazy-srcset','srcset'),('data-sizes','sizes')]:
   if t.get(lazy) and t.name!='script':t[normal]=t[lazy]
  if t.name in ['img','source']:t.attrs.pop('loading',None)
 for a in soup.select('a[href]'):
  href=a['href']
  if href in [BASE,'https://linaris.ru','/']:a['href']='./index.html'
  elif href.startswith('/') and not href.startswith('//'):a['href']=urljoin(BASE,href)
  if a.get('href','').startswith('https://linaris.ru/'):
   a['target']='_blank';a['rel']='noopener'
 # Native scripts load first. The compatibility layer runs once native deferred code settles.
 guard=soup.new_tag('script',src='offline-guard.js');soup.head.insert(1,guard)
 csp=soup.new_tag('meta',attrs={'http-equiv':'Content-Security-Policy','content':"default-src 'self' data: blob:; script-src 'self' 'unsafe-inline' data: blob:; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; media-src 'self' blob:; connect-src 'none'; frame-src 'none'; object-src 'none'; base-uri 'self'; form-action 'none'"})
 soup.head.insert(1,csp)
 runtime=soup.new_tag('script',src='offline-runtime.js');soup.body.append(runtime)
 # Unescape JSON slashes before URL substitution, then serialize valid markup once.
 html=rewrite(str(soup).replace('\\/','/'))
 # These configuration base paths intentionally denote directories for native loaders.
 html=html.replace('https://linaris.ru/wp-content/plugins/elementor/assets/','./wp-content/plugins/elementor/assets/').replace('https://linaris.ru/wp-content/plugins/elementor-pro/assets/','./wp-content/plugins/elementor-pro/assets/')
 (OUT/'index.html').write_text(html)
 for name in ['offline-guard.js','offline-runtime.js']:
  shutil.copy2(ROOT/'scripts'/name,OUT/name)
 shutil.copy2(ROOT/'scripts/404.html',OUT/'404.html')
 (OUT/'README.md').write_text('''# Локальная копия главной страницы Линарис

Откройте `index.html` двойным щелчком. Сервер и интернет для отображения главной не нужны.
Сохранены исходная адаптивная вёрстка, изображения, видео, шрифты, меню, слайдеры,
переключение способа подбора и окна входа. Cookie-уведомление можно закрыть.

Ссылки на разделы ведут на оригинальный сайт и требуют интернета. В копию включена
только главная страница. Каталог, загрузка вариантов подбора, авторизация, чат,
оплата и отправка форм требуют сервера и не выполняются. Формы не отправляют данные.
Аналитика, рекламные счётчики, CAPTCHA и внешние виджеты отключены.
На всех HTML-страницах установлен `noindex, nofollow`.
''')
 (OUT/'.nojekyll').write_text('')
 (OUT/'robots.txt').write_text('User-agent: *\nDisallow: /\n')
 manifest={'source':BASE,'assets':assets,'failures':failures,'scope':['/']}
 (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
 print(json.dumps({'assets':len(downloaded),'bytes':sum(len(v) for v in downloaded.values()),'failures':failures},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
