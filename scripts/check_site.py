"""Validate the rendered static site, including scholarly discovery metadata."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import json
import os
import xml.etree.ElementTree as ET
import re

ROOT=Path(__file__).resolve().parent.parent
SITE=Path(os.environ.get('QUARTO_PROJECT_OUTPUT_DIR',str(ROOT/'_site'))).resolve()
BASE='https://ragheedalhyder.github.io'
class Page(HTMLParser):
 def __init__(self,text):
  super().__init__();self.ids=set();self.links=[];self.meta={};self.canonicals=[];self.h1=0;self.images=[];self.structured=[];self.schema=False;self.jsontext='';self.in_navbar=False;self.nav_links=[];self.nav_toggle=False;self.title=False;self.title_text='';self.feed(text)
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='nav' and 'navbar' in a.get('class','').split():self.in_navbar=True
  if self.in_navbar and tag=='a' and 'nav-link' in a.get('class','').split():self.nav_links.append(a.get('href',''))
  if self.in_navbar and a.get('data-bs-toggle')=='collapse':self.nav_toggle=True
  if a.get('id'):self.ids.add(a['id'])
  if tag=='h1':self.h1+=1
  if tag=='title':self.title=True
  if tag in ('a','link') and a.get('href'):self.links.append(a['href'])
  if tag in ('img','script') and a.get('src'):self.links.append(a['src'])
  if tag=='img':self.images.append(a)
  if tag=='link' and a.get('rel')=='canonical':self.canonicals.append(a.get('href'))
  if tag=='meta':self.meta.setdefault(a.get('name',a.get('property','')),[]).append(a.get('content',''))
  if tag=='script' and a.get('type')=='application/ld+json':self.schema=True;self.jsontext=''
 def handle_endtag(self,tag):
  if tag=='nav':self.in_navbar=False
  if tag=='title':self.title=False
  if tag=='script' and self.schema:self.structured.append(json.loads(self.jsontext));self.schema=False
 def handle_data(self,data):
  if self.schema:self.jsontext+=data
  if self.title:self.title_text+=data

errors=[]
rendered=os.environ.get('QUARTO_PROJECT_OUTPUT_FILES')
full_render=os.environ.get('QUARTO_PROJECT_RENDER_ALL')=='1' or rendered is None
if full_render:
 files=[p for p in SITE.rglob('*.html') if 'site_libs' not in p.parts and 'assets' not in p.parts]
else:
 # Preview renders one page at a time. Validate only those outputs, leaving
 # the full bibliography and sitemap audit to a complete project render.
 files=[(ROOT/name).resolve() for name in rendered.splitlines() if name.endswith('.html')]
 files=[p for p in files if p.is_relative_to(SITE.resolve()) and p.exists()]
# Quarto provides Open Graph URLs. Add explicit canonical links for all pages.
for f in files:
 text=f.read_text();rel=f.relative_to(SITE).as_posix();url=BASE+('/' if rel=='index.html' else '/'+rel)
 if not re.search(r'<link[^>]+rel=["\']canonical["\']',text):text=text.replace('</head>',f'<link rel="canonical" href="{url}">\n</head>',1)
 if 'property="og:url"' not in text:text=text.replace('</head>',f'<meta property="og:url" content="{url}">\n</head>',1)
 if 'property="og:type"' not in text:
  kind='article' if rel.startswith('publications/') else 'website'
  text=text.replace('</head>',f'<meta property="og:type" content="{kind}">\n</head>',1)
 if 'property="og:image:alt"' not in text:text=text.replace('</head>','<meta property="og:image:alt" content="Ragheed Alhyder, theoretical physics">\n</head>',1)
 if rel=='404.html' and 'name="robots"' not in text:text=text.replace('</head>','<meta name="robots" content="noindex">\n</head>',1)
 if f.read_text()!=text:f.write_text(text)
pages={f:Page(f.read_text()) for f in files}
for f,p in pages.items():
 rel=f.relative_to(SITE)
 expected_nav={(SITE/name).resolve() for name in ['index.html','research.html','publications.html','cv.html']}
 actual_nav={(SITE/urlsplit(href).path.lstrip('/')).resolve() if href.startswith('/') else (f.parent/urlsplit(href).path).resolve() for href in p.nav_links}
 if actual_nav!=expected_nav:errors.append(f'{rel}: main navigation must link to all four pages')
 if p.nav_toggle:errors.append(f'{rel}: navigation must remain visible without a collapse toggle')
 if len(p.canonicals)!=1:errors.append(f'{rel}: expected one canonical')
 if not p.title_text.strip() or not p.meta.get('description'):errors.append(f'{rel}: missing title or description')
 if p.h1!=1:errors.append(f'{rel}: expected one h1, found {p.h1}')
 if not p.meta.get('og:title') or not p.meta.get('og:description') or not p.meta.get('og:image'):errors.append(f'{rel}: incomplete Open Graph')
 for og_image in p.meta.get('og:image',[]):
  if og_image.startswith(BASE+'/') and not (SITE/urlsplit(og_image).path.lstrip('/')).exists():errors.append(f'{rel}: broken Open Graph image')
 if p.meta.get('og:url')!=p.canonicals:errors.append(f'{rel}: Open Graph URL disagrees with canonical')
 if not p.meta.get('og:type'):errors.append(f'{rel}: missing Open Graph type')
 for img in p.images:
  if 'alt' not in img:errors.append(f'{rel}: image missing alt')
 for link in p.links:
  u=urlsplit(link)
  if u.scheme or u.netloc or link.startswith(('mailto:','data:')):continue
  path=unquote(u.path)
  target=(SITE/path.lstrip('/')) if path.startswith('/') else f.parent/path
  if not path:target=f
  if target.is_dir():target=target/'index.html'
  target=target.resolve()
  if not target.is_relative_to(SITE.resolve()):errors.append(f'{rel}: link escapes output {link}');continue
  if not target.exists():errors.append(f'{rel}: broken local link {link}');continue
  if u.fragment and target in pages and unquote(u.fragment) not in pages[target].ids:
   errors.append(f'{rel}: missing anchor {link}')
records=json.loads((ROOT/'data/publications.json').read_text())
for r in records:
 f=SITE/'publications'/(r['id']+'.html');p=pages.get(f)
 if p is None:
  if full_render:errors.append(f'Missing publication: {r["id"]}')
  continue
 for key,expected in [('citation_title',r['title']),('citation_author',r['authors'])]:
  values=p.meta.get(key,[])
  if values!=([expected] if isinstance(expected,str) else expected):errors.append(f'{r["id"]}: incorrect {key}')
 if r['doi'] and p.meta.get('citation_doi')!=[r['doi']]:errors.append(f'{r["id"]}: incorrect DOI')
 local_pdf=ROOT/'publications'/(r['id']+'.pdf')
 if local_pdf.exists() and local_pdf.stat().st_size<5_000_000:
  expected=BASE+'/publications/'+r['id']+'.pdf'
  if p.meta.get('citation_pdf_url')!=[expected]:errors.append(f'{r["id"]}: incorrect local PDF metadata')
 elif p.meta.get('citation_pdf_url'):errors.append(f'{r["id"]}: citation_pdf_url must be a same-directory local PDF')
 if r['status']=='published' and p.meta.get('citation_journal_title')!=[r['journal']]:errors.append(f'{r["id"]}: incorrect journal')
 if r['status'] in ('preprint','accepted') and p.meta.get('citation_journal_title'):errors.append(f'{r["id"]}: premature journal metadata')
 if not any(s.get('@type')=='ScholarlyArticle' for s in p.structured):errors.append(f'{r["id"]}: missing article JSON-LD')
 if not (SITE/'assets/citations'/(r['id']+'.bib')).exists():errors.append(f'{r["id"]}: missing BibTeX')
if full_render:
 research_page=pages.get(SITE/'research.html')
 if research_page:
  research_ids=[Path(urlsplit(link).path).stem for link in research_page.links if '/publications/' in '/'+urlsplit(link).path]
  expected_ids={r['id'] for r in records}
  if set(research_ids)!=expected_ids or len(research_ids)!=len(expected_ids):errors.append('Research page must include every work once under its primary theme')
 sitemap=SITE/'sitemap.xml'
 if not sitemap.exists():errors.append('Missing sitemap.xml')
 else:
  tree=ET.parse(sitemap);urls={n.text for n in tree.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')}
  for r in records:
   if BASE+'/publications/'+r['id']+'.html' not in urls:errors.append('Publication missing from sitemap: '+r['id'])
 for name in ['robots.txt','assets/ragheed-alhyder-cv.pdf','publications.bib']:
  if not (SITE/name).exists():errors.append('Missing resource: '+name)
if errors:
 print('\n'.join(('ERROR: ' if full_render else 'Preview warning: ')+e for e in errors))
 if full_render:raise SystemExit(1)
if full_render:
 print(f'Validated {len(pages)} pages, {len(records)} publication records, internal links, canonical URLs, Open Graph, JSON-LD, Scholar metadata, sitemap and downloads.')
else:
 print(f'Checked {len(pages)} updated preview page(s); complete-site validation runs on quarto render.')
