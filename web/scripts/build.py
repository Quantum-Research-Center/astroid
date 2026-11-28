#!/usr/bin/env python3
"""Build the web edition from the book's canonical LaTeX source."""
from pathlib import Path
import argparse, concurrent.futures, hashlib, html, json, re, shutil, subprocess, tempfile
from bs4 import BeautifulSoup
from research_map import render_map
ROOT=Path(__file__).resolve().parents[2]
WEB=ROOT/'web'; OUT=WEB/'dist'
SOURCE=ROOT/'Asteroid Research Encyclopedia.tex'

def clean_title(s):
    s=re.sub(r'\\\\\s*',' ',s)
    return re.sub(r'\\[a-zA-Z]+|[{}]','',s).strip()

def chapter_map(chapters):
    """Render a linked thematic tree, usable without JavaScript."""
    themes = [
        ('Foundations and populations', ('Asteroids as', 'Mathematical and', 'How Asteroid', 'Formation and', 'Populations and', 'Orbital and')),
        ('Observations and exploration', ('Astrometry and', 'Photometry and', 'Spectroscopy,', 'Radar,', 'Spacecraft Exploration', 'Returned Samples')),
        ('Physical properties and surfaces', ('Size,', 'Rotation and', 'Scattering,', 'Surface-Colour', 'Taxonomy,', 'Thermal Emission', 'Internal Thermal')),
        ('Evolution and interacting bodies', ('Collisions and', 'Rubble Piles', 'Binaries,', 'Active Asteroids')),
        ('Computation and inference', ('Numerical Methods', 'Statistical Inference', 'Reproducible Computational', 'From Observations')),
        ('Applications and open questions', ()),
    ]
    groups = [[] for _ in themes]
    for chapter in chapters:
        group = next((i for i, (_, prefixes) in enumerate(themes) if chapter['title'].startswith(prefixes)), len(themes)-1)
        groups[group].append(chapter)
    branches = []
    for (title, _), group in zip(themes, groups):
        if not group:
            continue
        nodes = ''.join(f'<li><a href="{c["slug"]}.html">{html.escape(c["title"])}</a></li>' for c in group)
        branches.append(f'<details class="map-branch" open><summary>{title}<span>{len(group)} chapters</span></summary><ul>{nodes}</ul></details>')
    return '''<section class="chapter-map" aria-labelledby="chapter-map-heading">
<div class="map-heading"><h2 id="chapter-map-heading">A map of the book</h2><button type="button" id="map-toggle" hidden>Collapse branches</button></div>
<p id="map-description">Follow a branch to explore related chapters. Select any chapter to start reading. These connections group topics rather than prescribe prerequisites.</p>
<nav class="map-tree" aria-label="Chapter graph" aria-describedby="map-description"><div class="map-root">Asteroid Research<small>Observations · models · evidence</small></div><div class="map-branches">'''+''.join(branches)+'''</div></nav></section>'''

def diagram(item):
    name, code=item
    target=OUT/'assets'/f'{name}.svg'
    if target.exists(): return
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)
        pre=r'''\documentclass[tikz,border=8pt]{standalone}
\usepackage{amsmath,amssymb,bm,pgfplots}
\usetikzlibrary{arrows.meta,calc,angles,quotes,positioning,shapes.geometric,fit,decorations.pathreplacing}
\pgfplotsset{compat=1.18,ydir/.style={y dir=#1}}
\definecolor{ChapterColor}{HTML}{1F4E79}
\definecolor{OrbitGray}{HTML}{6B7280}
\begin{document}
'''
        (p/'diagram.tex').write_text(pre+code+'\n\\end{document}\n')
        run=subprocess.run(['pdflatex','-interaction=nonstopmode','-halt-on-error','diagram.tex'],cwd=p,stdout=subprocess.PIPE)
        if run.returncode:
            raise RuntimeError(f'Diagram {name} failed: '+run.stdout.decode(errors='replace')[-1600:])
        subprocess.run(['pdftocairo','-svg',str(p/'diagram.pdf'),str(target)],check=True,stdout=subprocess.DEVNULL)

def build():
    OUT.mkdir(exist_ok=True); (OUT/'assets').mkdir(exist_ok=True)
    (OUT/'.nojekyll').touch()
    shutil.copy2(ROOT/'LICENSE',OUT/'LICENSE')
    shutil.copy2(WEB/'NOTICE',OUT/'NOTICE')
    for asset in (WEB/'assets').iterdir(): shutil.copy2(asset, OUT/'assets'/asset.name)
    source=SOURCE.read_text()
    source=re.sub(r'\\(?:url|href)\{[^}]*\}',lambda m:m[0].replace('%',r'\%'),source)
    # Strip LaTeX comments without swallowing escaped percent signs.
    source=re.sub(r'(?m)(?<!\\)%.*$','',source)
    matches=list(re.finditer(r'(?m)^\\chapter(?!\*)(?:\[[^\]]*\])?\{([^}]+)\}',source))
    chapters=[]; diagrams=[]
    for i,m in enumerate(matches):
        title=clean_title(m[1]); slug=f'{i+1:02d}-'+re.sub(r'[^a-z0-9]+','-',title.lower()).strip('-')
        content=source[m.end():matches[i+1].start() if i+1<len(matches) else source.index(r'\end{document}')]
        def picture(m):
            code=m[0]; name='diagram-'+hashlib.sha256(code.encode()).hexdigest()[:14]
            diagrams.append((name,code))
            return r'\includegraphics{assets/'+name+'.svg}'
        content=re.sub(r'\\begin\{tikzpicture\}.*?\\end\{tikzpicture\}',picture,content,flags=re.S)
        def bibliography(m):
            entries=re.split(r'\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}',m[1])
            return '\n\\section*{References}\n\\begin{enumerate}\n'+''.join(r'\item\hypertarget{bib-'+entries[j]+'}{} '+entries[j+1] for j in range(1,len(entries),2))+'\n\\end{enumerate}\n'
        content=re.sub(r'\\begin\{thebibliography\}\{[^}]*\}(.*?)\\end\{thebibliography\}',bibliography,content,flags=re.S)
        content=re.sub(r'\\cite[pt]?(?:\[[^\]]*\])?\{([^}]+)\}',lambda m:'['+', '.join(r'\hyperlink{bib-'+k.strip()+'}{'+k.strip()+'}' for k in m[1].split(','))+']',content)
        document='\\documentclass{book}\n\\begin{document}\n'+content+'\n\\end{document}'
        result=subprocess.run(['pandoc','-f','latex','-t','html5','--mathjax','--wrap=none'],input=document,text=True,capture_output=True)
        if result.returncode: raise RuntimeError(f'{title}: {result.stderr}')
        soup=BeautifulSoup(result.stdout,'html.parser')
        for img in soup.find_all('img'):
            caption=img.find_parent('figure')
            text=caption.find('figcaption').get_text(' ',strip=True) if caption and caption.find('figcaption') else 'Scientific diagram from the manuscript'
            img['alt']=text; img['loading']='lazy'
        for n,math in enumerate(soup.select('.math.display'),1):
            labels=re.findall(r'\\label\{([^}]+)\}',math.get_text())
            for label in labels:
                anchor=soup.new_tag('span',id=label)
                anchor['data-equation']=str(n)
                math.insert_before(anchor)
        sections=[{'title':h.get_text(' ',strip=True),'id':h.get('id',h.parent.get('id',''))} for h in soup.find_all('h1')]
        # Pandoc maps the book's sections to h1; reserve h1 for the chapter title.
        for h in soup.find_all(re.compile('^h[1-5]$')): h.name='h'+str(int(h.name[1])+1)
        chapters.append(dict(title=title,slug=slug,body=str(soup),sections=sections))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool: list(pool.map(diagram,dict(diagrams).items()))
    targets={}
    for c in chapters:
        for tag in BeautifulSoup(c['body'],'html.parser').find_all(id=True): targets.setdefault(tag['id'],c['slug']+'.html')
    for c in chapters:
        soup=BeautifulSoup(c['body'],'html.parser'); local={x['id'] for x in soup.find_all(id=True)}
        for a in soup.select('a[href^="#"]'):
            key=a['href'][1:]
            if key not in local and key in targets: a['href']=targets[key]+'#'+key
        for a in soup.select('a[data-reference]'):
            key=a.get('data-reference')
            dest=soup.find(id=key)
            if dest and dest.get('data-equation'): a.string='('+dest['data-equation']+')'
            elif dest:
                heading=dest if dest.name.startswith('h') else dest.find(re.compile('^h[1-6]$'))
                a.string=heading.get_text(' ',strip=True) if heading else 'diagram' if key.startswith('fig:') else key
        bib_numbers={x['id']:str(n) for n,x in enumerate(soup.select('[id^="bib-"]'),1)}
        for a in soup.select('a[href^="#bib-"]'):
            if a['href'][1:] in bib_numbers: a.string=bib_numbers[a['href'][1:]]
        c['body']=str(soup)
    nav=''.join(f'<li><a href="{c["slug"]}.html">{html.escape(c["title"])}</a></li>' for c in chapters)
    def page(title,body,current='index.html',toc='',pager=''):
        navigation=nav.replace(f'href="{current}"',f'aria-current="page" href="{current}"')
        projects_current='aria-current="page" ' if current=='research-projects/index.html' else ''
        markup = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(title)} · Asteroid Research</title><meta name="description" content="Asteroid Research: a structured guide to observing, modelling, and interpreting small bodies, by Mithilesh Kumar and Upasana Rai."><script>try{{document.documentElement.dataset.theme=localStorage.getItem('asteroid-theme')||'light'}}catch(e){{}}</script><link rel="stylesheet" href="assets/book.css"><script defer src="assets/book.js"></script><script>window.MathJax={{tex:{{inlineMath:[['\\\\(','\\\\)']],tags:'ams'}},options:{{skipHtmlTags:['script','noscript','style','textarea','pre','code']}}}};</script><script defer src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"></script></head><body><a class="skip-link" href="#main">Skip to content</a><aside class="sidebar" id="navigation"><a class="brand" href="index.html"><span class="orbit" aria-hidden="true">◉</span><span>Asteroid Research<small>A research handbook</small></span></a><label for="search">Search the book</label><input id="search" type="search" placeholder="Topics, concepts, equations…"><p id="search-status" role="status"></p><ol id="search-results" hidden></ol><nav aria-label="Book contents"><a class="overview" href="index.html">About this book</a><a class="overview" {projects_current}href="research-projects/index.html">Research Projects</a><p class="nav-label">Contents</p><ol class="chapters">{navigation}</ol></nav><a class="institution" href="https://quantumresearch.center">Quantum Research Center</a></aside><div class="book-body"><header class="toolbar"><button id="menu" aria-expanded="false" aria-controls="navigation">Contents</button><a href="index.html">Asteroid Research / Web edition</a><button id="font" aria-label="Increase reading text size">Aa</button><button id="theme" aria-label="Toggle dark mode">Dark mode</button><a href="book.pdf" download>PDF</a></header><div class="reading-layout"><main id="main" tabindex="-1">{body}{pager}</main><aside class="on-page" aria-label="On this page">{toc}</aside></div><footer>Asteroid Research · Mithilesh Kumar &amp; Upasana Rai<br>Web edition generated from the book manuscript. <a href="https://github.com/Quantum-Research-Center/quantumresearchcenter">Design reference</a></footer></div></body></html>'''
        if '/' in current:
            depth = len(Path(current).parts)-1
            soup = BeautifulSoup(markup, 'html.parser')
            if current=='research-projects/index.html': soup.body['class']=['research-page']
            for tag in soup.select('[href], [src]'):
                for attribute in ('href', 'src'):
                    url = tag.get(attribute, '')
                    if url and not url.startswith(('#', '/', 'https:', 'http:', 'mailto:', 'data:')):
                        tag[attribute] = '../'*depth + url
            return str(soup)
        return markup
    projects_body=(WEB/'research-projects'/'index.html').read_text().replace('<!-- RESEARCH MAP -->',render_map(chapters))
    projects_out=OUT/'research-projects'
    projects_out.mkdir(exist_ok=True)
    (projects_out/'index.html').write_text(page('Research Projects',projects_body,current='research-projects/index.html'))
    intro='''<div class="title-page"><p class="kicker">The web edition</p><h1>Asteroid Research</h1><p class="subtitle">A structured guide to observing, modelling, and interpreting small bodies</p><p class="byline">Mithilesh Kumar and Upasana Rai</p></div><p class="lead">From a point of light to a physical world: explore how observations, mathematical models, and experiments reveal the nature and history of asteroids.</p><div class="entry-links"><a class="primary" href="'''+chapters[0]['slug']+'''.html">Start reading</a><a href="book.pdf">Read the PDF</a><a href="research-projects/index.html">Research Projects</a></div>'''+chapter_map(chapters)
    (OUT/'index.html').write_text(page('Web edition',intro))
    for i,c in enumerate(chapters):
        toc='<p>On this page</p>'+''.join(f'<a href="#{html.escape(s["id"])}">{html.escape(s["title"])}</a>' for s in c['sections'])
        pager='<nav class="pager" aria-label="Chapter navigation">'
        for n,label in [(i-1,'Previous chapter'),(i+1,'Next chapter')]:
            if 0<=n<len(chapters): pager+=f'<a href="{chapters[n]["slug"]}.html"><small>{label}</small>{html.escape(chapters[n]["title"])}</a>'
        pager+='</nav>'
        body='<div class="title-page"><p class="kicker">Asteroid Research</p><h1>'+html.escape(c['title'])+'</h1></div>'+c['body']
        (OUT/(c['slug']+'.html')).write_text(page(c['title'],body,c['slug']+'.html',toc,pager))
    index=[]
    for c in chapters:
        soup=BeautifulSoup(c['body'],'html.parser')
        index.append(dict(title=c['title'],url=c['slug']+'.html',text=soup.get_text(' ',strip=True)))
    (OUT/'search.json').write_text(json.dumps(index,ensure_ascii=False))
    shutil.copy2(SOURCE,OUT/'book-source.tex')
    pdf=ROOT/'Asteroid Research Encyclopedia.pdf'
    if pdf.exists(): shutil.copy2(pdf,OUT/'book.pdf')
    print(f'Built {len(chapters)} chapters and {len(dict(diagrams))} diagrams in {OUT}')
if __name__=='__main__': build()
