"""Generate the asteroid research atlas from the book's chapters and sections."""
import html
import json
from bs4 import BeautifulSoup

FIELDS = [
    ('Observations and measurement', 'How telescope measurements constrain asteroid positions, brightness, spectra, and geometry.', ('Astrometry', 'Photometry', 'Spectroscopy', 'Radar,')),
    ('Dynamics and populations', 'Orbits, spin states, population structure, and the selection effects that shape catalogues.', ('Populations', 'Orbital', 'Rotation', 'Binaries')),
    ('Surfaces and composition', 'Surface materials and processes inferred from scattering, colour, mineralogy, and meteorites.', ('Scattering', 'Surface-Colour', 'Taxonomy')),
    ('Interiors and physical properties', 'Size, mass, density, thermal behaviour, and the mechanics of asteroid interiors.', ('Size,', 'Thermal Emission', 'Internal Thermal', 'Rubble Piles')),
    ('Origins and evolution', 'Formation, collisions, families, and activity across the history of small bodies.', ('Formation', 'Collisions', 'Active Asteroids')),
    ('Computation and inference', 'Mathematical foundations, uncertainty, numerical verification, and reproducible scientific inference.', ('Mathematical', 'How Asteroid', 'Numerical', 'Statistical', 'Reproducible', 'From Observations')),
    ('Exploration and samples', 'Spacecraft observations, returned samples, and comparisons between individual asteroid case studies.', ('Spacecraft', 'Returned Samples', 'Comparative', 'Asteroids as')),
    ('Planetary defence and applications', 'Impact risk, mitigation, engineering feasibility, and the design of future research.', ('Impacts', 'Resources', 'Open Problems')),
]

def render_map(chapters):
    nodes=[dict(id='asteroid-research',label='Asteroid research',parent=None,branch='Asteroid research',description='Explore asteroid science from broad research fields to the questions and methods covered in the book.')]
    grouped=[[] for _ in FIELDS]
    for chapter in chapters:
        field=next((i for i,(_,_,prefixes) in enumerate(FIELDS) if chapter['title'].startswith(prefixes)),7)
        grouped[field].append(chapter)
    directory=[]
    for i,((label,description,_),group) in enumerate(zip(FIELDS,grouped)):
        field_id=f'field-{i+1}'
        nodes.append(dict(id=field_id,label=label,parent=nodes[0]['id'],branch=label,description=description))
        directory.append(f'<details><summary>{html.escape(label)}</summary>')
        for chapter in group:
            chapter_id='area-'+chapter['slug']
            chapter_href=chapter['slug']+'.html'
            soup=BeautifulSoup(chapter['body'],'html.parser')
            first=soup.find('p')
            description=first.get_text(' ',strip=True) if first else 'Explore this research area in the associated book chapter.'
            nodes.append(dict(id=chapter_id,label=chapter['title'],parent=field_id,branch=label,description=description,href=chapter_href))
            directory.append(f'<details><summary>{html.escape(chapter["title"])}</summary><p><a href="{chapter_href}" data-topic="{chapter_id}">Explore this research area</a></p><ul>')
            for j,section in enumerate(chapter['sections']):
                if section['title'].lower() in ('references','bibliography'): continue
                node_id=f'{chapter_id}-topic-{j+1}'
                target=soup.find(id=section['id'])
                paragraph=target.find_next('p') if target else None
                # Do not borrow a paragraph from a later section.
                text=paragraph.get_text(' ',strip=True) if paragraph and paragraph.find_previous('h2') is not None and paragraph.find_previous('h2').get('id')==section['id'] else f'{section["title"]} is explored in {chapter["title"]}.'
                href=chapter_href+'#'+section['id']
                nodes.append(dict(id=node_id,label=section['title'],parent=chapter_id,branch=label,description=text,href=href))
                directory.append(f'<li><a href="{html.escape(href)}" data-topic="{node_id}">{html.escape(section["title"])}</a></li>')
            directory.append('</ul></details>')
        directory.append('</details>')
    assert len({node['id'] for node in nodes})==len(nodes)
    data=json.dumps(nodes,ensure_ascii=False).replace('<','\\u003c')
    return '''<section class="research-atlas" aria-labelledby="atlas-heading">
<div class="atlas-intro"><div><h2 id="atlas-heading">Map of asteroid research</h2><p>Follow a field into its research areas, questions, and methods.</p></div><p id="atlas-map-count"></p></div>
<div class="atlas-workspace"><aside class="atlas-explorer" aria-label="Explore asteroid research">
<label for="atlas-search">Find a research topic</label><input id="atlas-search" type="search" placeholder="Try light curves, thermal, uncertainty…" autocomplete="off">
<label for="atlas-branch">Research field</label><select id="atlas-branch"><option value="">All fields</option></select>
<label for="atlas-depth">Level of detail</label><select id="atlas-depth"><option value="3">All research topics</option><option value="2">Fields and research areas</option><option value="1">Main fields</option></select>
<p id="atlas-results-status" role="status"></p><div id="atlas-results" class="atlas-results" aria-label="Matching topics"></div>
<div class="atlas-legend"><p class="kicker">Research fields</p><div id="atlas-legend"></div></div>
</aside><section class="atlas-graph-panel" aria-label="Interactive research map">
<p class="atlas-graph-heading">Asteroid research · Fields, areas, and topics</p>
<canvas id="atlas-graph" tabindex="0" aria-label="Asteroid research graph. Drag to pan, scroll to zoom. Arrow keys pan, plus and minus zoom, and Home fits the graph. Use search or the text directory to select a topic."></canvas>
<div class="atlas-graph-controls"><button id="atlas-zoom-in" aria-label="Zoom in" type="button">+</button><button id="atlas-zoom-out" aria-label="Zoom out" type="button">−</button><button id="atlas-fit" type="button">Fit graph</button></div>
<p class="atlas-graph-help">Drag to explore · Scroll to zoom · Select a topic</p>
</section><aside id="atlas-detail" class="atlas-detail" aria-label="Selected research topic" aria-live="polite"></aside></div>
<p class="atlas-note">Connections group broader fields into narrower topics; they are not prerequisites. Topics and reading links are drawn from the book. This is a research-area map, not a list of active projects.</p>
<details class="atlas-directory"><summary>Browse the research topic directory</summary><p>All areas and reading links are available here, with or without JavaScript.</p>'''+''.join(directory)+'''</details>
<noscript><p>The interactive graph requires JavaScript. Use the research topic directory above to browse every topic and open its chapter.</p></noscript>
<script id="atlas-topic-data" type="application/json">'''+data+'''</script>
<script defer src="assets/research-map.js"></script></section>'''
