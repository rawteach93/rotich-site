# rotich.co.ke

Personal site of Rotich Kiptum: photographer, storyteller and graphic designer.

## What's where

- `public/` is the live site. Vercel serves this folder as it is, with no build step (see `vercel.json`).
- `site/` holds the hand-written styles (`css/site.css`), the script (`js/site.js`), libraries (`js/vendor/`), fonts and every processed photo (`img/`).
- `tools/build.py` holds the page content (stories, roles, links) and writes the HTML.
- `tools/own.py` crops and resizes Rotich's own photos into `site/img/` and records them in `tools/images.json`.
- `tools/kenya.py` made `tools/kenya.json`, the Kenya outline for the field map (Natural Earth, public domain).

## Contact addresses

The addresses are never stored in this repository. The built pages carry placeholders, and Vercel's build step
(`node tools/inject.js public`, set in `vercel.json`) swaps in the real ones from the `SITE_EMAILS` environment
variable in the Vercel project: two addresses separated by a comma, the main one first. If it isn't set, the
address blocks are left out and the site still builds.

## Updating the site

1. Change content in `tools/build.py`, or styles and behaviour in `site/`.
2. Run `python3 -I tools/build.py`. It rewrites `public/` and two local check folders in `.build/` (not committed).
3. Commit and push. GitHub Actions (`.github/workflows/deploy.yml`) deploys every push to `main` to rotich.co.ke,
   using the `VERCEL_TOKEN` repository secret.

## Keeping it smooth

- Stacked story cards are drawn once and then only moved (`will-change`), and a card fully behind the next isn't drawn.
- Nothing full-screen animates on its own. The film grain is a still tile inside the backgrounds.
- The opening screen loads one photo. The camera's other frames load when someone uses it.
- The page's own files carry `?v=<hash>` in their address, so browsers keep them for a year and still get edits at once.
- If a visitor's machine can't keep up, `goLite()` in `site/js/site.js` switches to the browser's own scrolling.
