# Website

The static landing page for Qivot: `index.html`, the docs page `docs.html` and `company-facts.html`, with `styles.css`, `docs.css`,
`facts.css` and their scripts
(`script.js`, `terminal.js`, `bloch-sphere.js`, `quotes.js`, `story.js`, `theme.js`, `clocks.js`, `docs.js`, `facts.js`) the portrait data in
`portraits/` the tab icon `favicon.svg` and the university logos in `logos/` (from Wikimedia Commons
and Wikipedia, where Waterloo's logo is marked fair use; York's logo is public domain on Commons, with a
`viewBox` added so it scales).
`site-config.js` holds the outbound links and must stay free of secrets.

The site is independent of the Python package: it has no build step, is never included in
the built wheel or sdist, and is not covered by the product gates in `CLAUDE.md`.

Preview it locally from the repository root:

```bash
python3 -m http.server 8765 --bind 127.0.0.1 --directory site
```

Then open http://127.0.0.1:8765/.

This section moved here from the repository's `README.md` in R1b, when the README was
rewritten for users of the package.
