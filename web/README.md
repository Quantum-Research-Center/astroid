# Asteroid Research — web edition

The production target is GitHub Pages for `Quantum-Research-Center/astroid`:
https://quantum-research-center.github.io/astroid/ (available after the first successful deployment).

The web edition is generated from `../Asteroid Research Encyclopedia.tex`. Do not edit generated chapter HTML. The manuscript and its existing PDF are left unchanged.

The Research Projects subpage is maintained in [`research-projects/`](research-projects/README.md) and generated at `research-projects/index.html`. It is linked from the landing page and the shared sidebar.

The landing page includes a linked chapter graph with six collapsible topic branches. Every manuscript chapter appears once in the graph, including chapters with identical titles. The graph is generated with the book, uses relative chapter links, and remains navigable without JavaScript. New chapters with unclassified titles appear under Applications and open questions until assigned a theme in `chapter_map()`.

## Build and preview

Requires Python 3, Pandoc, and TeX Live with `pdflatex`, TikZ, PGFPlots and the standalone class, plus Poppler's `pdftocairo`.

```sh
python3 -m pip install -r web/requirements.txt
python3 web/scripts/build.py
python3 web/scripts/check.py
python3 -m http.server 8765 --directory web/dist
```

Open http://localhost:8765. The output is a portable static site; deploy the contents of `web/dist/` to any static host. Rebuilding reuses SVG diagrams identified by a hash of their LaTeX source. Delete `web/dist/` for a clean rebuild. Search needs HTTP serving, rather than opening files directly.

The build includes all numbered manuscript chapters, including the two existing chapters titled “Impacts and Planetary Defence”. Planning material before the first chapter is not part of the reader. The PDF download copies the existing PDF; compile the manuscript separately before rebuilding if you want a refreshed PDF.

Equations use MathJax 3 from jsDelivr, which requires a network connection; the underlying TeX remains available as readable text when it cannot load. Search, themes, navigation, and diagrams are served locally with the site. The original LaTeX source is included as `book-source.tex`.

## GitHub Pages deployment

The repository's `.github/workflows/pages.yml` builds and checks the web edition on pull requests and pushes to `main`. Successful pushes to `main` also deploy `web/dist/` to GitHub Pages. The workflow can also be run manually from the Actions tab on `main`.

For the initial setup, open the repository's **Settings → Pages** and set **Source** to **GitHub Actions**. Commit and push the web edition and workflow to `main`. No generated HTML needs to be committed. The workflow installs Pandoc, TeX Live, Poppler, and the Python dependencies automatically.

All internal assets, chapter links, and search requests use relative URLs, so the `/astroid/` project path works without a custom domain or URL rewriting. Only the built web directory is published; manuscript build logs and auxiliary files stay out of the website.

## Design and licensing

Typography, layout, light/dark palette, and reading controls follow [Quantum Research Center](https://github.com/Quantum-Research-Center/quantumresearchcenter), licensed under Apache-2.0. The stylesheet adapts its design tokens; the chapter reader and build scripts are specific to this book. The Cormorant Garamond wordmark font is included under the SIL Open Font License in `assets/Cormorant-OFL.txt`.

`.openai/hosting.json` retains the earlier private Sites preview identity. GitHub Pages does not use it; the GitHub Actions workflow is the production publishing path.
