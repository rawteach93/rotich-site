"""Add Rotich's own photos to the site: portraits (hero frames and light-table prints) and tear sheets.
Run: python3 -I own.py <uploads-dir> <site-img-dir> <images.json> <tears.json>
Portraits merge into images.json beside the stand-ins (same record shape, licence 'own', no credit).
Tear sheets go to tears.json and are kept small, so a page reads as a page, not as an article to read."""
import json, sys
from PIL import Image, ImageOps, ImageStat

UP, OUT, JS, TJ = sys.argv[1:5]

# slug: (upload, crop box in pixels of the upright image or None, alt text, meter grid for the viewfinder?)
OWN = {
    'me-bw-canon': ('a7ecfbe7-image.jpg', (77, 0, 1223, 917), 'Rotich in black and white, smiling over his Canon', True),
    'me-flash': ('c41cb487-image.jpg', (0, 385, 1717, 2102), 'Rotich at an outdoor event with his camera and flash', True),
    'me-blazer': ('ea7460cd-image.jpg', (0, 242, 1440, 1682), 'Rotich in a navy check blazer and blue-tinted glasses', True),
    'me-desk': ('5332bbb2-image.jpg', (0, 143, 1440, 1583), 'Rotich at his desk in a pink football shirt, chin on his fist', True),
    'me-forest': ('669388a2-image.jpg', (0, 402, 1449, 1851), 'Rotich in a sand T-shirt and sunglasses among trees', True),
    'me-pitch': ('a664740b-image.jpg', (0, 250, 1159, 1988), 'Rotich pitchside in a navy suit, camera in hand', False),
    'me-car': ('916db298-image.jpg', None, 'Rotich in black and white, smiling from a car window', False),
    'me-selfie': ('d791c32a-image.jpg', (0, 296, 1290, 2016), 'Rotich in sunglasses and a white T-shirt, close up', False),
}
TEARS = {  # slug: (upload, longest edge kept)
    'pd-goats': ('9eedb334-image.png', 700),
    'pd-avocado': ('01799d11-image.png', 700),
    'nation-feature': ('c0e41fd6-image.webp', 560),
}


def upright(path):
    im = ImageOps.exif_transpose(Image.open(path))
    if im.mode in ('RGBA', 'LA', 'P'):
        im = im.convert('RGBA')
        bg = Image.new('RGB', im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[-1])
        return bg
    return im.convert('RGB')


recs = json.load(open(JS))
for slug, (f, box, alt, grid) in OWN.items():
    src = upright(f'{UP}/{f}')
    if box:
        src = src.crop(box)
    w, h = src.size
    rec = {'alt': alt, 'by': None, 'page': None, 'licence': 'own'}
    for tag, edge, q in (('l', 1600, 80), ('m', 720, 74)) + ((('s', 168, 74),) if grid else ()):  # s: the front page's thumbnails
        im = src.copy()
        im.thumbnail((edge, edge), Image.LANCZOS)
        im.save(f'{OUT}/{slug}-{tag}.webp', 'WEBP', quality=q, method=4)
        rec[tag] = [im.width, im.height]
    rec['tone'] = '#%02x%02x%02x' % src.resize((1, 1), Image.BOX).getpixel((0, 0))
    g = src.convert('L')
    rec['lum'] = round(ImageStat.Stat(g.resize((64, 40), Image.BOX)).mean[0] / 255, 3)
    if grid:  # 32 x 20 luminance cells, base-36 digits, same as the stand-ins
        rec['grid'] = ''.join('0123456789abcdefghijklmnopqrstuvwxyz'[min(35, round(v / 255 * 35))] for v in g.resize((32, 20), Image.BOX).getdata())
    recs[slug] = rec
    print(f'{slug:<12} crop {w}x{h} -> l {rec["l"]} m {rec["m"]} lum {rec["lum"]}')
json.dump(recs, open(JS, 'w'), indent=1)

tears = {}
for slug, (f, edge) in TEARS.items():
    im = upright(f'{UP}/{f}')
    im.thumbnail((edge, edge), Image.LANCZOS)
    im.save(f'{OUT}/{slug}.webp', 'WEBP', quality=82, method=4)
    tears[slug] = [im.width, im.height]
    print(f'{slug:<14} {im.width}x{im.height}')
json.dump(tears, open(TJ, 'w'), indent=1)

# Link preview for social sharing: 1200 x 630 from the black-and-white Canon portrait
og = upright(f'{UP}/a7ecfbe7-image.jpg').crop((0, 24, 1481, 801)).resize((1200, 630), Image.LANCZOS)
og.save(f'{OUT}/og.jpg', 'JPEG', quality=84, optimize=False, progressive=True)
print('og.jpg 1200x630')
