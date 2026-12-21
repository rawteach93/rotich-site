"""Make a lighter copy of public/ for uploading straight to Vercel, where each file must stay under 48 KB.
Libraries and fonts come from public CDNs (as in the private preview), text is minified, and photos are
re-encoded at the largest size and quality that fit. Only needed while Vercel can't deploy from the repository.
Run: python3 -I tools/slim.py /path/to/terser"""
import base64, hashlib, io, json, re, shutil, subprocess, sys
from pathlib import Path
from PIL import Image

REPO = Path(__file__).resolve().parents[1]
PUB, OUT = REPO / 'public', REPO / '.build' / 'slim'
WEB = OUT / 'public'  # same layout as the repository: the site in public/, the build step in tools/
TERSER = sys.argv[1]
LIMIT = 48 * 1024
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">\n<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Geist:wght@100..900&family=Geist+Mono:wght@100..900&family=Newsreader&display=swap">')
CDN = {'gsap': 'gsap@3.15.1/dist/gsap.min.js', 'ScrollTrigger': 'gsap@3.15.1/dist/ScrollTrigger.min.js', 'SplitText': 'gsap@3.15.1/dist/SplitText.min.js',
       'Flip': 'gsap@3.15.1/dist/Flip.min.js', 'Draggable': 'gsap@3.15.1/dist/Draggable.min.js', 'InertiaPlugin': 'gsap@3.15.1/dist/InertiaPlugin.min.js', 'lenis': 'lenis@1.3.29/dist/lenis.min.js'}

if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir(parents=True)
(WEB / 'css').mkdir(parents=True); (WEB / 'img').mkdir()

# page: libraries and fonts from CDNs, indentation dropped
page = (PUB / 'index.html').read_text()
for k, v in CDN.items():
    page = page.replace(f'<script src="js/vendor/{k}.min.js"></script>', f'<script src="https://cdn.jsdelivr.net/npm/{v}"></script>')
page = page.replace('<link rel="preload" href="fonts/geist.woff2" as="font" type="font/woff2" crossorigin>', FONTS)
assert 'js/vendor' not in page and 'fonts/' not in page
page = re.sub(r'\n[ \t]+', '\n', page)
page = re.sub(r'\n{2,}', '\n', page)
page = re.sub(r'>\s*\n\s*<', '><', page)  # newlines between tags only; the layouts are flex and grid, so these spaces never show
# page data and the viewfinder's frames move into a small script file, which site.js reads first
import html as _html
m = re.search(r'<script type="application/json" id="site-data">(.*?)</script>', page, re.S)
f = re.search(r' data-frames="([^"]*)"', page)
assert m and f
(WEB / 'js').mkdir(exist_ok=True)
(WEB / 'js/data.js').write_text('window.__SITE_DATA=' + m.group(1) + ';\nwindow.__FRAMES=' + _html.unescape(f.group(1)) + ';\n')
page = page.replace(m.group(0), '<script src="js/data.js"></script>').replace(f.group(0), '')


lost = (PUB / '404.html').read_text().replace('<link rel="stylesheet" href="/css/site.css">', FONTS + '\n<link rel="stylesheet" href="/css/site.css">\n<link rel="stylesheet" href="/css/site-2.css">')
(WEB / '404.html').write_text(lost)
for f in ('favicon.svg', 'robots.txt', 'sitemap.xml'):
    shutil.copy(PUB / f, WEB / f)

# styles: no self-hosted fonts, comments and spare whitespace gone (calc() spacing left alone)
css = (PUB / 'css/site.css').read_text()
css = re.sub(r'@font-face \{[^}]*\}\n', '', css)
css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
css = re.sub(r'\s+', ' ', css)
css = re.sub(r'\s*([{};,])\s*', r'\1', css)
css = css.replace(';}', '}').strip()
# two halves, split where no block is open, so the cascade order is unchanged
depth, cut = 0, None
for i, ch in enumerate(css):
    depth += (ch == '{') - (ch == '}')
    if ch == '}' and depth == 0 and i >= len(css) // 2:
        cut = i + 1
        break
(WEB / 'css/site.css').write_text(css[:cut])
(WEB / 'css/site-2.css').write_text(css[cut:])
page = page.replace('<link rel="stylesheet" href="css/site.css">', '<link rel="stylesheet" href="css/site.css"><link rel="stylesheet" href="css/site-2.css">')
assert 'css/site-2.css' in page
(WEB / 'index.html').write_text(page)

# script: minified with terser
subprocess.run([TERSER, str(PUB / 'js/site.js'), '-c', '-m', '-o', str(WEB / 'js/site.js')], check=True)

# photos: keep the file name and format, shrink only what is over the limit
report = []
for f in sorted((PUB / 'img').iterdir()):
    dst = WEB / 'img' / f.name
    if f.stat().st_size <= LIMIT:
        shutil.copy(f, dst)
        continue
    src = Image.open(f).convert('RGB')
    fmt = 'JPEG' if f.suffix == '.jpg' else 'WEBP'
    opts = {'method': 6} if fmt == 'WEBP' else {'optimize': True, 'progressive': True}
    # Score each size and quality that fits: bigger is better, but low quality costs more than a few pixels
    weight = {80: 1.0, 74: 1.0, 68: .96, 62: .9, 56: .8, 50: .68}
    done, best = None, 0
    for edge in (1400, 1300, 1200, 1100, 1000, 900, 840, 780, 720, 660, 600, 540):
        im = src.copy()
        im.thumbnail((edge, edge), Image.LANCZOS)
        if max(im.size) * 1.0 <= best:
            break  # nothing smaller can beat what we have
        for q in (80, 74, 68, 62, 56, 50):
            b = io.BytesIO()
            im.save(b, fmt, quality=q, **opts)
            if b.tell() <= LIMIT:
                score = max(im.size) * weight[q]
                if score > best:
                    best, done = score, (im.size, q, b.getvalue())
                break
    assert done, f.name
    dst.write_bytes(done[2])
    report.append(f'{f.name}: {src.size[0]}x{src.size[1]} -> {done[0][0]}x{done[0][1]} q{done[1]}')

# the same Vercel config and build step as the repository, so Vercel adds the contact addresses here too
shutil.copy(REPO / 'vercel.json', OUT / 'vercel.json')
(OUT / 'tools').mkdir()
shutil.copy(REPO / 'tools/inject.js', OUT / 'tools/inject.js')

files = sorted(p for p in OUT.rglob('*') if p.is_file())
big = [p for p in files if p.stat().st_size > LIMIT]
assert not big, big
print('\n'.join(report))
print(len(files), 'files,', round(sum(p.stat().st_size for p in files) / 1024), 'KB; largest',
      max(files, key=lambda p: p.stat().st_size).relative_to(OUT), max(p.stat().st_size for p in files) // 1024, 'KB')

# upload manifest: raw SHA-1 and size for Vercel, and a base64 copy of each file (with its SHA-256) for the upload call
B64 = REPO / '.build' / 'b64'
if B64.exists():
    shutil.rmtree(B64)
B64.mkdir()
manifest = []
for p in files:
    raw = p.read_bytes()
    rel = p.relative_to(OUT).as_posix()
    enc = base64.b64encode(raw)
    bp = B64 / (rel.replace('/', '__') + '.b64')
    bp.write_bytes(enc)
    manifest.append(dict(file=rel, sha=hashlib.sha1(raw).hexdigest(), size=len(raw), b64=str(bp), b64sha256=hashlib.sha256(enc).hexdigest(), b64len=len(enc)))
(REPO / '.build' / 'upload.json').write_text(json.dumps(manifest, indent=1))
print('manifest:', len(manifest), 'files; largest base64', max(m['b64len'] for m in manifest) // 1024, 'KB')
