"""Generate static Quarto content from verified, editable bibliographic records.

No network requests or third-party Python dependencies are needed to build.
Publication IDs are permanent: do not rename them when titles or status change.
"""
from pathlib import Path
import html
import json
import re

ROOT=Path(__file__).resolve().parent.parent
BASE='https://ragheedalhyder.github.io'
PUBS=json.loads((ROOT/'data/publications.json').read_text())
SITE=json.loads((ROOT/'data/site.json').read_text())
PHOTO='assets/site-card.png'
EMAIL=SITE['email_display']
H=html.escape
ISTA='https://research-explorer.ista.ac.at/person/d1c405be-ae15-11ed-8510-ccf53278162e'
GROUP='https://ista.ac.at/en/research/lemeshko-group/'
PROFILES=SITE['profiles']
TOPICS=[
 dict(id='impurities',name='Quantum impurities & polarons',intro='What can a single particle reveal about a many-body world?',short='I study how a particle becomes dressed by its quantum environment, forming a polaron or a molecular state. Spectra and dynamics reveal the effects of pairing, collective excitations and impurity decay.',body='A particle immersed in a quantum gas does not move alone: it becomes dressed by the excitations of its surroundings. I study the resulting polarons and their connections to molecular and few-body states, from impurities in paired Fermi gases to decaying Bose polarons and driven molecular rotors. Spectra, real-space structure and time evolution offer complementary ways to understand how the bath shapes the impurity. These systems connect few-body binding with many-body dressing: the same impurity can evolve from a well-defined quasiparticle into a molecular state, or acquire a finite lifetime through decay into more strongly correlated states. I am interested in identifying which aspects of this behavior can be measured directly in spectroscopy and in the dynamics following impurity injection.',caption='A mobile impurity (ochre) becomes correlated with excitations in a quantum bath. The shaded cloud represents dressing, rather than a calculated density profile.',papers=['decaying-bose-polarons','bose-polaron-structure-dynamics','double-fermi-sea','rotational-sound-barrier']),
 dict(id='criticality',name='Correlated matter & quantum criticality',intro='Reading collective behavior through a microscopic probe.',short='Strongly interacting lattice gases provide a setting for understanding quantum phase transitions. I use impurities to probe Mott and superfluid phases, and explore dipolar molecular platforms for realizing correlated Hubbard models.',body='Near a quantum phase transition, the character of a material’s collective excitations changes fundamentally. My work connects impurity physics to strongly correlated lattice systems, combining diagrammatic methods, quantum Gutzwiller theory and comparisons with quantum Monte Carlo. Related work on dipolar molecular mixtures and extended Hubbard models explores how these correlated regimes can be engineered in ultracold systems. A central question is whether the energy and structure of a single impurity can reveal universal properties of the surrounding bath. The Mott–superfluid transition offers a concrete setting in which to connect changes in polaron spectra with soft collective modes, finite-size scaling and critical correlations.',caption='An impurity (ochre) probes a lattice with localized occupation on the Mott side and coherent fluctuations on the superfluid side. This is a conceptual comparison of environments.',papers=['lattice-bose-polarons','polaron-critical-scale-invariance','su-n-dipolar-hubbard-models','dipolar-fermi-mixtures']),
 dict(id='transport',name='Quantum transport & chirality',intro='How does molecular geometry enter electronic response?',short='Molecular interfaces connect electronic transport with geometry and symmetry. My work separates the effects of handedness, adsorption orientation and spin–orbit coupling in charge and spin transport, including superconducting Josephson junctions.',body='Molecules at an interface can change how electrons move and how magnetic moments align. I develop minimal models that distinguish the roles of molecular chirality, adsorption geometry and spin–orbit coupling. This includes charge and spin responses to chiral potentials, molecular control of magnetic anisotropy, and phase-coherent transport in Josephson junctions. The aim is to identify which symmetries must be broken for a molecular interface to produce a measurable response. Comparing charge transport, spin-resolved observables and superconducting currents helps distinguish mechanisms that can otherwise appear similar at the level of a phenomenological description.',caption='A four-terminal conductor with a chiral molecular potential. The schematic separates the injected current from the transverse response; arrows do not encode calculated conductance values.',papers=['chiral-quantum-transport','chiral-josephson-supercurrents','achiral-dipoles-ferromagnet']),
 dict(id='materials',name='Electron–phonon physics & quantum materials',intro='When a charge carrier reorganizes its environment.',short='Coupling to lattice vibrations and molecular rotations can reshape both a charge carrier and its surroundings. I investigate ferroelectric polarons, nonlinear electron–phonon interactions and the collective modes of coupled quantum systems.',body='The impurity perspective also provides a bridge to quantum materials. I study how electrons couple to molecular rotations and lattice vibrations, including ferroelectric domain-wall polarons and nonlinear electron–phonon contributions to phonon spectra. Work on coupled superfluid and solid interfaces extends this interest in collective modes to the emergence of interfacial density order. Here the environment is an active part of the problem: a carrier may reorganize electric dipoles, while nonlinear coupling can modify lattice excitations across the phonon spectrum. Minimal models and first-principles descriptions provide complementary ways to relate these effects to the underlying microscopic degrees of freedom.',caption='In a rotor-lattice model, an electron (ochre) localizes along a boundary between oppositely polarized dipoles. Arrows denote electric dipoles. This is an explanatory schematic of domain-wall polaron formation.',papers=['ferroelectric-domain-wall-polarons','nonlinear-electron-phonon-renormalization','interfacial-supersolidity'])]
for topic in TOPICS:
 # Every record appears once under its primary research theme.
 topic['papers']=[p['id'] for p in PUBS if p['theme']==topic['id'] and p['status']!='conference' and p.get('work_type')!='conference']
 topic['conferences']=[p['id'] for p in PUBS if p['theme']==topic['id'] and (p['status']=='conference' or p.get('work_type')=='conference')]
unknown_themes={p['theme'] for p in PUBS}-{t['id'] for t in TOPICS}
if unknown_themes:raise ValueError('Unassigned research themes: '+', '.join(sorted(unknown_themes)))
BY_ID={p['id']:p for p in PUBS}
def write(name,content):
 p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);text=content.rstrip()+'\n'
 if not p.exists() or p.read_text()!=text:
  p.write_text(text);return True
 return False
def front(title,description,**extra):
 values={'title':title,'description':description,'image':BASE+'/'+PHOTO,**extra}
 return '---\n'+''.join(k+': '+json.dumps(v,ensure_ascii=False)+'\n' for k,v in values.items())+'---\n\n'
def raw(s):return '```{=html}\n'+s+'\n```\n'
def author_names(p):
 return ', '.join('<strong>'+H(a)+'</strong>' if re.search(r'Ragheed|R\. Al',a) else H(a) for a in p['authors'])
def venue(p):
 if p['status']=='preprint':return f'arXiv:{p["arxiv"]} · Preprint ({p["year"]})'
 if p['status']=='accepted':return f'{p["journal"]} · Accepted'
 return f'{p["journal"]}'+(f' <strong>{p["volume"]}</strong>' if p['volume'] else '')+(f', {p["pages"]}' if p['pages'] else '')+f' ({p["year"]})'+(' · Conference paper' if p['status']=='conference' else '')
def links(p,detail=True):
 arr=[]
 if p.get('doi'):arr.append(('DOI','https://doi.org/'+p['doi']))
 if p.get('publisher_url'):arr.append(('Proceedings',p['publisher_url']))
 if p.get('arxiv'):arr.append(('arXiv','https://arxiv.org/abs/'+p['arxiv']))
 if (ROOT/'publications'/(p['id']+'.pdf')).exists():arr.append(('PDF','/publications/'+p['id']+'.pdf'))
 elif p.get('arxiv'):arr.append(('PDF','https://arxiv.org/pdf/'+p['arxiv']))
 arr.append(('BibTeX','/assets/citations/'+p['id']+'.bib'))
 return '<div class="paper-links">'+''.join(f'<a href="{H(url)}">{label}</a>' for label,url in arr)+'</div>'
def pub_item(p,featured=False):
 return f'<article class="publication"><h3><a href="/publications/{p["id"]}.html">{H(p["title"])}</a>'+('<span class="badge-featured">Featured</span>' if featured and p['featured'] else '')+f'</h3><p class="authors">{author_names(p)}</p><p class="venue">{venue(p)}</p>{links(p)}</article>'
def profile_links(icons_only=False):
 classes='profile-links profile-icons' if icons_only else 'profile-links'
 result='<div class="'+classes+'">'
 for profile in PROFILES:
  label=profile['title']
  icon=f'<img src="/{H(profile["icon"])}" alt="" width="15" height="15">'
  text=f'<span class="visually-hidden">{H(label)}</span>' if icons_only else f'<span>{H(profile["name"])}</span>'
  result+=f'<a href="{H(profile["url"])}" title="{H(label)}" aria-label="{H(label)}">{icon}{text}</a>'
 return result+'</div>'

def bibtex(p):
 typ='inproceedings' if p['status']=='conference' or p.get('work_type')=='conference' else 'article'
 fields={'title':'{'+p['title']+'}','author':' and '.join(p['authors']),'year':str(p['year'])}
 if p['journal']:fields['booktitle' if typ=='inproceedings' else 'journal']=p['journal']
 for key in ['volume','pages','doi']:
  if p.get(key):fields[key]=p[key]
 if p.get('arxiv'):fields.update(eprint=p['arxiv'],archivePrefix='arXiv',url='https://arxiv.org/abs/'+p['arxiv'])
 else:fields['url']=p['publisher_url']
 if p['status']=='preprint':fields['note']='Preprint'
 if p['status']=='accepted':fields['note']='Accepted; final publication details pending'
 return '@'+typ+'{alhyder-'+p['id']+',\n'+',\n'.join('  '+k+' = {'+v+'}' for k,v in fields.items())+'\n}\n'
# Site-wide Person entity. Each paper points to its actual authors separately.
person={'@context':'https://schema.org','@type':'Person','@id':BASE+'/#person','name':'Ragheed Alhyder','alternateName':'Ragheed Al Hyder','url':BASE+'/','jobTitle':'Postdoctoral researcher in theoretical physics','affiliation':{'@type':'Organization','name':'Institute of Science and Technology Austria (ISTA)','url':'https://ista.ac.at/'},'sameAs':[ISTA]+[p['url'] for p in PROFILES if p['name'] in ('Google Scholar','ORCID')],'knowsAbout':['Quantum impurities','Polarons','Quantum criticality','Quantum transport','Electron–phonon interactions']}
write('assets/includes/person.html','<script type="application/ld+json">\n'+json.dumps(person,ensure_ascii=False,indent=2)+'\n</script>')
# Homepage.
hero=f'''<section class="hero hero-split" aria-labelledby="home-name"><div class="hero-copy"><header id="title-block-header" class="quarto-title-block hero-heading hero-identity"><div class="hero-identity-text"><p class="eyebrow">Theoretical physicist · ISTA</p><h1 id="home-name">Ragheed Alhyder</h1></div></header><div class="hero-bio"><p class="hero-detail">I study how interactions and symmetry shape quantum matter, from ultracold gases to molecular systems and solids. I’m interested in how correlations reorganize at a quantum phase transition, and more broadly in how collective behavior affects the motion of particles. I follow that same connection in my work on molecular rotation and charge transport, where the dynamics can reveal interactions that are otherwise hard to isolate.</p><p class="hero-affiliation">Postdoctoral researcher in the <a href="{GROUP}">Lemeshko Group</a>, Institute of Science and Technology Austria.</p><div class="identity-meta"><p class="email-text" id="contact-email">{H(EMAIL)}</p>{profile_links()}</div></div></div><figure class="hero-side-portrait"><img class="hero-portrait" src="assets/portrait-ragheed.jpg" alt="Portrait of Ragheed Alhyder" width="420" height="420" fetchpriority="high"></figure></section>'''
highlights=[('bose-polaron-structure-dynamics', 'How does an impurity respond as a lattice gas crosses from a Mott insulator into a superfluid?'), ('chiral-josephson-supercurrents', 'What happens to a Josephson supercurrent when a chiral molecule sits in the junction?'), ('ferroelectric-domain-wall-polarons', 'How can a charge carrier create the domain wall that confines it?')]
home=hero+'<section class="home-section" aria-labelledby="research-heading"><div class="section-heading"><h2 id="research-heading">Research areas</h2><a href="research.html">Research overview →</a></div><div class="research-grid text-topics">'
for i,t in enumerate(TOPICS,1):
 home+=f'<article class="research-preview"><p class="topic-number" aria-hidden="true">{i:02}</p><div><h3><a href="research.html#{t["id"]}">{H(t["name"])}</a></h3><p>{H(t["short"])}</p></div></article>'
home+='</div></section>'
write('index.qmd',front('','Ragheed Alhyder, theoretical physicist at ISTA. Many-body theory across ultracold quantum gases, molecular physics, superconducting transport, and quantum materials.',**{'title-block-banner':False, 'pagetitle':'Ragheed Alhyder | Theoretical physicist at ISTA'})+raw(home))
# Research.
research='<p class="page-lede">How does a quantum environment change a particle, and what can that particle tell us about its environment? This question connects my work on ultracold gases, correlated lattice models, molecular interfaces and quantum materials.</p>'
for i,t in enumerate(TOPICS,1):
 research+=f'<section class="research-topic" id="{t["id"]}" aria-labelledby="{t["id"]}-title"><div><h2 id="{t["id"]}-title">{H(t["name"])}</h2><p>{H(t["body"])}</p><div class="reading"><p>Papers and preprints</p><ul>'
 for key in t['papers']:
  p=BY_ID[key];research+=f'<li><a href="publications/{key}.html">{H(p["title"])}</a> ({p["year"]})</li>'
 research+='</ul>'
 if t['conferences']:
  research+='<p class="conference-label">Conference contribution</p><ul class="conference-contributions">'
  for key in t['conferences']:
   p=BY_ID[key];research+=f'<li><a href="publications/{key}.html">{H(p["title"])}</a> ({p["year"]})</li>'
  research+='</ul>'
 research+='</div></div></section>'

write('research.qmd',front('Research','Quantum impurities and polarons, strongly correlated quantum matter, quantum transport and chirality, and electron–phonon physics.')+raw(research))
# Bibliography, ordered by journal year when published and posting year otherwise.
years=sorted({p['year'] for p in PUBS},reverse=True)
bibliography='<h1 class="visually-hidden">Publications</h1>'
for y in years:
 bibliography+=f'<section class="year-block" aria-labelledby="heading-{y}"><h2 id="heading-{y}">{y}</h2><div class="year-list">'+''.join(pub_item(p) for p in PUBS if p['year']==y)+'</div></section>'
write('publications.qmd',front('','Bibliography of Ragheed Alhyder: journal articles, preprints, DOI and arXiv links, PDFs and BibTeX.',**{'pagetitle':'Publications','body-classes':'publications-index'})+raw(bibliography))
# Each scholarly work has a durable static landing page, metadata and citation file.
for p in PUBS:
 url=BASE+'/publications/'+p['id']+'.html'
 meta={'citation_title':p['title'],'citation_publication_date':p.get('preprint_date',p['date']) if p['status']=='accepted' else p['date'],'citation_language':'en','citation_abstract_html_url':url}
 if p['doi']:meta['citation_doi']=p['doi']
 if p['status']=='published':
  meta['citation_journal_title']=p['journal']
  if p['volume']:meta['citation_volume']=p['volume']
  if p['issue']:meta['citation_issue']=p['issue']
  if p['pages']:meta['citation_firstpage']=p['pages']
 elif p['status']=='conference':meta['citation_conference_title']=p['journal'];meta['citation_firstpage']=p['pages']
 else:meta['citation_technical_report_institution']='arXiv'
 if p['arxiv']:meta['citation_arxiv_id']=p['arxiv'];meta['citation_pdf_url']='https://arxiv.org/pdf/'+p['arxiv']
 iso_date=meta['citation_publication_date']
 meta['citation_publication_date']=iso_date.replace('-','/') if len(iso_date)==10 else iso_date[:4]
 if p['status'] in ('preprint','accepted') and p.get('arxiv'):meta['citation_technical_report_number']='arXiv:'+p['arxiv']
 local_pdf=ROOT/'publications'/(p['id']+'.pdf')
 if local_pdf.exists() and local_pdf.stat().st_size<5_000_000:meta['citation_pdf_url']=BASE+'/publications/'+p['id']+'.pdf'
 else:meta.pop('citation_pdf_url',None)
 tags='\n'.join(f'<meta name="{k}" content="{H(str(v),quote=True)}">' for k,v in meta.items())+'\n'+'\n'.join(f'<meta name="citation_author" content="{H(a,quote=True)}">' for a in p['authors'])
 schema={'@context':'https://schema.org','@type':'ScholarlyArticle','@id':url+'#article','url':url,'headline':p['title'],'name':p['title'],'author':[{'@type':'Person','name':a,**({'@id':BASE+'/#person'} if 'Ragheed' in a or a=='R. Alhyder' else {})} for a in p['authors']],'datePublished':iso_date,'description':p['summary'],'abstract':p['abstract'],'inLanguage':'en','creativeWorkStatus':p['status'],'mainEntityOfPage':url}
 if p['doi']:schema['sameAs']='https://doi.org/'+p['doi'];schema['identifier']={'@type':'PropertyValue','propertyID':'DOI','value':p['doi']}
 if p['arxiv']:schema['isBasedOn']='https://arxiv.org/abs/'+p['arxiv'];schema['encoding']={'@type':'MediaObject','encodingFormat':'application/pdf','contentUrl':'https://arxiv.org/pdf/'+p['arxiv']}
 if p['status']=='published':schema['isPartOf']={'@type':'Periodical','name':p['journal']}
 if p.get('license'):schema['license']=p['license']
 header=tags+'\n<script type="application/ld+json">\n'+json.dumps(schema,ensure_ascii=False,indent=2)+'\n</script>'
 header_path='assets/includes/'+p['id']+'.html';write(header_path,header)
 bib=bibtex(p);write('assets/citations/'+p['id']+'.bib',bib)
 body=f'<div class="paper-header"><p class="eyebrow">'+H({'published':'Journal article','accepted':'Accepted article','preprint':'Preprint','conference':'Conference paper'}[p['status']])+f'</p><p class="authors">{author_names(p)}</p><p class="venue">{venue(p)}</p>{links(p)}</div><div class="paper-body"><h2>Abstract'+(' · summary' if p['abstract_kind']=='summary' else '')+'</h2><p class="paper-abstract">'+H(p['abstract'])+'</p>'
 if p['abstract_kind']=='summary':body+='<p class="note">A concise summary of the source abstract. Read the original abstract in the <a href="'+H(p['sources'][0])+'">source record</a>.</p>'
 else:body+=f'<p class="note">Abstract reproduced from the <a href="{p.get("abstract_source", "https://doi.org/"+p["doi"])}">source article</a> under <a href="{p["license"]}">CC BY 4.0</a>.</p><h2>Research in context</h2><p>{H(p["summary"])}</p>'
 if p.get('pdf_source'):body+=f'<p class="note">Local PDF: {H(p["pdf_version"])}. <a href="{H(p["pdf_source"])}">Original file source</a> · <a href="{p["license"]}">CC BY 4.0</a>.</p>'
 body+='<h2>Bibliographic details</h2><dl>'
 if p['doi']:body+='<dt>DOI</dt><dd><a href="https://doi.org/'+p['doi']+'">'+p['doi']+'</a></dd>'
 if p['arxiv']:body+='<dt>arXiv</dt><dd><a href="https://arxiv.org/abs/'+p['arxiv']+'">'+p['arxiv']+'</a></dd>'
 body+='<dt>Status</dt><dd>'+{'published':'Published','accepted':'Accepted; final volume and article number pending','preprint':'Preprint; not listed as a peer-reviewed publication','conference':'Conference paper'}[p['status']]+'</dd></dl><details><summary>BibTeX citation</summary><pre><code>'+H(bib)+'</code></pre></details><p class="source-line">Verified sources: '+ ' · '.join(f'<a href="{H(s)}">'+('arXiv' if 'arxiv.org' in s else 'ISTA repository' if 'ista.ac.at' in s else 'Publisher')+'</a>' for s in p['sources'])+'. Metadata checked '+H(p.get('metadata_checked','21 October 2026'))+'.</p></div><p class="back-link"><a href="/publications.html">← All publications</a></p>'
 write('publications/'+p['id']+'.qmd',front(p['title'],p['summary'],**{'body-classes':'publication-page','include-in-header':[{'file':'../assets/includes/'+p['id']+'.html'}]})+raw(body))
write('publications.bib','\n'.join(bibtex(p) for p in PUBS))
write('llms.txt','# Ragheed Alhyder\n\n> Theoretical physicist and postdoctoral researcher at the Institute of Science and Technology Austria (ISTA).\n\n## Main pages\n\n- [Home]('+BASE+'/): Scientific profile.\n- [Research]('+BASE+'/research.html): Four connected research directions.\n- [Publications]('+BASE+'/publications.html): Complete verified bibliography.\n- [CV]('+BASE+'/cv.html): Academic experience and education.\n\n## Bibliographic data\n\n- [JSON]('+BASE+'/data/publications.json): Authors, dates, status, abstracts, summaries, DOI, arXiv, licenses and verification sources.\n- [BibTeX]('+BASE+'/publications.bib): Downloadable citations.\n\nPublication pages distinguish published, accepted and preprint status. Abstract summaries are explicitly labeled. Do not infer a published journal version from a preprint. For verification dates, see individual publication pages.\n')
# CV uses verified biographical facts only.
cv='<p class="cv-lede">I came to many-body theory through experiment. At Laboratoire Kastler Brossel I worked on an ultracold lithium experiment; at Aarhus and ISTA I turned to models of quantum impurities, correlated matter, and molecular transport.</p><p><a class="button-link" href="assets/ragheed-alhyder-cv.pdf" download>Download academic CV (PDF)</a></p>'
sections=[('Academic experience',[
 ('Apr. 2023–present','Postdoctoral researcher','Lemeshko Group, Institute of Science and Technology Austria. I develop models of quasiparticles and molecular environments, from Bose polarons to chiral Josephson junctions.'),
 ('Jan. 2021–Mar. 2023','Postdoctoral researcher','Center for Complex Quantum Systems, Aarhus University. I worked on many-body theory for ultracold gases, including impurities in strongly correlated Bose systems.')]),
 ('Education',[
 ('2017–2020','PhD in Quantum Physics','Laboratoire Kastler Brossel, École normale supérieure, Paris. I worked on an ultracold lithium-6 experiment and studied impurity physics. Thesis: “Ultracold Fermi gases: Next generation experiment and impurity physics.” Supervisors: Frédéric Chevy and Christophe Salomon. Defended 4 December 2020.'),
 ('2016–2017','Master 2 in Quantum Physics','International Center for Fundamental Physics (ICFP), École normale supérieure, Paris.'),
 ('2015','Bachelor’s in Fundamental Physics','Sorbonne Université, Campus Pierre et Marie Curie, Paris.')])]
sections.extend([
 ('Fellowships and distinctions',[
  ('2024','APART-MINT Excellence Fellowship','Austrian Academy of Sciences. I lead a project on polarons in lead halide perovskites.'),
  ('2024','European Commission Seal of Excellence','Awarded to my MSCA Postdoctoral Fellowship proposal on polarons in lead halide perovskites.')]),
 ('Supervision and teaching',[
  ('Since 2024','Research supervision at ISTA','Lead a project on anharmonic electron–phonon interactions and co-supervise research on finite-momentum pairing and chiral Josephson junctions.'),
  ('2021','The Physics of Cold Atoms','Taught a 32-hour master’s course at Aarhus University.'),
  ('2018–2020','Undergraduate teaching','Led 172 hours of tutorials and lab classes in general physics, optics and thermodynamics at Sorbonne University.')])
])
for title,entries in sections:
 cv+=f'<section class="cv-section"><h2>{title}</h2><div>'
 for date,title,desc in entries:cv+=f'<div class="cv-entry"><span class="cv-date">{H(date)}</span><h3>{H(title)}</h3><p>{H(desc)}</p></div>'
 cv+='</div></section>'
cv+='<section class="cv-section"><h2>Selected publications</h2><div>'
for key,question in highlights:
 p=BY_ID[key];cv+=f'<div class="cv-entry"><span class="cv-date">{venue(p)}</span><h3><a href="publications/{key}.html">{H(p["title"])}</a></h3></div>'
cv+='</div></section><p><a href="publications.html">Full publication list and BibTeX</a></p>'
write('cv.qmd',front('Curriculum vitae','Academic experience, education and selected research contributions of theoretical physicist Ragheed Alhyder, with a downloadable PDF CV.')+raw(cv))
contact=f'<p class="page-lede">For scientific correspondence and research collaborations.</p><div class="contact-grid"><section><h2>Email</h2><p class="contact-email">{H(EMAIL)}</p><h2>Affiliation</h2><address>Ragheed Alhyder<br>Lemeshko Group<br>Institute of Science and Technology Austria (ISTA)<br>Am Campus 1<br>3400 Klosterneuburg, Austria</address></section><section><h2>Scientific profiles</h2>{profile_links()}</section></div>'
write('contact.qmd',front('Contact','Contact Ragheed Alhyder at ISTA: professional email, affiliation, ORCID, arXiv and institutional research profile.')+raw(contact))
# Keep the existing About URL useful, but out of navigation.
write('about.qmd',front('About Ragheed Alhyder','Ragheed Alhyder, theoretical physicist and postdoctoral researcher at ISTA.')+'I am a theoretical physicist in the [Lemeshko Group]('+GROUP+') at the Institute of Science and Technology Austria. My work connects quantum impurity physics, strongly correlated matter, molecular interfaces and quantum materials.\n\nExplore my [research](research.qmd), [publications](publications.qmd) and [academic CV](cv.qmd), or find my email on the [home page](index.qmd#contact-email).')
write('404.qmd',front('Page not found','The requested page could not be found.')+'The page may have moved. Return to the [home page](/) or browse the [publication list](/publications.html).')
# Deterministic Typst source; compile separately when CV content changes.
def typ(s):return s.replace('\\','\\\\').replace('#','\\#').replace('*','\\*').replace('_','\\_').replace('$','\\$').replace('[','\\[').replace(']','\\]')
pdf='''#set document(title: "Academic CV | Ragheed Alhyder", author: "Ragheed Alhyder")
#set page(paper: "a4", margin: (x: 22mm, y: 20mm), numbering: "1 / 1")
#set text(font: "Libertinus Serif", size: 10.5pt, fill: rgb("202e3a"))
#set par(leading: .65em)
#set heading(numbering: none)
#show heading.where(level: 1): set text(size: 17pt, fill: rgb("286c70"))
#show heading.where(level: 2): set text(size: 11.5pt)
#text(size: 30pt)[Ragheed Alhyder]
\nTheoretical physicist · Institute of Science and Technology Austria (ISTA)\n
ragheed.alhyder (at) ista.ac.at · #link("https://ragheedalhyder.github.io")[ragheedalhyder.github.io]\n
ORCID: #link("https://orcid.org/0000-0002-0853-0714")[0000-0002-0853-0714]
#line(length: 100%, stroke: .5pt + rgb("dadeda"))
'''
for title,entries in sections:
 pdf+='\n= '+title+'\n'
 for date,title,desc in entries:pdf+='\n*'+typ(date)+'* · *'+typ(title)+'*\n\n'+typ(desc)+'\n'
pdf+='\n\n\n= Selected publications\n'
for key,question in highlights:
 p=BY_ID[key];pdf+='\n*'+typ(p['title'])+'*\n'+typ(re.sub('<[^>]*>','',venue(p)))+' · #link("'+BASE+'/publications/'+key+'.html")[Publication]\n'

cv_changed=write('assets/cv.typ',pdf)
import subprocess
if cv_changed or not (ROOT/'assets/ragheed-alhyder-cv.pdf').exists():
 subprocess.run(['quarto', 'typst', 'compile', 'assets/cv.typ', 'assets/ragheed-alhyder-cv.pdf'], cwd=ROOT, check=True)
print(f'Generated {len(PUBS)} publication pages, bibliography, research, CV, contact and metadata.')
