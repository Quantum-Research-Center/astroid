# Research Projects

Edit `index.html` to update the research projects subpage. It is a content fragment; the build adds the shared book navigation, stylesheet, search, and reading controls.

The generated page is `web/dist/research-projects/index.html`, published at `/astroid/research-projects/` on GitHub Pages. Write links to book chapters and shared assets relative to the book root; the builder adjusts them for this subpage.

No project entries have been invented. Add links and project summaries to the directory as real research projects become available.

## Research-area atlas

The `<!-- RESEARCH MAP -->` placeholder in `index.html` is filled by `web/scripts/research_map.py`. Eight curated fields group the book chapters into research areas; chapter sections become searchable topic nodes. The map and text directory link directly to the corresponding chapters and sections. Edit `FIELDS` to change the research-area classification. No active projects are implied by the map.

`web/assets/research-map.js` adapts the Quantum Research Center topic graph under Apache-2.0, with pan/zoom, keyboard controls, field and detail filters, topic descriptions and reading links. It uses no external graph library.
