"""Resize stand-in photos into site/img and record size, colour and luminance data.
Usage: python3 -I images.py <photo-library-dir> <site-img-dir> <out-json>"""
import json, sys, math
from PIL import Image, ImageStat

LIB, OUT, JS = sys.argv[1], sys.argv[2], sys.argv[3]
PICKS = {  # slug: (library id, credit kept from manifest)
 'barber-clips':'m116671061','barber-curls':'m116533190','barber-nape':'m116671231','barber-comb':'m116670884',
 'barber-lift':'m116670878','barber-sections':'m116670517','barber-beard':'m116671235','barber-chairs':'m115202838',
 'port-diagonal':'m61637764','port-grid':'m61720823','port-terminal':'m62282673','port-quay':'m62364438',
 'port-cranes':'m53345212','port-ship':'m62118092','port-rows':'m62282733',
 'moor-path':'m62104435','moor-boardwalk':'m62070952','moor-trail':'m62197902','moor-track':'m61701747',
 'moor-boulders':'m62189504','moor-road':'m108358720','moor-valley':'m111881197','moor-peaks':'m43752960',
 'coffee-beans':'m61713130','coffee-pourover':'m58799075','coffee-espresso':'m99398570','coffee-filter':'m61874604',
 'coffee-milk':'m61713885','coffee-kettle':'m61716997',
 'make-rule':'m61683431','make-sand':'m61684689','make-mark':'m61681532','make-thread':'m61847014',
 'make-machine':'m58901462','make-shop':'m61684273','make-gild':'m162973523',
 'flower-stall':'m61808808','flower-market':'m61810454','flower-roses':'m61778311','flower-tulips':'m61807491',
}
GRID = {'barber-clips','port-ship','moor-path','coffee-beans','make-rule','flower-stall'}  # hero frames get a meter grid
idx = {i['id']: i for i in json.load(open(LIB + '/photos.json'))['photos']}
out = {}
for slug, pid in PICKS.items():
    it = idx[pid]
    src = Image.open(LIB + '/' + it['files'][-1]['file']).convert('RGB')
    w, h = src.size
    rec = {'alt': it['alt'], 'by': it['by'], 'page': it['page'], 'licence': it['licence']}
    for tag, edge, q in (('l', 1600, 76), ('m', 720, 72)):
        im = src.copy()
        im.thumbnail((edge, edge), Image.LANCZOS) if w < h else im.thumbnail((edge, 10_000), Image.LANCZOS)
        im.save(f'{OUT}/{slug}-{tag}.webp', 'WEBP', quality=q, method=4)
        rec[tag] = [im.width, im.height]
    tiny = src.resize((1, 1), Image.BOX).getpixel((0, 0))
    rec['tone'] = '#%02x%02x%02x' % tiny
    g = src.convert('L')
    rec['lum'] = round(ImageStat.Stat(g.resize((64, 40), Image.BOX)).mean[0] / 255, 3)
    if slug in GRID:   # 32 x 20 luminance cells, base-36 digits 0..z (0..35)
        cells = g.resize((32, 20), Image.BOX)
        rec['grid'] = ''.join('0123456789abcdefghijklmnopqrstuvwxyz'[min(35, round(v / 255 * 35))] for v in cells.getdata())
    out[slug] = rec
    print(f"{slug:<16} {rec['l']} {rec['m']} {rec['tone']} lum={rec['lum']}")
json.dump(out, open(JS, 'w'), indent=1)
