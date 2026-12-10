# -*- coding: utf-8 -*-
"""Собирает статический сайт из tools/content.py.
Запуск из корня репозитория: python3 tools/build.py"""
import html, os, re, sys
from datetime import date
sys.path.insert(0, os.path.dirname(__file__))
from content import T, CONFIG, EVENTS
from event import EVENT, E
import json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGS = ["ru", "es", "en"]            # ru — в корне сайта, es и en — в папках
PAGES = ["", "consultations/", "about/", "dj/", "contacts/", "privacy/", EVENT["slug"], EVENT["slug"] + "pay/"]
SITE = "https://albera.pro/"
MONTHS = {"ru": "янв фев мар апр мая июн июл авг сен окт ноя дек", "es": "ene feb mar abr may jun jul ago sep oct nov dic", "en": "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec"}

def lang_dir(l): return "" if l == "ru" else l + "/"

def txt(s):
    """Экранирует текст и подсвечивает TODO(...)."""
    s = html.escape(s, quote=False)
    return re.sub(r"TODO\(([^)]*)\)", r'<span class="todo">\1</span>', s)

def raw(s):  # для строк с разрешённой разметкой (<em> в заголовке)
    return re.sub(r"TODO\(([^)]*)\)", r'<span class="todo">\1</span>', s)

def tg(): return "https://t.me/" + CONFIG["telegram"]

def page(l, slug, title, desc, body, noindex=False):
    t = T[l]
    depth = (lang_dir(l) + slug).count("/")
    up = "../" * depth
    home = up + lang_dir(l)
    def href(s): return home + s
    def cur(s): return ' aria-current="page"' if s == slug or (s == "dj/" and slug.startswith("dj/")) else ""
    langs = "".join(f'<a href="{up}{lang_dir(x)}{slug}" hreflang="{x}"{" aria-current=true" if x == l else ""}>{T[x]["lang_name"]}</a>' for x in LANGS)
    alts = "".join(f'<link rel="alternate" hreflang="{x}" href="{SITE}{lang_dir(x)}{slug}">' for x in LANGS)
    nav = t["nav"]
    socials = f'<li><a href="{tg()}">Telegram</a></li>'
    if CONFIG["instagram"]: socials += f'<li><a href="https://instagram.com/{CONFIG["instagram"]}">Instagram</a></li>'
    if CONFIG["email"]: socials += f'<li><a href="mailto:{CONFIG["email"]}">{CONFIG["email"]}</a></li>'
    return f"""<!DOCTYPE html>
<html lang="{t['html_lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:image" content="{SITE}assets/img/portrait.png">
<link rel="canonical" href="{SITE}{lang_dir(l)}{slug}">{'<meta name="robots" content="noindex">' if noindex else ''}
{alts}
<link rel="icon" href="{up}assets/img/circle.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@300;400;500&family=Prata&family=Tenor+Sans&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{up}assets/style.css">
</head>
<body>
<header class="top"><div class="wrap">
  <a class="brand" href="{home}"><img src="{up}assets/img/circle.svg" alt="">Albera</a>
  <nav class="nav" id="nav">
    <a href="{href('consultations/')}"{cur('consultations/')}>{nav['consult']}</a>
    <a href="{href('about/')}"{cur('about/')}>{nav['about']}</a>
    <a href="{href('dj/')}"{cur('dj/')}>{nav['dj']}</a>
    <a href="{href('contacts/')}"{cur('contacts/')}>{nav['contacts']}</a>
    <a class="btn" href="{href('contacts/')}">{nav['book']}</a>
  </nav>
  <div class="lang">{langs}</div>
  <button class="burger" aria-label="Menu" aria-controls="nav" aria-expanded="false"><span></span><span></span><span></span></button>
</div></header>
<main>
{body.replace('%HOME%', home).replace('%UP%', up)}
</main>
<footer><div class="wrap">
  <div><a class="brand" href="{home}"><img src="{up}assets/img/circle.svg" alt="">Albera</a><p style="margin-top:12px">{txt(t['footer_about'])}</p></div>
  <div><b>{t['footer_nav']}</b><ul>
    <li><a href="{href('consultations/')}">{nav['consult']}</a></li><li><a href="{href('about/')}">{nav['about']}</a></li>
    <li><a href="{href('dj/')}">{nav['dj']}</a></li><li><a href="{href('contacts/')}">{nav['contacts']}</a></li></ul></div>
  <div><b>{t['footer_contacts']}</b><ul>{socials}</ul></div>
  <div class="small">© {date.today().year} {t['rights']} · {txt(t['role'])} · <a href="{href('privacy/')}">{t['privacy']}</a></div>
</div></footer>
<script>
{{const b=document.querySelector('.burger'),n=document.getElementById('nav');
b.addEventListener('click',()=>{{const o=n.classList.toggle('open');b.setAttribute('aria-expanded',o)}});}}
</script>
</body>
</html>
"""

def cta(t):
    return f"""<section class="band cream cta"><div class="wrap">
  <img src="%UP%assets/img/circle.svg" alt="">
  <h2>{txt(t['cta_h2'])}</h2><p class="lead">{txt(t['cta_p'])}</p>
  <div class="actions"><a class="btn" href="{tg()}">{txt(t['cta_btn'])}</a></div>
</div></section>"""

def home(l):
    t = T[l]
    withc = "".join(f'<div class="card"><span class="num">{i+1}</span><h3>{txt(h)}</h3><p>{txt(p)}</p></div>' for i, (h, p) in enumerate(t["with"]))
    fmt = "".join(f'<div class="card accent"><h3>{txt(h)}</h3><p>{txt(p)}</p><p><b>{txt(pr)}</b></p></div>' for h, p, pr in t["fmt"])
    faq = "".join(f'<details><summary>{txt(q)}</summary><p>{txt(a)}</p></details>' for q, a in t["faq"])
    body = f"""<section class="hero"><div class="wrap">
  <div class="hero-text">
    <span class="who">{txt(t['role'])}</span>
    <div class="rule"></div>
    <h1>{raw(t['hero_h1'])}</h1>
    <p class="lead" style="margin-top:24px">{txt(t['hero_lead'])}</p>
    <div class="actions"><a class="btn" href="%HOME%contacts/">{txt(t['hero_btn'])}</a><a class="btn ghost" href="#with">{txt(t['hero_btn2'])}</a></div>
  </div>
  <div class="hero-photo"><picture><source srcset="%UP%assets/img/portrait.webp" type="image/webp"><img src="%UP%assets/img/portrait.png" width="924" height="908" alt="Albera Rogova"></picture></div>
</div></section>
<section class="band" id="with"><div class="wrap">
  <span class="label">{txt(t['with_label'])}</span><h2>{txt(t['with_h2'])}</h2>
  <div class="grid g4" style="margin-top:28px">{withc}</div>
</div></section>
<section class="band mist"><div class="wrap split">
  <div><span class="label">{txt(t['how_label'])}</span><h2>{txt(t['how_h2'])}</h2>{''.join(f'<p>{txt(p)}</p>' for p in t['how_p'])}</div>
  <blockquote class="quote">{txt(t['how_quote'])}</blockquote>
</div></section>
<section class="band"><div class="wrap split">
  <img src="%UP%assets/img/circle.svg" alt="" style="max-width:300px;margin:0 auto;opacity:.45">
  <div><span class="label">{txt(t['about_label'])}</span><h2>{txt(t['about_h2'])}</h2><p class="lead">{txt(t['about_short'])}</p>
  <div class="actions"><a class="btn ghost" href="%HOME%about/">{txt(t['about_more'])}</a></div></div>
</div></section>
<section class="band cream"><div class="wrap">
  <span class="label">{txt(t['fmt_label'])}</span><h2>{txt(t['fmt_h2'])}</h2>
  <div class="grid g2" style="margin-top:28px">{fmt}</div>
  <p style="margin-top:22px;color:var(--soft)">{txt(t['fmt_note'])}</p>
  <div class="actions"><a class="btn" href="%HOME%contacts/">{txt(t['hero_btn'])}</a></div>
</div></section>
<section class="band dj-hero"><div class="wrap split">
  <div><span class="label">{txt(t['faces_label'])}</span><h2>{txt(t['faces_h2'])}</h2><p>{txt(t['faces_p'])}</p></div>
  <div><a class="btn ghost" href="%HOME%dj/">{txt(t['faces_btn'])}</a></div>
</div></section>
<section class="band"><div class="wrap" style="max-width:900px">
  <span class="label">{txt(t['faq_label'])}</span><h2>{txt(t['faq_h2'])}</h2>{faq}
</div></section>
{cta(t)}"""
    return page(l, "", t["home_title"], t["home_desc"], body)

def consult(l):
    t = T[l]
    forl = "".join(f"<li>{txt(x)}</li>" for x in t["c_for"])
    steps = "".join(f"<li><div><h3>{txt(h)}</h3><p>{txt(p)}</p></div></li>" for h, p in t["c_steps"])
    prices = "".join(f'<div class="price"><b>{txt(a)}</b><span>{txt(b)}</span><span>{txt(c)}</span></div>' for a, b, c in t["c_prices"])
    body = f"""<section class="band hero"><div class="wrap" style="display:block;padding-top:0">
  <span class="label">{txt(t['role'])}</span><h1>{txt(t['c_h1'])}</h1><p class="lead" style="margin-top:22px">{txt(t['c_lead'])}</p>
  <div class="actions"><a class="btn" href="%HOME%contacts/">{txt(t['hero_btn'])}</a></div>
</div></section>
<section class="band"><div class="wrap split">
  <div><span class="label">{txt(t['c_for_label'])}</span><h2>{txt(t['c_for_h2'])}</h2></div>
  <ul style="margin:0;padding-left:1.1em;display:grid;gap:10px">{forl}</ul>
</div></section>
<section class="band mist"><div class="wrap split" style="align-items:start">
  <div><span class="label">{txt(t['c_steps_label'])}</span><h2>{txt(t['c_steps_h2'])}</h2></div>
  <ol class="steps">{steps}</ol>
</div></section>
<section class="band"><div class="wrap split" style="align-items:start">
  <div><span class="label">{txt(t['c_price_label'])}</span><h2>{txt(t['c_price_h2'])}</h2><p style="color:var(--soft)">{txt(t['fmt_note'])}</p></div>
  <div>{prices}<p style="margin-top:18px;color:var(--soft)">{txt(t['c_rules'])}</p></div>
</div></section>
<section class="band cream"><div class="wrap" style="max-width:900px">
  <h2>{txt(t['c_ethics_h2'])}</h2><p class="lead">{txt(t['c_ethics'])}</p>
</div></section>
<section class="band"><div class="wrap" style="max-width:900px"><h2>{txt(t['faq_h2'])}</h2>{''.join(f'<details><summary>{txt(q)}</summary><p>{txt(a)}</p></details>' for q, a in t['faq'])}</div></section>
{cta(t)}"""
    return page(l, "consultations/", t["c_title"], t["c_desc"], body)

def about(l):
    t = T[l]
    edu = "".join(f'<div class="price"><span>{txt(x)}</span></div>' for x in t["a_edu"])
    vals = "".join(f"<span>{txt(v)}</span>" for v in t["a_values"])
    body = f"""<section class="hero"><div class="wrap">
  <div class="hero-text"><span class="who">{txt(t['role'])}</span><div class="rule"></div><h1>{txt(t['a_h1'])}</h1><p class="lead" style="margin-top:22px">{txt(t['a_lead'])}</p></div>
  <div class="hero-photo"><picture><source srcset="%UP%assets/img/portrait.webp" type="image/webp"><img src="%UP%assets/img/portrait.png" width="924" height="908" alt="Albera Rogova"></picture></div>
</div></section>
<section class="band"><div class="wrap prose"><h2>{txt(t['a_story_h2'])}</h2><p>{txt(t['a_story'])}</p></div></section>
<section class="band mist"><div class="wrap split" style="align-items:start"><h2>{txt(t['a_edu_h2'])}</h2><div>{edu}</div></div></section>
<section class="band"><div class="wrap split">
  <div><h2>{txt(t['a_values_h2'])}</h2><div class="values">{vals}</div></div><p class="lead">{txt(t['a_values_p'])}</p>
</div></section>
<section class="band cream"><div class="wrap split">
  <div><h2>{txt(t['a_more_h2'])}</h2><p>{txt(t['a_more'])}</p></div>
  <div><a class="btn ghost" href="%HOME%dj/">DJ Albera</a></div>
</div></section>
{cta(t)}"""
    return page(l, "about/", t["a_title"], t["a_desc"], body)

def dj(l):
    t = T[l]
    today = date.today().isoformat()
    evs = list(EVENTS)
    if not EVENT["date"] or EVENT["date"] >= today:
        evs.append({"date": EVENT["date"] or "9999-12-31", "soon": not EVENT["date"],
                    "title": {x: E[x]["h1"] for x in LANGS}, "place": {x: f'{EVENT["venue"]}, Buenos Aires' for x in LANGS},
                    "price": f'{EVENT["price_usd"]} USD', "link": "%HOME%" + EVENT["slug"], "btn": {x: E[x]["book_btn"] for x in LANGS}})
    up = sorted([e for e in evs if e["date"] >= today], key=lambda e: e["date"])
    mon = MONTHS[l].split()
    if up:
        ev = ""
        for e in up:
            y, m, d = e["date"].split("-")
            g = lambda k: e.get(k, {}).get(l, "") if isinstance(e.get(k), dict) else e.get(k, "")
            dt = f'<div class="date"><small>{txt(E[l]["date_soon"])}</small></div>' if e.get("soon") else f'<div class="date">{int(d)}<small>{mon[int(m)-1]} {y}</small></div>'
            ev += f'<div class="event">{dt}<div><h3>{txt(g("title"))}</h3><p style="margin:0;color:var(--soft)">{txt(g("place"))} {("· " + txt(e["price"])) if e.get("price") else ""}</p></div><a class="btn" href="{html.escape(e["link"])}">{txt(g("btn") or t["d_reg"])}</a></div>'
    else:
        ev = f'<div class="empty">{txt(t["d_empty"])}<div class="actions" style="justify-content:center"><a class="btn ghost" href="{tg()}">Telegram</a></div></div>'
    links = f'<a class="btn ghost" href="{CONFIG["dj_channel"] or tg()}">{txt(t["d_follow"])}</a>'
    if CONFIG["mixcloud"]: links = f'<a class="btn" href="{CONFIG["mixcloud"]}">{txt(t["d_mix"])}</a>' + links
    body = f"""<section class="band dj-hero"><div class="wrap">
  <span class="label">DJ</span><h1>{txt(t['d_h1'])}</h1><p class="lead" style="margin-top:22px">{txt(t['d_lead'])}</p>
  <div class="actions">{links}</div>
</div></section>
<section class="band"><div class="wrap"><h2>{txt(t['d_events_h2'])}</h2>{ev}</div></section>
<section class="band mist"><div class="wrap prose"><h2>{txt(t['d_about_h2'])}</h2><p>{txt(t['d_about'])}</p></div></section>"""
    return page(l, "dj/", t["d_title"], t["d_desc"], body)

def contacts(l):
    t = T[l]
    body = f"""<section class="band hero"><div class="wrap" style="display:block;padding-top:0;max-width:900px">
  <span class="label">{txt(t['role'])}</span><h1>{txt(t['k_h1'])}</h1><p class="lead" style="margin-top:22px">{txt(t['k_lead'])}</p>
  <div class="actions"><a class="btn" href="{tg()}">{txt(t['cta_btn'])}</a></div>
  <p style="margin-top:14px;color:var(--soft)">Telegram: @{html.escape(CONFIG['telegram'])}</p>
</div></section>
<section class="band"><div class="wrap" style="max-width:900px"><h2>{txt(t['k_after_h2'])}</h2><p class="lead">{txt(t['k_after'])}</p></div></section>"""
    return page(l, "contacts/", t["k_title"], t["k_desc"], body)

def privacy(l):
    t = T[l]
    pb = t["p_body"] if isinstance(t["p_body"], list) else [t["p_body"]]
    paras = "".join(f'<h2>{txt(x[3:])}</h2>' if x.startswith("## ") else f'<p>{txt(x)}</p>' for x in pb)
    body = f'<section class="band"><div class="wrap prose"><h1>{txt(t["p_title"])}</h1><div style="margin-top:24px">{paras}</div></div></section>'
    return page(l, "privacy/", t["p_title"], t["p_title"], body)

# ---------- Событие: презентация альбома ----------
def _ev_date(l):
    if not EVENT["date"]:
        return E[l]["date_soon"]
    y, m, d = EVENT["date"].split("-")
    return f'{int(d)} {MONTHS_FULL[l][int(m)-1]} {y}'

MONTHS_FULL = {"ru": "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split(),
               "es": "de enero|de febrero|de marzo|de abril|de mayo|de junio|de julio|de agosto|de septiembre|de octubre|de noviembre|de diciembre".split("|"),
               "en": "January February March April May June July August September October November December".split()}

def _ml(v, l): return v.get(l, "") if isinstance(v, dict) else v

def _amount(n): return f"{n:,}".replace(",", " ")

def event_page(l):
    e, t = E[l], T[l]
    from urllib.parse import quote
    maps = "https://www.google.com/maps/search/?api=1&query=" + quote(EVENT["map_query"])
    embed = "https://www.google.com/maps?q=" + quote(EVENT["map_query"]) + "&output=embed"
    inc = "".join(f'<div class="card"><span class="num">{i+1}</span><h3>{txt(h)}</h3><p>{txt(p)}</p></div>' for i, (h, p) in enumerate(e["inc"]))
    vdir = os.path.join(ROOT, "assets", "img", "venue")
    photos = sorted(f for f in os.listdir(vdir) if f.lower().endswith((".jpg", ".jpeg", ".webp", ".png"))) if os.path.isdir(vdir) else []
    if photos:
        gal = "".join(f'<img src="%UP%assets/img/venue/{html.escape(f)}" alt="{html.escape(EVENT["venue"])}" loading="lazy">' for f in photos[:4])
    else:
        gal = "".join(f'<div class="slot">{txt(e["photo_slot"])} {i}</div>' for i in (1, 2, 3))
    guests = "".join(f'<option value="{n}">{n}</option>' for n in range(1, EVENT["max_guests"] + 1))
    facts = f"""<ul class="facts">
    <li><b>{txt(_ev_date(l))}</b><span>{txt(EVENT['time'])}</span></li>
    <li><b>{txt(EVENT['venue'])}</b><span>{txt(EVENT['address'])}</span></li>
    <li><b>{EVENT['price_usd']} USD</b><span>{txt(e['inc'][2][0])} · {txt(e['inc'][3][0])}</span></li>
  </ul>"""
    video = ""
    if EVENT.get("video"):
        vid = html.escape(EVENT["video"])
        video = f"""<section class="band cream"><div class="wrap">
  <span class="label">{txt(e['video_label'])}</span><h2>{txt(e['video_h2'])}</h2><p class="lead">{txt(e['video_p'])}</p>
  <div class="video"><iframe src="https://www.youtube-nocookie.com/embed/{vid}" title="{html.escape(e['video_h2'])}" loading="lazy" allow="accelerometer; encrypted-media; gyroscope; picture-in-picture; fullscreen" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe></div>
</div></section>"""
    cfg = json.dumps({"ep": EVENT["booking_endpoint"], "lang": l, "err": e["f_error"], "sending": e["f_sending"]}, ensure_ascii=False)
    body = f"""<section class="band dj-hero ev-hero"><div class="wrap">
  <span class="label">{txt(e['label'])}</span><h1>{txt(e['h1'])}</h1>
  <p class="lead" style="margin-top:22px">{txt(e['lead'])}</p>
  {facts}
  <div class="actions"><a class="btn" href="#book" data-book>{txt(e['book_btn'])}</a><a class="btn ghost" href="{maps}" target="_blank" rel="noopener">{txt(e['map_btn'])}</a></div>
</div></section>
<section class="band"><div class="wrap">
  <span class="label">{txt(e['inc_label'])}</span><h2>{txt(e['inc_h2'])}</h2>
  <div class="grid g4" style="margin-top:28px">{inc}</div>
  <p class="lead inc-note">{txt(e['inc_note'])}</p>
</div></section>
{video}
<section class="band mist"><div class="wrap prose">
  <span class="label">{txt(e['guest_label'])}</span><h2>{txt(e['guest_h2'])}</h2>
  <p class="lead">{txt(e['guest_p'])}</p>
  <div class="actions"><a class="btn ghost" href="https://instagram.com/{EVENT['guest_instagram']}" target="_blank" rel="noopener">Instagram @{html.escape(EVENT['guest_instagram'])}</a></div>
</div></section>
<section class="band"><div class="wrap">
  <span class="label">{txt(e['venue_label'])}</span><h2>{txt(e['venue_h2'])}</h2>
  <p class="lead">{txt(e['venue_p'])} {txt(EVENT['address'])}.</p>
  <div class="gallery">{gal}</div>
  <iframe class="map" src="{embed}" loading="lazy" referrerpolicy="no-referrer-when-downgrade" title="{html.escape(EVENT['venue'])}"></iframe>
</div></section>
<section class="band cream" id="price"><div class="wrap split">
  <div><span class="label">{txt(e['price_label'])}</span><h2>{txt(e['price_h2'])}</h2><p>{txt(e['price_p'])}</p></div>
  <div><p class="lead">{txt(e['form_p'])}</p><div class="actions"><a class="btn" href="#book" data-book>{txt(e['book_btn'])}</a></div></div>
</div></section>
<dialog class="modal" id="book" aria-labelledby="book-h">
  <form class="form" id="bookform" novalidate>
    <button class="x" type="button" aria-label="{html.escape(e['close'])}" data-close>×</button>
    <span class="label">{txt(e['form_label'])} · {EVENT['price_usd']} USD</span>
    <h3 id="book-h">{txt(e['form_h2'])}</h3>
    <p class="note">{txt(_ev_date(l))}, {txt(EVENT['time'])} · {txt(EVENT['venue'])}</p>
    <label>{txt(e['f_name'])}<input name="name" required autocomplete="name" maxlength="120"></label>
    <label>{txt(e['f_tg'])}<input name="telegram" required maxlength="60" placeholder="@username" pattern="@?[A-Za-z0-9_]{{4,32}}"></label>
    <label>{txt(e['f_phone'])}<input name="phone" type="tel" autocomplete="tel" maxlength="40"></label>
    <label>{txt(e['f_guests'])}<select name="guests">{guests}</select></label>
    <label class="hp" aria-hidden="true">Website<input name="website" tabindex="-1" autocomplete="off"></label>
    <label class="check"><input type="checkbox" name="consent" value="yes" required><span>{txt(e['f_consent'])} <a href="%HOME%privacy/" target="_blank">{txt(e['f_policy'])}</a></span></label>
    <button class="btn" type="submit">{txt(e['f_submit'])}</button>
    <p class="form-msg" role="alert" hidden></p>
  </form>
</dialog>
<script>
{{const C={cfg},dlg=document.getElementById('book'),f=document.getElementById('bookform'),m=f.querySelector('.form-msg'),b=f.querySelector('button[type=submit]');
const open=ev=>{{if(ev)ev.preventDefault();if(dlg.showModal){{dlg.showModal()}}else{{dlg.setAttribute('open','')}};f.querySelector('input[name=name]').focus()}};
document.querySelectorAll('[data-book]').forEach(a=>a.addEventListener('click',open));
dlg.querySelector('[data-close]').addEventListener('click',()=>dlg.close());
dlg.addEventListener('click',ev=>{{if(ev.target===dlg)dlg.close()}});
if(location.hash==='#book')open();
f.addEventListener('submit',async ev=>{{ev.preventDefault();m.hidden=true;
 if(!f.checkValidity()){{f.reportValidity();return}}
 const d=new FormData(f);if(d.get('website'))return;
 const id='AL'+Date.now().toString(36).slice(-4).toUpperCase()+Math.random().toString(36).slice(2,5).toUpperCase();
 d.delete('website');d.set('id',id);d.set('lang',C.lang);d.set('telegram','@'+String(d.get('telegram')).replace(/^@/,''));
 const txt=b.textContent;b.disabled=true;b.textContent=C.sending;
 try{{if(C.ep){{await fetch(C.ep,{{method:'POST',mode:'no-cors',body:new URLSearchParams(d)}})}}else{{console.warn('booking_endpoint не задан: заявка не сохранена')}}
  location.href='pay/?id='+id+'&g='+d.get('guests');
 }}catch(err){{m.textContent=C.err;m.hidden=false;b.disabled=false;b.textContent=txt}}
}});}}
</script>"""
    return page(l, EVENT["slug"], e["title"], e["desc"], body)

def pay_page(l):
    e = E[l]
    cards = ""
    for p in EVENT["pay"]:
        cards += f"""<div class="card accent pay" data-amount="{p['amount']}" data-cur="{p['cur']}">
    <h3>{txt(_ml(p['name'], l))}</h3>
    <p class="sum"><span class="total">{_amount(p['amount'])}</span> {p['cur']}</p>
    <p class="req"><small>{txt(_ml(p['field'], l))}</small><code>{html.escape(p['value'])}</code>
    <button class="btn ghost copy" type="button" data-copy="{html.escape(p['value'])}">{txt(e['copy'])}</button></p>
  </div>"""
    cfg = json.dumps({"tg": CONFIG["telegram"], "msg": e["paid_msg"], "copied": e["copied"], "copy": e["copy"]}, ensure_ascii=False)
    body = f"""<section class="band dj-hero"><div class="wrap">
  <span class="label">{txt(e['pay_label'])}</span><h1>{txt(e['pay_h1'])}</h1>
  <p class="lead" style="margin-top:22px">{txt(e['pay_lead'])}</p>
  <ul class="facts">
    <li><b id="bid">—</b><span>{txt(e['pay_num'])}</span></li>
    <li><b id="bg">1</b><span>{txt(e['pay_guests'])}</span></li>
    <li><b>{txt(_ev_date(l))}</b><span>{txt(EVENT['venue'])} · {txt(EVENT['time'])}</span></li>
  </ul>
</div></section>
<section class="band"><div class="wrap">
  <span class="label">{txt(e['pay_total'])}</span>
  <div class="grid g3" style="margin-top:18px">{cards}</div>
  <div class="paid">
    <p>{txt(e['paid_note'])}</p>
    <a class="btn" id="paid" href="{tg()}" target="_blank" rel="noopener">{txt(e['paid_btn'])}</a>
  </div>
  <p style="color:var(--soft)"><a href="%HOME%{EVENT['slug']}">{txt(e['back'])}</a></p>
</div></section>
<script>
{{const C={cfg},q=new URLSearchParams(location.search),id=(q.get('id')||'').replace(/[^A-Za-z0-9_-]/g,'').slice(0,40),g=Math.max(1,Math.min(20,parseInt(q.get('g'))||1));
if(id){{document.getElementById('bid').textContent=id;document.getElementById('paid').href='https://t.me/'+C.tg+'?text='+encodeURIComponent(C.msg+id)}}
document.getElementById('bg').textContent=g;
document.querySelectorAll('.pay').forEach(c=>{{c.querySelector('.total').textContent=(+c.dataset.amount*g).toLocaleString('ru-RU')}});
document.querySelectorAll('.copy').forEach(x=>x.addEventListener('click',async()=>{{try{{await navigator.clipboard.writeText(x.dataset.copy);x.textContent=C.copied;setTimeout(()=>x.textContent=C.copy,1600)}}catch(e){{}}}}));}}
</script>"""
    return page(l, EVENT["slug"] + "pay/", e["pay_title"], e["pay_title"], body, noindex=True)

BUILDERS = {"": home, "consultations/": consult, "about/": about, "dj/": dj, "contacts/": contacts, "privacy/": privacy,
            EVENT["slug"]: event_page, EVENT["slug"] + "pay/": pay_page}

def main():
    n = 0
    for l in LANGS:
        for slug in PAGES:
            path = os.path.join(ROOT, lang_dir(l), slug, "index.html")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(BUILDERS[slug](l))
            n += 1
    with open(os.path.join(ROOT, "404.html"), "w", encoding="utf-8") as f:
        f.write(page("ru", "", "404", "", '<section class="band"><div class="wrap"><h1>404</h1><p class="lead" style="margin-top:20px">Такой страницы нет. Page not found.</p><div class="actions"><a class="btn" href="/">albera.pro</a></div></div></section>').replace('href="', 'href="/').replace('href="/http', 'href="http').replace('href="//', 'href="/').replace('src="', 'src="/'))
    urls = "".join(f"<url><loc>{SITE}{lang_dir(l)}{s}</loc></url>" for l in LANGS for s in PAGES if s != "privacy/" and not s.endswith("pay/"))
    open(os.path.join(ROOT, "sitemap.xml"), "w").write(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>')
    open(os.path.join(ROOT, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nSitemap: {SITE}sitemap.xml\n")
    print(f"built {n} pages")

if __name__ == "__main__":
    main()
