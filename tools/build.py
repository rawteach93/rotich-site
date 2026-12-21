"""Render the site from the content below, site/ (styles, script, fonts, photos) and the JSON in tools/.
Run from anywhere: python3 -I tools/build.py
Writes three versions of the same page:
  public/          what Vercel serves at rotich.co.ke (only finished sections, no notes to Rotich, only files it uses)
  .build/full/     every section, including stand-ins, for checking locally
  .build/preview/  the full page with libraries and fonts from public CDNs, for the private Claude preview
Every section is static HTML, so the page reads without script; site.js only enhances it."""
import hashlib, json, html, re, shutil, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SITE = REPO / 'site'
TOOLS = REPO / 'tools'
IMG = json.loads((TOOLS / 'images.json').read_text())
MODE = 'full'  # or 'public'; set per render below
CLAUDE_SEARCH = '<meta name="claude:search" content="Personal portfolio and CV website of Rotich Kiptum, a Nairobi photographer, documentary storyteller and graphic designer. Field stories he documented across Kenya, shown as press clippings and TV reports on a light table with a map of Kenya, plus a contact sheet under a magnifying loupe, a before and after edit, design work, places worked, training and contact details. Camera viewfinder hero, smooth scrolling, camera-like motion and sound. A photography portfolio, CV site or personal website.">'
E = lambda s: html.escape(str(s), quote=True)

NAME = 'Rotich Kiptum'
LEGAL_NAME = 'George Kiptum Rotich'  # only in the structured data, so people searching the CV name still find the site
# Contact addresses are never stored here. The page carries placeholders, and tools/inject.js swaps in the real
# addresses when Vercel builds the site, from the SITE_EMAILS environment variable Rotich set in the Vercel project.
# Everything that shows an address is wrapped in <!--email--> markers, so it can be left out if the variable is missing.
EMAILS = ['{{EMAIL_1}}', '{{EMAIL_2}}']
EMAIL = EMAILS[0]
SITE_URL = 'https://rotich.co.ke'
KE = json.loads((TOOLS / 'kenya.json').read_text())  # from kenya.py: Natural Earth outline, lon/lat frame
TEARS = json.loads((TOOLS / 'tears.json').read_text())  # from own.py: newspaper pages, kept small
NATION = dict(url='https://nation.africa/kenya/business/enterprise/surviving-in-the-shaky-creative-industry-of-design-4515736',
              head='Surviving in the shaky creative industry of design', paper='Daily Nation', date='6 February 2024', by='Peter Changtoek',
              dek='A profile of how I started Jewel Films Digital on my own in 2021 and grew it into a small team.')

SOCIAL = [  # from the CVs and LinkedIn
    ('Instagram', 'https://www.instagram.com/raw_teach/'),
    ('LinkedIn', 'https://www.linkedin.com/in/georgerotich/'),
    ('Behance', 'https://www.behance.net/raw_teach'),
    ('X', 'https://x.com/raw_teach'),
    ('GuruShots', 'https://gurushots.com/Rotich_Kiptum/photos'),
    ('Jewel Films', 'https://www.jewelfilms.co.ke'),
]

# Where the field stories were documented. Label offsets are in map units (60 per degree).
PINS = {
    'nairobi': dict(lat=-1.2921, lon=36.8219, label='Nairobi', dx=-15, dy=6, anchor='end'),
    'samburu': dict(lat=1.0968, lon=36.6982, label='Samburu', dx=-15, dy=6, anchor='end'),
    'isiolo': dict(lat=0.3546, lon=37.5822, label='Isiolo', dx=-15, dy=-4, anchor='end'),
    'kinna': dict(lat=0.3167, lon=38.2000, label='Kinna', dx=15, dy=-4, anchor='start'),
    'mukurweini': dict(lat=-0.5606, lon=37.0483, label='Mukurwe-ini', dx=15, dy=10, anchor='start'),
}

# Published work: each story as it ran. Headlines are the publishers' own; deks are mine.
# Piece positions (x, y, width as % of the board), tilt in degrees, d = parallax depth.
PUBLISHED = [
    dict(id='pub-isiolo', pin='isiolo', title='From charcoal to goats', place='Kiwanja, Isiolo County', year='2026',
         dek='Women in Kiwanja, Isiolo, have swapped charcoal burning for keeping and trading goats, saving together through village savings groups.',
         tv_line='Goats, not charcoal',
         pieces=[
             dict(kind='web', outlet='The Standard', domain='standardmedia.co.ke', by='Nanjinia Wamuswa',
                  head="From charcoal to goats: How goats are changing Isiolo's women's lives",
                  url='https://www.standardmedia.co.ke/business/enterprise/article/2001553988/from-charcoal-to-goats-how-goats-are-changing-isiolos-womens-lives',
                  x='4%', y='9%', w='47%', r=-2.5, d=1),
             dict(kind='print', outlet='People Daily', sheet='pd-goats', date='Mon 27 Jul 2026', page='13', by='Kwach Wakhisi',
                  head='How goat trading is enriching the lives of Isiolo women',
                  url='https://epaper.peopledaily.digital/html5/reader/production/default.aspx?pubname=&edid=2db16918-462d-4409-8583-dce108ef61b3&pnum=13',
                  x='47%', y='4%', w='49%', r=2, d=1.6),
             dict(kind='tv', outlet='KTN News', url='https://www.youtube.com/watch?v=qY3Vg4XUPeo', x='4%', y='59%', w='31%', r=-2.5, d=2.2),
             dict(kind='tv', outlet='KBC Channel 1', url='https://www.youtube.com/watch?v=wUkPo4yGASI', x='35%', y='55%', w='31%', r=1.5, d=1.4),
             dict(kind='tv', outlet='Bruno Mutunga TV', url='https://www.youtube.com/watch?v=eG8am1-2kWk', x='66%', y='60%', w='31%', r=3, d=2.6),
         ]),
    dict(id='pub-mukurweini', pin='mukurweini', title='A second life for rejected avocados', place='Mukurwe-ini, Nyeri County', year='2026',
         dek='Patrick Mutahi turns rejected avocados into oil, giving farmers in Nyeri a market for fruit that once went to waste.',
         pieces=[
             dict(kind='print', outlet='People Daily', sheet='pd-avocado', date='Sat 5 Sep 2026', page='13', by='Kwach Wakhisi',
                  head='Entrepreneur’s quest to help avocado farmers',
                  url='https://edition.pagesuite.com/html5/reader/production/default.aspx?pubname=&edid=e04489c7-cf0b-43cc-9f94-5b41c5cc54a1&pnum=13',
                  x='40%', y='4%', w='56%', r=2, d=1.6),
             dict(kind='web', outlet='The Star', domain='the-star.co.ke', date='8 Sep 2026', by='Perpetua Etyang',
                  head='From farm waste to wealth: How an entrepreneur is turning rejected avocados into oil',
                  url='https://www.the-star.co.ke/news/big-read/2026-09-08-how-an-entrepreneur-is-turning-rejected-avocados-into-oil',
                  x='4%', y='40%', w='44%', r=-2.5, d=1),
             dict(kind='web', outlet='Justice Gauge', domain='justicegauge.com', date='9 Oct 2026',
                  head='The man giving Nyeri farmers a new reason to grow avocados',
                  url='https://justicegauge.com/news/the-man-giving-nyeri-farmers-a-new-reason-to-grow-avocados',
                  x='45%', b='6%', w='46%', r=1.5, d=2.1),
         ]),
    dict(id='pub-samburu', pin='samburu', title='Homesteads that became markets', place='Samburu County', year='2026',
         dek='Pastoralists in Samburu are turning their own homesteads into centres where livestock is gathered for sale.',
         pieces=[
             dict(kind='web', outlet='The Star', domain='the-star.co.ke', date='1 Dec 2026', by='Agatha Ngotho',
                  head='Pastoralists turn homesteads into livestock aggregation centres',
                  url='https://the-star.co.ke/counties/north-eastern/2026-12-01-pastoralists-turn-homesteads-into-livestock-aggregation-centres',
                  x='0', y='0', w='76%', r=-2, d=1.3),
         ]),
    dict(id='pub-kinna', pin='kinna', title='Rebuilding in Kinna', place='Kinna, Isiolo County', year='2026',
         dek='Women who survived gender-based violence in Kinna are rebuilding their lives through climate-smart farming and a savings cooperative.',
         pieces=[
             dict(kind='web', outlet='Nation', domain='nation.africa',
                  head='GBV survivors rebuild their lives through climate-smart farming',
                  url='https://nation.africa/kenya/business/seeds-of-gold/gbv-survivors-rebuild-their-lives-through-climate-smart-farming-11091082',
                  x='0', y='0', w='76%', r=2, d=1.3),
         ]),
    dict(id='pub-dairy', pin=None, title='Dairy farmers, banked', place='Kenya', year='2026',
         dek='Heifer International, KCB and Mastercard joined forces to bring 30,000 dairy farmers into formal financial systems.',
         pieces=[
             dict(kind='web', outlet='Metropol TV', domain='metropoltv.co.ke', date='12 Aug 2026', by='Collins Ogutu',
                  head='Heifer, KCB and Mastercard Partner to Bring 30,000 Dairy Farmers Into Formal Financial Systems',
                  url='https://metropoltv.co.ke/heifer-kcb-and-mastercard-partner-to-bring-30000-dairy-farmers-into-formal-financial-systems/',
                  x='0', y='0', w='76%', r=-1.5, d=1.3),
         ]),
]
MY_PART = 'Photographs and video'
CLIENT = 'Heifer International Kenya'

HERO_FRAMES = [  # Rotich's own portraits: slug, focus point on an eye (fraction of image), simulated aperture
    ('me-bw-canon', .54, .38, 1.8),
    ('me-flash', .53, .31, 4.0),
    ('me-blazer', .45, .36, 2.0),
    ('me-desk', .48, .30, 2.0),
    ('me-forest', .50, .33, 2.8),
]

# Photo stories with their own reader (cover, intro, frames). Empty until the real photographs arrive;
# the published boards above link out instead. Shape: dict(id, title, layout a-d, cover, year, role, dek, intro, frames).
STORIES = []

SHEET = [('barber-clips', 'people'), ('port-ship', 'places'), ('coffee-beans', 'details'), ('make-rule', 'work'),
         ('moor-path', 'places'), ('barber-sections', 'people'), ('flower-stall', 'details'), ('make-gild', 'work'),
         ('port-diagonal', 'places'), ('barber-curls', 'people'), ('make-thread', 'details'), ('moor-peaks', 'places'),
         ('coffee-filter', 'work'), ('barber-beard', 'people'), ('moor-boardwalk', 'places'), ('flower-roses', 'details'),
         ('make-sand', 'work'), ('flower-tulips', 'people'), ('port-cranes', 'places'), ('barber-nape', 'people'),
         ('make-mark', 'work'), ('flower-market', 'details'), ('moor-valley', 'places'), ('barber-lift', 'people')]
FILTERS = [('all', 'All'), ('people', 'People'), ('places', 'Places'), ('work', 'Work'), ('details', 'Details')]

PRINTS = [('me-pitch', '6%', '8%', -5, 'Match day'), ('me-car', '36%', '21%', 3, 'Window seat'),
          ('me-selfie', '66%', '6%', -3, 'Self-portrait')]

ROLES = [  # from LinkedIn, rewritten plainly; this year's commission, current roles, then by end date
    dict(years='2026', org='Heifer International Kenya', title='Photographer and videographer, on commission', place='Isiolo, Samburu and Nyeri',
         more='Heifer commissioned me directly to photograph and film its livestock, dairy and agribusiness programmes. The stories ran in The Standard, the Nation, The Star, People Daily and Metropol TV, and on KTN News, KBC Channel 1 and Bruno Mutunga TV.',
         link=('#published', 'See the published work')),
    dict(years='2021 to now', org='Jewel Films Digital', title='Founder and creative lead', place='Nairobi',
         more='The studio I founded for brand identity, WordPress websites, photography, video and digital campaigns. I lead the creative work for more than 30 startups and established businesses in hospitality, real estate, ICT, events and fintech.',
         link=('https://www.jewelfilms.co.ke', 'Visit jewelfilms.co.ke')),
    dict(years='2021 to now', org='SportFansTV', title='Founder, content creator and producer', place='Nairobi',
         more='A sports content brand I started and run. I come up with the ideas, then film, edit and publish short videos, reels and motion graphics for fans on social media.'),
    dict(years='2023 to now', org='Elite Plus Homes', title='Graphic design consultant', place='Nairobi',
         more='Branding and marketing for a Nairobi real estate firm: listing graphics and reels, brochures, signage and digital ads, with the property photos and video graded to match.'),
    dict(years='2024 to 2025', org='Adam Smith International', title='Web development consultant', place='Nairobi',
         more='Built features for the Somalia Stability Fund website, including a feedback portal, an opportunities section and a procurement tracker, then trained the fund’s communications team to run it.',
         link=('https://stabilityfund.so', 'Visit stabilityfund.so')),
    dict(years='2024', org='Jacaranda Hotels Kenya', title='Graphic design consultant', place='Nairobi',
         more='Brought five properties under one visual brand: Jacaranda Hotel Nairobi, Elementaita Lodge, Indian Ocean Beach Resort, Jacaranda Gym and Spa, and Pizza Garden. Social, email and print, plus website copy written for search.'),
    dict(years='2019 to 2020', org='The Good Earth Group', title='Senior graphic designer and photographer', place='Nairobi',
         more='Design and food photography for five restaurant brands: Nyama Mama, Pan Asian Yao, Mr. Yao, Tea Room Yao and Blue Door. Menus, pages in Yummy, Nomad and Kenya Buzz magazines, and billboards around Nairobi.'),
    dict(years='2017 to 2018', org='Copy Pro Printing Solutions', title='Studio photographer and graphic designer', place='The Junction Mall, Nairobi',
         more='Studio portraits and product photos, retouching, logos and print design for the steady stream of walk-in clients at a busy print shop.'),
    dict(years='2016 to 2017', org='G-Votie', title='Photographer', place='Kenya',
         more='Photos and short videos for #KuraYakoKeshoYako, a voter registration campaign, working with athletes Patrick Makau, Kipchoge Keino and Eliud Kipchoge, alongside the IEBC and NCIC.'),
]
EARLIER = [  # shorter rows, no detail
    ('2016 to 2017', 'Cylofa Prints', 'Sales and marketing executive, junior graphic designer'),
    ('2015 to 2016', 'Valise Collection', 'Digital manager'),
    ('2016', 'One Touch Club and Restaurant', 'Digital manager'),
    ('2014 to 2016', 'Jewel Tech Solutions', 'Marketing consultant'),
]
TRAINING = [
    ('Professional diploma, graphic design', 'Shaw Academy, 2019 to 2020'),
    ('Professional diploma, photography', 'Shaw Academy, 2017 to 2018'),
    ('Certificate, social media marketing', 'Shaw Academy, 2020'),
    ('Certificate, hotel management', 'Kenya Institute of Media and Technology, 2012 to 2014'),
]
CERTS = [
    ('Google UX Design', 'Google'),
    ('Fundamentals of Digital Marketing', 'Google'),
    ('Fundamentals of Graphic Design', 'California Institute of the Arts'),
    ('Website builds with WordPress', 'Coursera'),
    ('Cameras, exposure and photography', 'Coursera'),
]
GIVING = [
    ('Tuungane Program', 'Melanin Kapital and ABSA Bank, 2024'),
    ('Photographer', 'City Lighters Church, 2023 to now'),
    ('Volunteer', 'Kenya Red Cross, 2023 to now'),
    ('Graphics lead', 'Holy Family Basilica, 2022'),
    ('Covid-19 volunteer', 'Mama to the Rescue feeding programme, 2020'),
]

NAV = [('published', 'Published'), ('photographs', 'Photographs'), ('design', 'Design'), ('about', 'About'), ('experience', 'Experience')]
STAND_IN_SECTIONS = {'photographs', 'edit', 'design'}  # contact sheet, before and after, design wall


def nav_items():
    return [(i, t) for i, t in NAV if MODE != 'public' or i not in STAND_IN_SECTIONS]


def tall(slug):
    w, h = IMG[slug]['l']
    return h > w * 1.1


def img(slug, size='l', cls='', alt=None, lazy=True, extra=''):
    r = IMG[slug]
    w, h = r[size]
    a = r['alt'] if alt is None else alt
    parts = [f'src="img/{slug}-{size}.webp"']
    if size == 'l':
        parts.append(f'srcset="img/{slug}-m.webp {r["m"][0]}w, img/{slug}-l.webp {r["l"][0]}w" sizes="(max-width: 899px) 100vw, 60vw"')
    parts.append(f'width="{w}" height="{h}" alt="{E(a)}"')
    if lazy:
        parts.append('loading="lazy"')
    parts.append('decoding="async"')
    if cls:
        parts.append(f'class="{cls}"')
    return '<img ' + ' '.join(parts) + extra + '>'


def flip(story_id):
    return f' data-flip-id="{story_id}"'



def meta(rows):
    return '<dl class="meta">' + ''.join(f'<div><dt>{E(k)}</dt><dd>{E(v)}</dd></div>' for k, v in rows) + '</dl>'


def proj(lat, lon):  # same frame as kenya.py
    return round((lon - KE['W']) * KE['K'], 1), round((KE['N'] - lat) * KE['K'], 1)


def coord(lat, lon):
    return f'{abs(lat):.2f}° {"N" if lat >= 0 else "S"}, {abs(lon):.2f}° E'


def and_list(items):
    items = list(items)
    return items[0] if len(items) == 1 else ', '.join(items[:-1]) + ' and ' + items[-1]


OUT = '<svg class="out" width="12" height="12" viewBox="0 0 12 12" fill="none" aria-hidden="true"><path d="M3.5 8.5 8.5 3.5M4.5 3.5h4v4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'
PLAY = '<svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><path d="M6 3.8v10.4c0 .6.7 1 1.2.6l7.6-5.2a.75.75 0 0 0 0-1.2L7.2 3.2c-.5-.4-1.2 0-1.2.6Z" fill="currentColor"/></svg>'


# ---------------------------------------------------------------- sections
def head():
    return f'''<!DOCTYPE html>
<html lang="en" class="no-js">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{NAME}, photographer, storyteller and designer</title>
{CLAUDE_SEARCH if MODE != 'public' else ''}
<meta name="description" content="{NAME} is a Nairobi photographer, storyteller and graphic designer. Field stories from across Kenya as they ran in the press and on TV, design work and nine years of places worked.">
<meta name="theme-color" content="#ecece9" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0e0e0d" media="(prefers-color-scheme: dark)">
<link rel="canonical" href="{SITE_URL}/">
<meta property="og:type" content="profile">
<meta property="og:title" content="{NAME}, photographer, storyteller and designer">
<meta property="og:description" content="Field stories from across Kenya, design work and places worked.">
<meta property="og:url" content="{SITE_URL}/">
<meta property="og:image" content="{SITE_URL}/img/og.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="preload" href="fonts/geist.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="img/{HERO_FRAMES[0][0]}-l.webp" as="image">
<link rel="stylesheet" href="css/site.css">
<script type="application/ld+json">{json.dumps(dict(**{"@context": "https://schema.org", "@type": "Person"}, name=NAME, alternateName=LEGAL_NAME, url=SITE_URL + "/",
    jobTitle="Photographer, storyteller and graphic designer", email=["mailto:" + m for m in EMAILS], image=SITE_URL + "/img/og.jpg",
    address={"@type": "PostalAddress", "addressLocality": "Nairobi", "addressCountry": "KE"},
    knowsLanguage=["en", "sw"], worksFor={"@type": "Organization", "name": "Jewel Films Digital", "url": "https://www.jewelfilms.co.ke"},
    sameAs=[u for _, u in SOCIAL if "jewelfilms" not in u]), ensure_ascii=False).replace("</", "<\\/")}</script>
<script>document.documentElement.className = "js"</script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
'''


def intro():
    # One photo only: Rotich with his Canon. It is the file the front page opens on, so nothing extra is fetched.
    s = HERO_FRAMES[0][0]
    return f'''
<div class="intro" id="intro">
  <div class="intro-inner">
    <div class="intro-frame" id="intro-frame"><img src="img/{s}-l.webp" alt="" decoding="async" fetchpriority="high"></div>
    <p class="intro-count mono" aria-live="polite"><span id="intro-count">0</span>%</p>
    <div class="intro-enter" id="intro-enter" hidden>
      <button class="btn btn-solid" type="button" data-enter="sound">Enter with sound</button>
      <button class="btn btn-line" type="button" data-enter="quiet">Enter quietly</button>
      <p class="intro-note">Best with sound. Quiet works too.</p>
    </div>
  </div>
</div>
'''


def nav():
    links = ''.join(f'<a href="#{i}">{E(t)}</a>' for i, t in nav_items())
    menu = ''.join(f'<a href="#{i}">{E(t)}</a>' for i, t in nav_items() + [('contact', 'Contact')])
    return f'''
<header class="nav" id="nav">
  <a class="brand" href="#top">{NAME}</a>
  <nav class="nav-links" aria-label="Sections">{links}</nav>
  <div class="nav-tools">
    <button class="tool sound" id="sound-toggle" type="button" aria-pressed="false"><span class="bars" aria-hidden="true"><i></i><i></i><i></i><i></i></span><span class="tool-label">Sound</span><span class="vh">on or off</span></button>
    <button class="tool kbd" id="palette-open" type="button" aria-label="Quick jump"><kbd>⌘K</kbd></button>
    <a class="btn btn-solid btn-sm" href="#contact">Say hello</a>
    <button class="tool menu-btn" id="menu-btn" type="button" aria-expanded="false" aria-controls="menu">Menu</button>
  </div>
  <span class="nav-progress" id="nav-progress" aria-hidden="true"></span>
</header>
<div class="menu" id="menu" hidden>
  <nav class="menu-links" aria-label="Menu">{menu}</nav>
  <div class="menu-foot"><span>Nairobi <time class="mono" data-clock>--:--:--</time></span><!--email--><a href="mailto:{EMAIL}">{EMAIL}</a><!--/email--></div>
</div>
'''


def hero():
    s0 = HERO_FRAMES[0][0]
    frames = [dict(src=f'img/{s}-l.webp', alt=IMG[s]['alt'], fx=fx, fy=fy, f=f, lum=IMG[s]['lum'], grid=IMG[s]['grid'], w=IMG[s]['l'][0], h=IMG[s]['l'][1])
              for s, fx, fy, f in HERO_FRAMES]
    w, h = IMG[s0]['l']
    strip = ''.join(f'<button class="strip-btn" type="button" data-frame="{n}" aria-pressed="{"true" if n == 0 else "false"}" aria-label="Frame {n + 1}: {E(IMG[s]["alt"])}">{img(s, "s", alt="", lazy=False)}</button>'
                    for n, (s, *_r) in enumerate(HERO_FRAMES))
    return f'''
<main id="main">
<section class="hero" id="top" aria-label="Introduction">
  <div class="hero-copy">
    <div>
      <h1 class="hero-name">{" ".join(f'<span class="line">{E(w)}</span>' for w in NAME.split())}</h1>
      <p class="hero-role" data-fade>Photographer, storyteller and graphic designer</p>
      <p class="hero-lede" data-fade>I document people and places across Kenya, then design how their stories get told.</p>
      <div class="hero-actions" data-fade>
        <a class="btn btn-solid" href="#published" data-magnet>See published work</a>
        <a class="btn btn-line" href="#contact" data-magnet>Say hello</a>
      </div>
    </div>
    <div class="hero-foot" data-fade>
      <div class="strip" id="strip" role="group" aria-label="Choose a frame for the viewfinder">{strip}</div>
      <dl class="hero-facts">
        <div><dt>Based in</dt><dd>Nairobi, Kenya</dd></div>
        <div class="clock-row"><dt>Local time</dt><dd><time class="mono" data-clock>--:--:--</time></dd></div>
      </dl>
    </div>
  </div>
  <figure class="finder" id="finder" data-frames="{E(json.dumps(frames, separators=(',', ':')))}">
    <button class="finder-window" id="finder-window" type="button" aria-label="Take the next frame" data-cursor-none>
      <img class="finder-blur" src="img/{s0}-l.webp" width="{w}" height="{h}" alt="" decoding="async" fetchpriority="high">
      <img class="finder-sharp" src="img/{s0}-l.webp" width="{w}" height="{h}" alt="" decoding="async" fetchpriority="high">
      <span class="finder-scrim top" aria-hidden="true"></span><span class="finder-scrim" aria-hidden="true"></span>
      <span class="af" id="af" aria-hidden="true"><span class="af-box"><i></i><i></i><i></i><i></i></span></span>
      <span class="hud hud-top mono" aria-hidden="true"><span>Frame <span id="hud-frame">1</span> of {len(HERO_FRAMES)}</span><span id="hud-mode">AF-S</span></span>
      <span class="hud hud-bottom mono" aria-hidden="true">
        <span class="hud-meter"><span>f/<span id="hud-f">2</span></span><span><span id="hud-s">1/250</span> s</span><span>ISO 200</span><span>EV <span id="hud-ev">12</span></span></span>
        <span class="hud-hint" id="hud-hint">Click to take the next frame</span>
      </span>
      <span class="shutter" aria-hidden="true"><i></i><i></i></span><span class="flash" aria-hidden="true"></span>
    </button>
    <figcaption class="finder-cap" id="finder-cap">{E(IMG[s0]['alt'])}</figcaption>
  </figure>
</section>
'''


def field_map():
    """Kenya, the places the stories came from, and a route to each from Nairobi. Pins jump to their story."""
    W, H = KE['width'], KE['height']
    eq = proj(0, 0)[1]
    bx, by = proj(PINS['nairobi']['lat'], PINS['nairobi']['lon'])
    by_pin = {st['pin']: st for st in PUBLISHED if st['pin']}
    routes, pins, i = [], [], 0
    for key, p in PINS.items():
        x, y = proj(p['lat'], p['lon'])
        tx, ty = x + p['dx'], y + p['dy']
        c = coord(p['lat'], p['lon'])
        if key == 'nairobi':
            pins.append(f'<g class="pin pin-base" style="--i:-1" data-place="Nairobi, home base" data-coord="{c}">'
                        f'<rect class="pin-dot" x="{x - 6}" y="{y - 6}" width="12" height="12" rx="2"/>'
                        f'<text class="pin-label" x="{tx}" y="{ty}" text-anchor="{p["anchor"]}">{E(p["label"])}</text></g>')
            continue
        st = by_pin[key]
        sign = -1 if i % 2 else 1
        cx, cy = (bx + x) / 2 + .15 * sign * (y - by), (by + y) / 2 - .15 * sign * (x - bx)
        routes.append(f'<path class="fmap-route" pathLength="1" style="--i:{i}" d="M{bx} {by}Q{cx:.1f} {cy:.1f} {x} {y}"/>')
        pins.append(f'<a class="pin" href="#{st["id"]}" data-pin="{key}" data-place="{E(p["label"])}" data-coord="{c}" style="--i:{i}" aria-label="{E(p["label"])}: {E(st["title"])}">'
                    f'<circle class="pin-hit" cx="{x}" cy="{y}" r="22"/><circle class="pin-ring" cx="{x}" cy="{y}" r="7"/><circle class="pin-halo" cx="{x}" cy="{y}" r="14"/>'
                    f'<circle class="pin-dot" cx="{x}" cy="{y}" r="7"/>'
                    f'<text class="pin-label" x="{tx}" y="{ty}" text-anchor="{p["anchor"]}">{E(p["label"])}</text></a>')
        i += 1
    base = PINS['nairobi']
    return f'''
    <figure class="fmap" id="fmap">
      <svg class="fmap-svg" viewBox="0 0 {W} {H}" role="group" aria-label="Map of Kenya. Pins mark where the stories were documented: {and_list(PINS[k]["label"] for k in by_pin)}. Nairobi is home base.">
        <line class="fmap-eq" x1="0" x2="{W}" y1="{eq}" y2="{eq}"/>
        <text class="fmap-eq-label" x="{W - 2}" y="{eq - 9}" text-anchor="end">Equator</text>
        <use href="#ke-shape" class="fmap-land"/>
        {"".join(routes)}
        {"".join(pins)}
      </svg>
      <figcaption class="fmap-read" id="fmap-read"><span class="fr-place" id="fr-place">Nairobi, home base</span><span class="fr-coord mono" id="fr-coord">{coord(base["lat"], base["lon"])}</span></figcaption>
    </figure>'''


def piece(pc, st):
    vert = f'--y:{pc["y"]}' if 'y' in pc else f'--b:{pc["b"]}'
    style = f'--x:{pc["x"]};{vert};--w:{pc["w"]};--r:{pc["r"]}deg;--d:{pc["d"]}'
    if pc['kind'] == 'web':
        date = f'<span>{E(pc["date"])}</span>' if pc.get('date') else ''
        by = f'<span class="pw-by">By {E(pc["by"])}</span>' if pc.get('by') else ''
        label = f'Read on {pc["outlet"]}: {pc["head"]} (opens in a new tab)'
        return (f'<a class="pub-piece pw" href="{E(pc["url"])}" target="_blank" rel="noopener" style="{style}" aria-label="{E(label)}" data-cursor="Read">'
                f'<span class="pw-top"><span class="mono">{E(pc["domain"])}</span>{date}</span>'
                f'<span class="pw-body"><span class="pw-outlet">{E(pc["outlet"])}</span><span class="pw-head">{E(pc["head"])}</span>{by}'
                f'<span class="pw-lines" aria-hidden="true"></span><span class="pw-go">Read on {E(pc["outlet"])} {OUT}</span></span></a>')
    if pc['kind'] == 'print':
        tw, th = TEARS[pc['sheet']]
        label = f'{pc["outlet"]}, {pc["date"]}, page {pc["page"]}: {pc["head"]}. Open the e-paper (opens in a new tab)'
        return (f'<a class="pub-piece ts" href="{E(pc["url"])}" target="_blank" rel="noopener" style="{style}" aria-label="{E(label)}" data-cursor="Read">'
                f'<span class="ts-sheet"><img src="img/{pc["sheet"]}.webp" width="{tw}" height="{th}" alt="" decoding="async" fetchpriority="low"></span>'
                f'<span class="ts-cap"><span>{E(pc["outlet"])}, {E(pc["date"])}, page {pc["page"]}</span><span>E-paper {OUT}</span></span></a>')
    label = f'Watch the {pc["outlet"]} report on YouTube (opens in a new tab)'
    return (f'<a class="pub-piece tv" href="{E(pc["url"])}" target="_blank" rel="noopener" style="{style}" aria-label="{E(label)}" data-cursor="Watch">'
            f'<span class="tv-screen"><span class="tv-bug">{E(pc["outlet"])}</span><span class="tv-play">{PLAY}</span>'
            f'<span class="tv-third">{E(st["tv_line"])}</span></span>'
            f'<span class="tv-cap"><span>{E(pc["outlet"])}</span><span>YouTube {OUT}</span></span></a>')


def published():
    cards = []
    for st in PUBLISHED:
        outlets = list(dict.fromkeys(pc['outlet'] for pc in st['pieces']))
        if st['pin']:
            p = PINS[st['pin']]
            x, y = proj(p['lat'], p['lon'])
            dot = f'<circle class="loc-dot" cx="{x}" cy="{y}" r="10"/>'
            ping = f'<i class="loc-ping" style="left:{x / KE["width"] * 100:.2f}%;top:{y / KE["height"] * 100:.2f}%"></i>'
            c = coord(p['lat'], p['lon']).split(', ')
            read = f'<span class="mono loc-coord">{c[0]}<br>{c[1]}</span>'
        else:
            dot, ping, read = '', '', ''
        loc = (f'<div class="pub-loc"><span class="loc-map" aria-hidden="true"><svg viewBox="0 0 {KE["width"]} {KE["height"]}"><use href="#ke-shape" class="loc-land"/>{dot}</svg>{ping}</span>'
               f'<p><span class="loc-place">{E(st["place"])}</span>{read}</p></div>')
        cards.append(f'''
    <li class="story-card pub-card" id="{st["id"]}" data-pin="{st["pin"] or ""}">
      <div class="story-inner pub-inner">
        <div class="pub-board" data-count="{len(st["pieces"])}">{"".join(piece(pc, st) for pc in st["pieces"])}</div>
        <div class="story-text pub-text">
          <h3 class="h3">{E(st["title"])}</h3>
          <p class="story-dek">{E(st["dek"])}</p>
          {loc}
          <div class="pub-bottom">{meta([("Ran in", and_list(outlets)), ("My part", MY_PART), ("Client", CLIENT)])}</div>
        </div>
        <span class="veil" aria-hidden="true"></span>
      </div>
    </li>''')
    return f'''
<section class="sec published" id="published" aria-labelledby="pub-title">
  <svg class="ke-defs" width="0" height="0" aria-hidden="true" focusable="false"><defs>
    <path id="ke-shape" pathLength="1" d="{KE["d"]}"/>
    <pattern id="ke-dots" width="9" height="9" patternUnits="userSpaceOnUse"><circle cx="4.5" cy="4.5" r="1.2" fill="currentColor"/></pattern>
  </defs></svg>
  <div class="wrap pub-head">
    <div class="sec-head">
      <h2 class="h2" id="pub-title">Published work</h2>
      <p class="sec-lede" data-fade>Field stories I photographed and filmed for Heifer International Kenya in 2026, and where they ran in the papers and on TV.</p>
      <p class="fmap-hint" data-fade>Publishers ran my pictures under their own credit lines. Pick a place on the map to jump to its story.</p>
      <p class="sample-note" data-fade>Send the original photos from each trip and they go on these boards as covers.</p>
    </div>{field_map()}
  </div>
  <ol class="story-stack pub-stack">{"".join(cards)}
  </ol>
</section>
'''


def stories():
    if not STORIES:
        return ''
    cards = []
    for st in STORIES:
        cover = st['cover']
        open_attrs = f'href="#{st["id"]}" data-open-story="{st["id"]}"'
        cover_html = (f'<a class="story-cover{" main" if st["layout"] == "d" else ""}" {open_attrs}{flip(st["id"])} style="--tone:{IMG[cover]["tone"]}" '
                      f'data-cursor="Open story" aria-label="Open story: {E(st["title"])}">'
                      f'{img(cover)}')
        if st['layout'] == 'c':
            cover_html += f'<span class="story-detail">{img(st["detail"], "m", alt="")}</span>'
        cover_html += '</a>'
        excerpt = '' if st['layout'] == 'b' else f'<p class="story-excerpt">{E(st["intro"].split(". ")[0].rstrip(".") + ".")}</p>'
        thumbs = ''
        if st['layout'] == 'a':
            thumbs = '<div class="story-thumbs" aria-hidden="true">' + ''.join(f'<span>{img(f, "m", alt="")}</span>' for f in st['frames'][:3]) + '</div>'
        text = f'''<div class="story-text">
          <h3 class="h3">{E(st["title"])}</h3>
          <p class="story-dek">{E(st["dek"])}</p>
          {excerpt}{thumbs}
          <div class="story-bottom">
            {meta([("Year", st["year"]), ("Frames", len(st["frames"]) + 1), ("Role", st["role"])])}
            <a class="btn btn-line" {open_attrs}>Open story</a>
          </div>
        </div>'''
        if st['layout'] == 'c':
            body = text + cover_html
        elif st['layout'] == 'd':
            side = ''.join(f'<a class="story-cover" {open_attrs} tabindex="-1" aria-hidden="true" data-cursor="Open story" style="--tone:{IMG[s]["tone"]}">{img(s, "m", alt="")}</a>' for s in st['side'])
            body = text + cover_html + f'<div class="story-side">{side}</div>'
        else:
            body = cover_html + text
        cards.append(f'''
    <li class="story-card layout-{st["layout"]}">
      <div class="story-inner">
        {body}
        <span class="veil" aria-hidden="true"></span>
      </div>
    </li>''')
    return f'''
<section class="sec stories" id="stories" aria-labelledby="stories-title">
  <div class="wrap sec-head">
    <h2 class="h2" id="stories-title">Stories</h2>
    <p class="sec-lede" data-fade>Photo essays, told in pictures first and words second.</p>
    <p class="sample-note" data-fade>Sample stories with stand-in photos. Yours replace them.</p>
  </div>
  <ol class="story-stack">{"".join(cards)}
  </ol>
</section>
'''


def sheet():
    if MODE == 'public':  # stand-ins; back when Rotich's own work arrives
        return ''
    counts = {k: sum(1 for _, c in SHEET if c == k or k == 'all') for k, _ in FILTERS}
    chips = ''.join(f'<button class="chip" type="button" data-filter="{k}" aria-pressed="{"true" if k == "all" else "false"}">{E(t)} <span>{counts[k]}</span></button>' for k, t in FILTERS)
    items = []
    for n, (s, cat) in enumerate(SHEET, 1):
        r = IMG[s]
        items.append(f'''
        <li class="frame{" is-tall" if tall(s) else ""}" data-cat="{cat}" data-flip-id="f{n}">
          <button class="frame-btn" type="button" data-photo="{s}" aria-label="Open photo {n}: {E(r["alt"])}" style="background:{r["tone"]}">{img(s, "m", alt="")}</button>
          <span class="frame-no" aria-hidden="true">{n}</span>
        </li>''')
    return f'''
<section class="sec sheet" id="photographs" aria-labelledby="sheet-title">
  <div class="wrap sec-head">
    <h2 class="h2" id="sheet-title">Contact sheet</h2>
    <p class="sec-lede" data-fade>Single frames from shoots, walks and commissions. Hover to look closer, click to open one.</p>
    <div class="filters" role="group" aria-label="Filter photographs" data-fade>{chips}</div>
  </div>
  <div class="wrap">
    <div class="sheet-board" id="sheet-board">
      <ul class="sheet-grid" id="sheet-grid">{"".join(items)}
      </ul>
      <div class="loupe" id="loupe" aria-hidden="true"><div class="loupe-glass"><div class="loupe-view" id="loupe-view"></div></div></div>
    </div>
    <div class="sheet-foot"><span>Showing <span id="sheet-count" class="mono">{len(SHEET)}</span> frames</span><span class="sample-note">Stand-in photos until your own arrive.</span></div>
  </div>
</section>
'''


def edit():
    if MODE == 'public':  # stand-ins; back when Rotich's own work arrives
        return ''
    s = 'port-ship'
    w, h = IMG[s]['l']
    return f'''
<section class="sec edit" id="edit" aria-labelledby="edit-title">
  <div class="wrap edit-grid">
    <div class="sec-head">
      <h2 class="h2" id="edit-title">The edit</h2>
      <p class="sec-lede" data-fade>Half of a photograph happens after the shutter. Drag across the frame to compare the file as shot with the finished grade.</p>
      <p class="sample-note" data-fade>The as-shot side is simulated until you send a real before and after.</p>
    </div>
    <div class="compare" id="compare" data-cursor="Drag">
      <img class="compare-after" src="img/{s}-l.webp" width="{w}" height="{h}" alt="{E(IMG[s]['alt'])}, graded" loading="lazy" decoding="async">
      <img class="compare-before" src="img/{s}-l.webp" width="{w}" height="{h}" alt="" loading="lazy" decoding="async">
      <span class="compare-tag l">As shot</span><span class="compare-tag r">Graded</span>
      <span class="compare-line" aria-hidden="true"><span class="compare-knob"><svg width="22" height="12" viewBox="0 0 22 12" fill="none" aria-hidden="true"><path d="M6 1 1 6l5 5M16 1l5 5-5 5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span></span>
      <input class="compare-range" id="compare-range" type="range" min="0" max="100" value="50" step="0.5" aria-label="Move the divider between the file as shot and the graded version">
    </div>
  </div>
</section>
'''


def design():
    if MODE == 'public':  # stand-ins; back when Rotich's own work arrives
        return ''
    chip_icon = '<svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><path d="M2.5 7.5 5.5 10.5 11.5 3.5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    chips = [('Brand identity', '6%', '18%'), ('Menus and print', '56%', '0%'), ('Billboards', '30%', '58%'), ('Social and reels', '70%', '62%')]
    fchips = ''.join(f'<span class="fchip" style="left:{x};top:{y}">{chip_icon}{E(t)}</span>' for t, x, y in chips)
    posts = [('moor-path', 'Day one', 'Into the cloud'), ('moor-boardwalk', 'Day two', 'Above it, briefly'), ('moor-valley', 'Day three', 'Down again')]
    post_html = ''.join(f'<div class="post">{img(s, "m", alt="")}<span>{E(a)}</span><p>{E(b)}</p></div>' for s, a, b in posts)
    pieces = [
        ('', f'<div class="board poster"><p class="poster-title">Steel<br>and salt</p><div class="poster-photo">{img("port-diagonal", "m", alt="")}</div><div class="poster-foot"><span>A photo essay</span><span>{NAME}</span><span>2024</span></div><span class="glare"></span></div>',
         'Steel and salt', 'Exhibition poster', '2024'),
        ('', f'<div class="board zine"><p class="zine-mast">Kinyozi</p><div class="zine-photo">{img("barber-curls", "m", alt="")}</div><div class="zine-foot"><b>The barber’s chair</b><span>Issue one</span></div><span class="glare"></span></div>',
         'Kinyozi', 'Zine cover', '2025'),
        ('', '<div class="board brandset"><p class="brand-mark">kahawa<i></i></p><div class="brand-row"><span>Coffee roasters</span><span class="swatches"><i style="background:#24160f"></i><i style="background:#c9412c"></i><i style="background:#ecd9be"></i></span></div><div class="card-mock"><b>kahawa</b><span>Roastery and bar<br>hello@kahawa.example</span></div><span class="glare"></span></div>',
         'Kahawa', 'Brand identity', '2023'),
        (' wide', f'<div class="board socialset">{post_html}<span class="glare"></span></div>', 'Above the treeline', 'Social set', '2024'),
    ]
    arts = ''.join(f'''
      <article class="piece{w}" data-cursor="Drag">
        {art}
        <p class="piece-cap"><b>{E(t)}</b><span>{E(k)}</span><span>{E(y)}</span></p>
      </article>''' for w, art, t, k, y in pieces)
    arrow = lambda d: f'<svg width="18" height="18" viewBox="0 0 18 18" fill="none" aria-hidden="true"><path d="{"M11 3 5 9l6 6" if d == "prev" else "M7 3l6 6-6 6"}" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    return f'''
<section class="sec design" id="design" aria-labelledby="design-title">
  <div class="wrap sec-head">
    <h2 class="h2" id="design-title">Design</h2>
    <p class="sec-lede" data-fade>Brand identities, menus, billboards, magazine pages and social content, for hotels, restaurants, property developers and the stories I shoot.</p>
    <p class="sample-note" data-fade>Sample pieces, designed here as stand-ins for your work.</p>
    <div class="fchips" aria-hidden="true">{fchips}</div>
  </div>
  <div class="dwall">
    <div class="dwall-track" id="dwall" tabindex="0" role="region" aria-label="Design work. Scroll sideways or use the arrow keys.">{arts}
    </div>
    <div class="wrap dwall-nav">
      <button class="tool" type="button" data-dw="prev" aria-label="Previous piece">{arrow("prev")}</button>
      <button class="tool" type="button" data-dw="next" aria-label="Next piece">{arrow("next")}</button>
    </div>
  </div>
</section>
'''


def about():
    prints = ''.join(
        f'<button class="print" type="button" data-photo="{s}" style="--x:{x};--y:{y};--r:{r}deg;--ar:{IMG[s]["l"][0]}/{IMG[s]["l"][1]}" data-r="{r}" data-cursor="Drag" aria-label="Print: {E(IMG[s]["alt"])}. Press Enter to open.">{img(s, "m", alt="")}<span>{E(c)}</span></button>'
        for s, x, y, r, c in PRINTS)
    hand = '<svg width="18" height="18" viewBox="0 0 18 18" fill="none" aria-hidden="true"><path d="M9 2v14M2 9h14M9 2 7 4m2-2 2 2M9 16l-2-2m2 2 2-2M2 9l2-2M2 9l2 2m12-2-2-2m2 2-2 2" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>'
    return f'''
<section class="sec about" id="about" aria-labelledby="about-title">
  <div class="wrap about-grid">
    <div class="about-copy">
      <h2 class="h2" id="about-title">About</h2>
      <p class="about-lede" data-fade>I’m {NAME}, a photographer, storyteller and graphic designer in Nairobi.</p>
      <p data-fade>For more than nine years I’ve made photographs, films and design for brands, hotels, restaurants and development programmes. I founded Jewel Films Digital, the studio where I lead that work today.</p>
      <p data-fade>In 2026 Heifer International Kenya commissioned me to document farmers, pastoralists and women’s groups in Samburu, Isiolo and Nyeri. Those stories ran in The Standard, the Nation, The Star and People Daily, and on KTN and KBC.</p>
      <dl class="disciplines" data-fade>
        <div><dt>Photography</dt><dd>Documentary, food, property, events and studio</dd></div>
        <div><dt>Storytelling</dt><dd>Field documentation, short films, reels and social content</dd></div>
        <div><dt>Graphic design</dt><dd>Brand identity, print, billboards, social and WordPress websites</dd></div>
        <div><dt>Languages</dt><dd>English and Kiswahili</dd></div>
      </dl>
      <a class="press" href="{NATION["url"]}" target="_blank" rel="noopener" data-fade aria-label="{E(NATION["paper"])}, {NATION["date"]}: {E(NATION["head"])} (opens in a new tab)">
        <span class="press-sheet"><img src="img/nation-feature.webp" width="{TEARS["nation-feature"][0]}" height="{TEARS["nation-feature"][1]}" alt="" loading="lazy" decoding="async"></span>
        <span class="press-text">
          <span class="press-out">{E(NATION["paper"])}, {NATION["date"]}</span>
          <span class="press-head">{E(NATION["head"])}</span>
          <span class="press-dek">{E(NATION["dek"])} By {E(NATION["by"])}.</span>
          <span class="press-go">Read the feature {OUT}</span>
        </span>
      </a>
    </div>
    <div class="table" id="table" aria-label="Prints on a light table. Drag them around.">
      {prints}
      <p class="table-hint">{hand}Drag the prints around</p>
    </div>
  </div>
</section>
'''


def experience():
    rows = []
    for n, r in enumerate(ROLES):
        if r.get('link'):
            ext = '' if r['link'][0].startswith('#') else ' target="_blank" rel="noopener"'
            link = f' <a href="{E(r["link"][0])}"{ext}>{E(r["link"][1])}</a>'
        else:
            link = ''
        rows.append(f'''
      <li class="role">
        <button class="role-row" type="button" aria-expanded="false" aria-controls="role-{n}">
          <span class="role-years">{E(r["years"])}</span>
          <span class="role-org">{E(r["org"])}</span>
          <span class="role-title">{E(r["title"])}</span>
          <span class="role-place">{E(r["place"])}</span>
          <span class="role-plus" aria-hidden="true"></span>
        </button>
        <div class="role-more" id="role-{n}"><div><p>{E(r["more"])}{link}</p></div></div>
      </li>''')
    earlier = ''.join(f'<li><span class="role-years">{E(y)}</span><span>{E(o)}</span><span>{E(t)}</span></li>' for y, o, t in EARLIER)
    col = lambda title, items: (f'<div class="cv-col" data-fade><h3 class="cv-h">{E(title)}</h3><ul class="cv-list">'
                                + ''.join(f'<li><b>{E(a)}</b><span>{E(b)}</span></li>' for a, b in items) + '</ul></div>')
    return f'''
<section class="sec work" id="experience" aria-labelledby="work-title">
  <div class="wrap">
    <div class="sec-head">
      <h2 class="h2" id="work-title">Where I’ve worked</h2>
      <p class="sec-lede" data-fade>Studios, brands and programmes I’ve made work for since 2014. Open a row for what I did there.</p>
    </div>
    <ol class="roles">{"".join(rows)}
    </ol>
    <div class="earlier" data-fade>
      <h3 class="cv-h">Earlier roles</h3>
      <ul class="earlier-list">{earlier}</ul>
    </div>
    <div class="cv-more">
      {col("Training", TRAINING)}
      {col("Certificates", CERTS)}
      {col("Recognition and giving back", GIVING)}
    </div>
  </div>
</section>
'''


def contact():
    return f'''
<section class="contact" id="contact" aria-labelledby="contact-title">
  <div class="wrap">
    <h2 class="contact-title" id="contact-title">Say hello.</h2>
    <p class="contact-lede" data-fade>For commissions, collaborations, creative director roles, or a story you think I should see.</p>
    <!--email--><div class="mails" data-fade>{"".join(f'''
      <div class="mail"><a class="mail-link" href="mailto:{m}">{m}</a><button class="btn btn-line btn-sm" type="button" data-copy="{m}" aria-label="Copy {m}">Copy</button></div>''' for m in EMAILS)}
    </div><!--/email-->
    <div class="contact-grid">
      <ul class="links">{"".join(f'<li><a href="{E(u)}" target="_blank" rel="noopener me">{E(t)}</a></li>' for t, u in SOCIAL)}
      </ul>
      <dl class="meta"><div><dt>Based in</dt><dd>Nairobi, Kenya</dd></div><div class="clock-row"><dt>Local time</dt><dd><time class="mono" data-clock>--:--:--</time></dd></div></dl>
    </div>
  </div>
</section>
'''


def archive():
    out = []
    for i, st in enumerate(STORIES):
        nxt = STORIES[(i + 1) % len(STORIES)]
        figs = []
        pattern = ['w-12', 'w-7', 'w-5', 'w-6', 'w-6', 'w-8', 'w-7', 'w-5']
        for k, s in enumerate(st['frames']):
            cls = pattern[k % len(pattern)]
            if tall(s):
                cls = 'w-5 tall'
            figs.append(f'<figure class="sf-fig {cls}">{img(s, "l")}<figcaption>{E(IMG[s]["alt"])}</figcaption></figure>')
        out.append(f'''
  <article class="story-full" id="{st["id"]}" aria-labelledby="{st["id"]}-h">
    <div class="sf-cover"{flip(st["id"])} style="--tone:{IMG[st["cover"]]["tone"]}">{img(st["cover"], lazy=False)}</div>
    <div class="wrap sf-title">
      <h2 class="sf-h" id="{st["id"]}-h">{E(st["title"])}</h2>
      <p class="sf-dek">{E(st["dek"])}</p>
      {meta([("Year", st["year"]), ("Frames", len(st["frames"]) + 1), ("Role", st["role"])])}
    </div>
    <div class="wrap">
      <p class="sf-intro">{E(st["intro"])}</p>
      <div class="sf-frames">{"".join(figs)}</div>
      <div class="sf-next"><span>Next story</span><a href="#{nxt["id"]}" data-open-story="{nxt["id"]}">{E(nxt["title"])}</a></div>
    </div>
  </article>''')
    if not out:
        return '\n</main>\n'
    return f'''
<section class="story-archive" aria-label="Stories in full">{"".join(out)}
</section>
</main>
'''


def footer(body):
    used = sorted({s for s in IMG if IMG[s].get('page') and f'img/{s}-' in body}, key=lambda s: IMG[s]['by'])
    seen, credits = set(), []
    for s in used:
        by = IMG[s]['by']
        if by in seen:
            continue
        seen.add(by)
        credits.append(f'<a href="{E(IMG[s]["page"])}">{E(by)}</a>')
    return f'''
<footer class="foot">
  <div class="wrap">
    <div class="foot-grid">
      <span>© 2026 {NAME}. Photographs, stories and design.</span>
      <a href="#top">Back to top</a>
    </div>
    <p class="credits">Headlines link to the publishers’ own pages. Map outline from Natural Earth.{(" Stand-in photographs from Wikimedia Commons, free of copyright under CC0 or the Public Domain Mark, until your own arrive: " + ", ".join(credits) + ".") if credits else ""}</p>
  </div>
</footer>
'''


def layers(body):
    data = dict(
        photos={s: dict(src=f'img/{s}-l.webp', w=IMG[s]['l'][0], h=IMG[s]['l'][1], alt=IMG[s]['alt'], by=IMG[s]['by'], lum=IMG[s]['lum']) for s in IMG
                if f'img/{s}-' in body},
        sheet=[s for s, _ in SHEET] if MODE != 'public' else [],
        stories=[dict(id=s['id'], title=s['title']) for s in STORIES],
        published=[dict(id=s['id'], title=s['title'], place=s['place']) for s in PUBLISHED],
        sections=[(i, t) for i, t in [('top', 'Home')] + NAV[:2] + [('edit', 'The edit')] + NAV[2:] + [('contact', 'Contact')]
                  if MODE != 'public' or i not in STAND_IN_SECTIONS],
        email=EMAIL,
    )
    return f'''
<div class="story-layer" id="story-layer" role="dialog" aria-modal="true" aria-label="Story" tabindex="-1">
  <span class="sl-progress" id="sl-progress" aria-hidden="true"></span>
  <button class="tool sl-close" id="sl-close" type="button">Close</button>
  <div id="sl-content"></div>
</div>
<div class="lightbox" id="lightbox" role="dialog" aria-modal="true" aria-label="Photo viewer" tabindex="-1">
  <p class="lb-count mono" id="lb-count"></p>
  <button class="tool lb-close" id="lb-close" type="button">Close</button>
  <div class="lb-stage" id="lb-stage"><img class="lb-img" id="lb-img" alt=""></div>
  <div class="lb-bar">
    <div><p class="lb-cap" id="lb-cap"></p><p class="lb-sub mono" id="lb-sub"></p></div>
    <div class="lb-ctrl">
      <button class="tool" type="button" id="lb-prev" aria-label="Previous photo"><svg width="18" height="18" viewBox="0 0 18 18" fill="none" aria-hidden="true"><path d="M11 3 5 9l6 6" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
      <button class="tool" type="button" id="lb-next" aria-label="Next photo"><svg width="18" height="18" viewBox="0 0 18 18" fill="none" aria-hidden="true"><path d="M7 3l6 6-6 6" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
    </div>
  </div>
</div>
<div class="palette" id="palette" hidden>
  <div class="pal-box" role="dialog" aria-modal="true" aria-label="Quick jump">
    <input class="pal-input" id="pal-input" type="text" placeholder="Jump to a section, story or action" autocomplete="off" spellcheck="false" role="combobox" aria-expanded="true" aria-controls="pal-list" aria-autocomplete="list">
    <ul class="pal-list" id="pal-list" role="listbox" aria-label="Results"></ul>
    <p class="pal-foot"><span><kbd>↑</kbd> <kbd>↓</kbd> to move</span><span><kbd>Enter</kbd> to go</span><span><kbd>Esc</kbd> to close</span></p>
  </div>
</div>
<div class="cursor-label" id="cursor-label" aria-hidden="true"></div>
<script type="application/json" id="site-data">{json.dumps(data, separators=(",", ":")).replace("</", "<\\/")}</script>
<script src="js/vendor/gsap.min.js"></script>
<script src="js/vendor/ScrollTrigger.min.js"></script>
<script src="js/vendor/SplitText.min.js"></script>
<script src="js/vendor/Flip.min.js"></script>
<script src="js/vendor/Draggable.min.js"></script>
<script src="js/vendor/InertiaPlugin.min.js"></script>
<script src="js/vendor/lenis.min.js"></script>
<script src="js/site.js"></script>
</body>
</html>
'''


def render(mode):
    global MODE
    MODE = mode
    body = head() + intro() + nav() + hero() + published() + stories() + sheet() + edit() + design() + about() + experience() + contact() + archive()
    page = body + footer(body) + layers(body)
    if mode == 'public':  # notes addressed to Rotich never go live
        page = re.sub(r'\s*<p class="sample-note"[^>]*>.*?</p>', '', page, flags=re.S)
        assert 'sample-note' not in page and 'claude:search' not in page
    return page


def fresh(d):
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    return d


def copy_assets(dst, only=None):
    """Copy styles, script, libraries, fonts and favicon; photos either all or only those the page names."""
    for sub in ('css', 'js', 'fonts'):
        shutil.copytree(SITE / sub, dst / sub)
    shutil.copy(SITE / 'favicon.svg', dst / 'favicon.svg')
    (dst / 'img').mkdir()
    for f in sorted((SITE / 'img').iterdir()):
        if only is None or f.name in only:
            shutil.copy(f, dst / 'img' / f.name)


def version(text, base):
    """Add ?v=<content hash> to the page's own css, js and photo addresses. vercel.json lets browsers keep those for a
    year, so a return visit loads from the visitor's own disk; an edited file gets a new address and is fetched at once."""
    def stamp(m):
        f = base / m.group(1)
        assert f.is_file(), f
        return f'{m.group(0)}?v={hashlib.sha1(f.read_bytes()).hexdigest()[:8]}'
    return re.sub(r'(?<![\w/.-])((?:css|js|img)/[\w./-]+\.(?:css|js|webp|png|jpg|svg))(?![\w.?-])', stamp, text)


BUILD = REPO / '.build'

# 1. full page with self-hosted libraries and fonts, for local checks
full = render('full')
FULL = fresh(BUILD / 'full')
copy_assets(FULL)
(FULL / 'index.html').write_text(full)
print('wrote .build/full', len(full) // 1024, 'KB')

# 2. preview for the private Claude artifact: libraries and fonts from the CDNs that host allows
PREV = fresh(BUILD / 'preview')
(PREV / 'css').mkdir(); (PREV / 'js').mkdir()
shutil.copytree(SITE / 'img', PREV / 'img')
shutil.copy(SITE / 'favicon.svg', PREV / 'favicon.svg')
shutil.copy(SITE / 'js/site.js', PREV / 'js/site.js')
css = (SITE / 'css/site.css').read_text()
(PREV / 'css/site.css').write_text(re.sub(r'@font-face \{[^}]*\}\n', '', css))
CDN = {'gsap': 'gsap@3.15.1/dist/gsap.min.js', 'ScrollTrigger': 'gsap@3.15.1/dist/ScrollTrigger.min.js', 'SplitText': 'gsap@3.15.1/dist/SplitText.min.js',
       'Flip': 'gsap@3.15.1/dist/Flip.min.js', 'Draggable': 'gsap@3.15.1/dist/Draggable.min.js', 'InertiaPlugin': 'gsap@3.15.1/dist/InertiaPlugin.min.js', 'lenis': 'lenis@1.3.29/dist/lenis.min.js'}
prev = full
for k, v in CDN.items():
    prev = prev.replace(f'<script src="js/vendor/{k}.min.js"></script>', f'<script src="https://cdn.jsdelivr.net/npm/{v}"></script>')
prev = prev.replace('<link rel="preload" href="fonts/geist.woff2" as="font" type="font/woff2" crossorigin>',
                    '<link rel="preconnect" href="https://fonts.googleapis.com">\n<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
                    '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Geist:wght@100..900&family=Geist+Mono:wght@100..900&family=Newsreader&display=swap">')
assert 'js/vendor' not in prev and 'fonts/geist' not in prev
(PREV / 'index.html').write_text(prev)
print('wrote .build/preview', sum(1 for _ in PREV.rglob('*') if _.is_file()), 'files')

# 3. public site for Vercel: only finished sections, only the photos it names
pub = render('public')
PUB = fresh(REPO / 'public')
used = set(re.findall(r'img/([\w.-]+\.(?:webp|jpg|png|svg))', pub + css))
copy_assets(PUB, only=used)
missing = used - {f.name for f in (PUB / 'img').iterdir()}
assert not missing, missing
pub_css = PUB / 'css/site.css'
pub_css.write_text(re.sub(r'url\("\.\./(img/[\w.-]+)"\)', lambda m: f'url("../{version(m.group(1), PUB)}")', pub_css.read_text()))
(PUB / 'index.html').write_text(version(pub, PUB))
(PUB / '404.html').write_text(f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Not found, {NAME}</title>
<meta name="robots" content="noindex">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/css/site.css">
</head>
<body class="lost">
<main class="lost-main">
  <p class="lost-code mono">404</p>
  <h1 class="lost-title">This frame didn’t develop.</h1>
  <p class="lost-lede">The page you were after isn’t here. The rest of the roll is.</p>
  <a class="btn btn-solid" href="/">Back to {NAME}</a>
</main>
</body>
</html>
''')
(PUB / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n')
import datetime
(PUB / 'sitemap.xml').write_text(f'''<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>{SITE_URL}/</loc><lastmod>{datetime.date.today().isoformat()}</lastmod></url>
</urlset>
''')
size = sum(f.stat().st_size for f in PUB.rglob('*') if f.is_file())
print('wrote public/', sum(1 for _ in PUB.rglob('*') if _.is_file()), 'files', round(size / 1048576, 2), 'MB;', len(used), 'photos')
