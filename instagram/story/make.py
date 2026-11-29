#!/usr/bin/env python3
"""Story uretici. Kullanim: python3 make.py stories.json  ->  story.html
stories.json: [{"ad":"1130","kicker":"...","baslik":"Dekont <span>toplamak yok.</span>","maddeler":["..","..",".."],"alt":"Ayrıntısı bugünkü paylaşımda"}]
Sonra: node render.js .   (her biri kresapp-story-<ad>.jpg, 1080x1920)
Kural: tek basina "kreş" yazilmaz, her yerde "anaokulu ve kreş". Kart veliye aittir."""
import json,sys,html
d=json.load(open(sys.argv[1]))
C=['#1869F2','#FF7A00','#1F9D55']
out=['''<!DOCTYPE html><html lang="tr"><head><meta charset="UTF-8">
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600..800&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=block" rel="stylesheet">
<style>
:root{--ink:#1a1714;--soft:#5b544c;--paper:#fdf8f0;--line:#e9dfcf;--brand:#1869F2;--orange:#FF7A00}
*{box-sizing:border-box;margin:0}body{background:#888;font-family:'Plus Jakarta Sans',sans-serif;color:var(--ink)}
.s{width:1080px;height:1920px;position:relative;overflow:hidden;padding:270px 84px 330px;background:var(--paper);
background-image:linear-gradient(var(--line) 1px,transparent 1px),linear-gradient(90deg,var(--line) 1px,transparent 1px);background-size:54px 54px;display:flex;flex-direction:column}
.brand{display:flex;align-items:center;gap:16px;font:800 50px 'Bricolage Grotesque',sans-serif;letter-spacing:-.02em}
.brand img{width:76px;height:76px}.brand b{color:var(--orange)}
.kicker{margin-top:96px;font-size:28px;font-weight:800;letter-spacing:.14em;text-transform:uppercase;color:var(--soft)}
h1{margin-top:24px;font:800 112px/1.02 'Bricolage Grotesque',sans-serif;letter-spacing:-.04em}h1 span{color:var(--brand)}
.list{margin-top:64px;display:flex;flex-direction:column;gap:24px}
.row{display:flex;align-items:center;gap:26px;padding:30px 32px;background:#fff;border:2.5px solid var(--ink);border-radius:24px;box-shadow:7px 7px 0 var(--ink);font-size:38px;font-weight:700;line-height:1.25}
.dot{flex:none;width:28px;height:28px;border-radius:50%}
.foot{margin-top:auto;display:flex;flex-direction:column;align-items:flex-start;gap:26px}
.cta{display:inline-flex;padding:24px 36px;background:var(--orange);color:#fff;border:2.5px solid var(--ink);border-radius:20px;box-shadow:7px 7px 0 var(--ink);font-size:38px;font-weight:800}
.sub{font-size:32px;font-weight:700;color:var(--soft)}.sub b{color:var(--ink);font-family:'Bricolage Grotesque',sans-serif}
</style></head><body>''']
for s in d:
    rows=''.join(f'<div class="row"><span class="dot" style="background:{C[i%3]}"></span><span>{html.escape(m)}</span></div>' for i,m in enumerate(s['maddeler']))
    out.append(f'''<section class="s" id="{s['ad']}"><div class="brand"><img src="logo.png"><span><b>Kres</b>App</span></div>
<p class="kicker">{html.escape(s.get('kicker','Anaokulu ve kreşler için'))}</p><h1>{s['baslik']}</h1><div class="list">{rows}</div>
<div class="foot"><div class="cta">{html.escape(s.get('alt','Ayrıntısı bugünkü paylaşımda'))}</div><p class="sub">Kurumlar için 14 gün ücretsiz · <b>kres.app</b></p></div></section>''')
out.append('</body></html>')
open('story.html','w').write('\n'.join(out))
