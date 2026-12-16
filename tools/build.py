#!/usr/bin/env python3
"""Build the podcast player site: per-topic pages, index, and (optionally) per-topic PDFs.

    python3 tools/build.py            # pages only
    python3 tools/build.py --pdf      # pages + PDFs (needs google-chrome / chromium on PATH)
    python3 tools/build.py --pdf --only SLUG [SLUG...]

Inputs (repo-relative):
    data/topics.json          list of {slug, audio, category, title}
    data/segments/<slug>.json Whisper segments [{start,end,text}]
    notes/<slug>.md           optional revision notes (Markdown, rendered with pandoc)
    tools/site.json           site config {name, key, exam, colors{category:hex}, titles{slug:title}}
Outputs:
    players/<slug>.html, players/index.html, players/assets/*, pdf/<slug>.pdf
"""
import json, os, sys, html, shutil, subprocess, tempfile, re
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from recut import recut
from corrections import fix

E = html.escape
CFG = json.load(open(os.path.join(HERE, 'site.json'), encoding='utf-8'))
VERSION = '2'

def fmt(t):
    t = int(t); return f'{t // 60}:{t % 60:02d}'

def md_to_html(md_path):
    if not os.path.exists(md_path): return None
    out = subprocess.run(['pandoc', '-f', 'gfm+pipe_tables', '-t', 'html5', '--wrap=none', md_path], capture_output=True, text=True, check=True).stdout
    out = re.sub(r'^\s*<h1[^>]*>.*?</h1>', '', out, count=1, flags=re.S)
    # wrap the first "Gist" section in a highlighted box
    out = re.sub(r'(<h2[^>]*>\s*(?:The )?gist[^<]*</h2>)(.*?)(?=<h2)', r'<div class="gist">\1\2</div>', out, count=1, flags=re.I | re.S)
    return out

def load():
    topics = json.load(open(os.path.join(ROOT, 'data', 'topics.json'), encoding='utf-8'))
    for t in topics:
        t['title'] = CFG.get('titles', {}).get(t['slug'], t['title'])
        segs = json.load(open(os.path.join(ROOT, 'data', 'segments', t['slug'] + '.json'), encoding='utf-8'))
        for s in segs: s['text'] = fix(s['text'])
        t['segs'] = segs
        t['cut'] = recut(segs)
        t['notes'] = md_to_html(os.path.join(ROOT, 'notes', t['slug'] + '.md'))
        t['has_pdf'] = os.path.exists(os.path.join(ROOT, 'pdf', t['slug'] + '.pdf'))
    return topics

def seg_html(u, ts=False):
    extra = f'<span class="ts">{fmt(u["start"])}</span>' if ts else ''
    return f'<span class="seg" data-t="{u["start"]}">{E(u["text"])}</span>{extra} '

def paragraphs(units, per=4):
    """Group answer sentences into short paragraphs (new paragraph at long pauses or every `per` sentences)."""
    out, cur = [], []
    for i, u in enumerate(units):
        cur.append(u)
        gap = units[i + 1]['start'] - u['end'] if i + 1 < len(units) else 0
        if len(cur) >= per or gap > 1.2:
            out.append(cur); cur = []
    if cur: out.append(cur)
    return out

def topic_page(t, prev, nxt, n_idx, total):
    cut = t['cut']; parts = []
    if cut['intro']:
        parts.append('<div class="intro"><span class="lbl">Introduction / case</span>' + ''.join(seg_html(u) for u in cut['intro']) + '</div>')
    for i, c in enumerate(cut['qa'], 1):
        q = ''.join(seg_html(u) for u in c['q'])
        a = ''.join('<p>' + ''.join(seg_html(u) for u in p) + '</p>' for p in paragraphs(c['a']))
        parts.append(f'<div class="card" id="q{i}"><div class="que"><span class="qn">Q{i}</span><div>{q}</div></div><div class="ans">{a}</div></div>')
    notes = t['notes'] or '<div class="empty-notes">Revision notes for this topic are coming soon.</div>'
    data = dict(key=CFG['key'], site=CFG['name'], slug=t['slug'], title=t['title'], category=t['category'],
                prev=dict(slug=prev['slug'], href=prev['slug'] + '.html', title=prev['title']) if prev else None,
                next=dict(slug=nxt['slug'], href=nxt['slug'] + '.html', title=nxt['title']) if nxt else None)
    audio_src = '../' + t['audio'].replace(' ', '%20')
    pdf = f'<a class="pdf" href="../pdf/{t["slug"]}.pdf" download>⬇ PDF</a>' if t['has_pdf'] else ''
    acc = CFG['colors'].get(t['category'], '#10b981')
    return f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{E(t["title"])} · {E(t["category"])} · {E(CFG["name"])}</title>
<link rel="stylesheet" href="assets/player.css?v={VERSION}">
<style>:root{{--acc:{acc}}}</style>
</head><body>
<header class="top">
  <div class="crumbs"><a href="index.html">← All topics</a><span>{E(t["category"])} · {n_idx} of {total}</span><span class="sp"></span><span class="kbd">Space play · ←/→ seek · [ ] speed · / search</span></div>
  <h1><small>{E(CFG["exam"])} · {E(t["category"])}</small>{E(t["title"])}</h1>
  <audio id="audio" src="{audio_src}" preload="metadata"></audio>
  <div class="transport">
    <button id="btn-back" title="Back 15 s">↺15</button>
    <button id="btn-play">▶</button>
    <button id="btn-fwd" title="Forward 15 s">15↻</button>
    <button id="btn-speed" title="Playback speed">1×</button>
    <div class="timeline"><span id="t-cur">0:00</span><div class="track"><div class="rail"></div><div id="bar-fill"></div><input id="bar" type="range" min="0" max="1000" value="0" aria-label="Seek"></div><span id="t-dur">--:--</span></div>
  </div>
  <div class="toggles">
    <button id="btn-follow" title="Keep the current line in view">Auto-scroll</button>
    <button id="btn-practice" title="Blur answers so you can answer first">Practice mode</button>
    <button id="btn-auto" title="Play the next topic when this one ends">Autoplay next</button>
    <button id="btn-done">Mark listened</button>
    {pdf}
  </div>
</header>
<nav class="bar2">
  <button class="tab on" data-pane="pane-qa">Viva Q&amp;A ({len(cut["qa"])})</button>
  <button class="tab" data-pane="pane-notes">Revision notes</button>
  <span class="sp"></span>
  <div class="searchwrap"><input id="search" type="search" placeholder="Search transcript…"><span id="hits"></span></div>
</nav>
<main id="main"><div class="wrap">
  <div id="resume" hidden>Resume from <b></b>? <button class="go">Resume</button><button class="x" aria-label="Dismiss">×</button></div>
  <section class="pane" id="pane-qa">{"".join(parts)}</section>
  <section class="pane" id="pane-notes" hidden><article class="notes">{notes}</article></section>
</div></main>
<footer class="foot">
  <div id="caption"></div>
  <div class="nav">{f'<a href="{prev["slug"]}.html">← {E(prev["title"])}</a>' if prev else '<span></span>'}{f'<a href="{nxt["slug"]}.html">{E(nxt["title"])} →</a>' if nxt else '<span></span>'}</div>
</footer>
<script>window.TOPIC={json.dumps(data, ensure_ascii=False)};</script>
<script src="assets/player.js?v={VERSION}"></script>
</body></html>'''

def index_page(topics):
    cats = []
    for t in topics:
        if t['category'] not in cats: cats.append(t['category'])
    blocks = []
    for c in cats:
        col = CFG['colors'].get(c, '#64748b')
        items = [t for t in topics if t['category'] == c]
        cards = ''.join(f'<a class="tc" data-slug="{t["slug"]}" href="{t["slug"]}.html"><span class="tick">✓</span><span class="tt">{E(t["title"])}</span><span class="meta">{len(t["cut"]["qa"])} Qs · {fmt(t["segs"][-1]["end"])}{" · notes" if t["notes"] else ""}</span><span class="bar"><i></i></span></a>' for t in items)
        blocks.append(f'<section class="cat" style="--c:{col}"><h2><span class="dot"></span>{E(c)} <span class="cnt" data-cat="{E(c)}"></span></h2><div class="grid">{cards}</div></section>')
    total_h = sum(t['segs'][-1]['end'] for t in topics) / 3600
    return f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{E(CFG["name"])}</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;background:#0f172a;color:#e2e8f0;min-height:100vh;padding:28px 18px 60px}}
.hd{{text-align:center;margin-bottom:22px}}.hd h1{{font-size:1.6rem;font-weight:800;color:#f8fafc}}.hd p{{color:#64748b;font-size:.85rem;margin-top:6px}}
.wrap{{max-width:1100px;margin:0 auto}}
.prog{{max-width:520px;margin:0 auto 18px;font-size:.8rem;color:#94a3b8;text-align:center}}
.prog .pb{{height:6px;background:#1e293b;border-radius:3px;margin-top:6px;overflow:hidden}}.prog .pb i{{display:block;height:100%;background:#10b981;width:0}}
#cont{{display:none;max-width:520px;margin:0 auto 18px;background:#064e3b;border:1px solid #10b981;border-radius:10px;padding:12px 16px;text-decoration:none;color:#d1fae5}}
#cont b{{color:#fff}}
.tools{{max-width:520px;margin:0 auto 26px;display:flex;gap:8px}}
.tools input{{flex:1;padding:10px 14px;border:1px solid #334155;border-radius:8px;background:#1e293b;color:#e2e8f0;font-size:.9rem;outline:none}}
.tools select{{padding:8px;border:1px solid #334155;border-radius:8px;background:#1e293b;color:#e2e8f0}}
.cat{{margin-bottom:30px}}.cat h2{{display:flex;align-items:center;gap:10px;font-size:.72rem;text-transform:uppercase;letter-spacing:.12em;color:#94a3b8;margin-bottom:12px}}
.dot{{width:10px;height:10px;border-radius:50%;background:var(--c)}}.cnt{{color:#475569;letter-spacing:0}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:10px}}
.tc{{position:relative;display:block;background:#1e293b;border:1px solid #334155;border-left:3px solid var(--c);border-radius:8px;padding:11px 14px 14px 14px;text-decoration:none;color:#e2e8f0;font-size:.88rem;line-height:1.35;overflow:hidden}}
.tc:hover{{border-color:var(--c);background:#243146}}
.tt{{display:block;padding-right:18px}}.meta{{display:block;font-size:.7rem;color:#64748b;margin-top:4px}}
.tick{{position:absolute;right:10px;top:9px;color:#10b981;font-weight:800;display:none}}.tc.done .tick{{display:block}}.tc.done .tt{{color:#94a3b8}}
.bar{{position:absolute;left:0;right:0;bottom:0;height:3px}}.bar i{{display:block;height:100%;background:var(--c);width:0}}
.hidden{{display:none}}
</style></head><body><div class="wrap">
<div class="hd"><h1>{E(CFG["name"])}</h1><p>{len(topics)} topics · {total_h:.1f} hours · viva Q&amp;A synced to audio, revision notes and PDFs</p></div>
<div class="prog"><span id="ptxt"></span><div class="pb"><i id="pbar"></i></div></div>
<a id="cont" href="#"></a>
<div class="tools"><input id="filter" type="search" placeholder="Filter topics…"><select id="show"><option value="all">All</option><option value="todo">Not listened</option><option value="done">Listened</option></select></div>
{"".join(blocks)}
</div>
<script>
(function(){{
const K={json.dumps(CFG["key"])};
const get=(k,d)=>{{try{{const v=localStorage.getItem(K+':'+k);return v===null?d:JSON.parse(v)}}catch(e){{return d}}}};
const done=get('done',{{}});const cards=[...document.querySelectorAll('.tc')];
let n=0;cards.forEach(c=>{{const s=c.dataset.slug;if(done[s]){{c.classList.add('done');n++}}
  const p=get('pos:'+s,0);
  const dur=(()=>{{const t=c.querySelector('.meta').textContent.split(' · ')[1].split(':');return (+t[0])*60+(+t[1])}})();
  if(p&&dur&&!done[s])c.querySelector('.bar i').style.width=Math.min(100,p/dur*100)+'%';}});
document.getElementById('ptxt').textContent=n+' of '+cards.length+' topics listened';
document.getElementById('pbar').style.width=(n/cards.length*100)+'%';
document.querySelectorAll('.cnt').forEach(e=>{{const cs=[...e.closest('.cat').querySelectorAll('.tc')];e.textContent=cs.filter(c=>c.classList.contains('done')).length+'/'+cs.length}});
const last=get('last',null);if(last&&last.slug){{const a=document.getElementById('cont');a.style.display='block';a.href=last.slug+'.html';
  a.innerHTML='▶ Continue: <b></b> <span style="opacity:.7"></span>';a.querySelector('b').textContent=last.title;a.querySelector('span').textContent='· '+last.category+' · '+Math.floor(last.t/60)+':'+String(Math.floor(last.t%60)).padStart(2,'0');}}
const f=document.getElementById('filter'),sh=document.getElementById('show');
function apply(){{const q=f.value.toLowerCase(),m=sh.value;cards.forEach(c=>{{const ok=(!q||c.textContent.toLowerCase().includes(q)||c.closest('.cat').querySelector('h2').textContent.toLowerCase().includes(q))&&(m==='all'||(m==='done')===c.classList.contains('done'));c.classList.toggle('hidden',!ok)}});
  document.querySelectorAll('.cat').forEach(s=>s.classList.toggle('hidden',!s.querySelector('.tc:not(.hidden)')))}}
f.addEventListener('input',apply);sh.addEventListener('change',apply);
}})();
</script></body></html>'''

def pdf_html(t):
    cut = t['cut']
    qa = []
    if cut['intro']:
        qa.append('<div class="intro"><b>Introduction / case.</b> ' + ' '.join(E(u['text']) for u in cut['intro']) + '</div>')
    for i, c in enumerate(cut['qa'], 1):
        a = ''.join('<p>' + ' '.join(E(u['text']) for u in p) + '</p>' for p in paragraphs(c['a']))
        qa.append(f'<div class="qa"><div class="q"><span>Q{i}</span> {" ".join(E(u["text"]) for u in c["q"])} <em>{fmt(c["q"][0]["start"])}</em></div><div class="a">{a}</div></div>')
    notes = t['notes'] or ''
    return f'''<!DOCTYPE html><html><head><meta charset="utf-8"><title>{E(t["title"])}</title><style>
@page{{size:A4;margin:16mm 14mm 16mm 14mm}}
body{{font-family:"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;font-size:10.3pt;color:#1e293b;line-height:1.5}}
.cover{{border-bottom:3px solid #0f766e;padding-bottom:8px;margin-bottom:14px}}
.cover small{{color:#0f766e;font-weight:700;letter-spacing:.08em;text-transform:uppercase;font-size:8.5pt}}
.cover h1{{font-size:19pt;margin:2px 0 2px}}.cover p{{color:#64748b;font-size:8.5pt;margin:0}}
h2{{font-size:13pt;color:#0f766e;border-bottom:1.5px solid #99f6e4;padding-bottom:2px;margin:16px 0 6px;break-after:avoid}}
h3{{font-size:11pt;color:#1e3a5f;margin:10px 0 4px;break-after:avoid}}
ul,ol{{margin:3px 0 7px;padding-left:18px}}li{{margin:1px 0}}
table{{border-collapse:collapse;width:100%;margin:6px 0 10px;font-size:9.2pt}}tr{{break-inside:avoid}}th,td{{border:1px solid #cbd5e1;padding:4px 6px;vertical-align:top;text-align:left}}th{{background:#f0fdfa}}
blockquote{{background:#eff6ff;border-left:3px solid #3b82f6;margin:6px 0;padding:5px 10px}}
.gist{{background:#ecfdf5;border:1px solid #a7f3d0;border-radius:6px;padding:2px 12px 6px}}
.part{{break-before:page}}
.intro{{background:#fef9c3;border-left:3px solid #f59e0b;padding:6px 10px;margin-bottom:10px;font-size:9.6pt}}
.qa{{margin-bottom:9px}}.q{{background:#1e3a5f;color:#fff;padding:5px 9px;border-radius:4px 4px 0 0;font-weight:600;break-after:avoid}}
.q span{{background:#3b82f6;border-radius:3px;padding:0 5px;font-size:8.5pt;margin-right:4px}}.q em{{float:right;font-style:normal;font-weight:400;color:#93c5fd;font-size:8.5pt}}
.a{{border:1px solid #e2e8f0;border-top:none;padding:5px 10px 2px;font-size:9.8pt}}.a p{{margin:0 0 5px}}
</style></head><body>
<div class="cover"><small>{E(CFG["exam"])} · {E(t["category"])}</small><h1>{E(t["title"])}</h1><p>{len(cut["qa"])} viva questions · {fmt(t["segs"][-1]["end"])} audio · Part 1: revision notes · Part 2: complete podcast transcript</p></div>
{notes}
<div class="{"part" if notes else ""}"><h2>Complete podcast transcript (viva Q&amp;A)</h2>{"".join(qa)}</div>
</body></html>'''

def chrome():
    for c in ('google-chrome', 'chromium', 'chromium-browser', 'chrome'):
        if shutil.which(c): return c
    sys.exit('No Chrome/Chromium found for PDF rendering')

def build(pdf=False, only=None):
    topics = load()
    out = os.path.join(ROOT, 'players')
    os.makedirs(os.path.join(out, 'assets'), exist_ok=True)
    for f in ('player.css', 'player.js'):
        shutil.copy(os.path.join(HERE, 'assets', f), os.path.join(out, 'assets', f))
    if pdf:
        os.makedirs(os.path.join(ROOT, 'pdf'), exist_ok=True)
        tmp = tempfile.mkdtemp()
        for t in topics:
            if only and t['slug'] not in only: continue
            h = os.path.join(tmp, 'p.html'); open(h, 'w', encoding='utf-8').write(pdf_html(t))
            dst = os.path.join(ROOT, 'pdf', t['slug'] + '.pdf')
            subprocess.run([chrome(), '--headless=new', '--no-sandbox', '--disable-gpu', '--no-pdf-header-footer', f'--print-to-pdf={dst}', 'file://' + h], check=True, capture_output=True)
            t['has_pdf'] = True
            print('pdf', t['slug'])
    for i, t in enumerate(topics):
        prev = topics[i - 1] if i > 0 else None
        nxt = topics[i + 1] if i + 1 < len(topics) else None
        open(os.path.join(out, t['slug'] + '.html'), 'w', encoding='utf-8').write(topic_page(t, prev, nxt, i + 1, len(topics)))
    open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(index_page(topics))
    print('built', len(topics), 'pages;', sum(1 for t in topics if t['notes']), 'with notes;', sum(1 for t in topics if t['has_pdf']), 'with pdf')

if __name__ == '__main__':
    a = sys.argv[1:]
    only = a[a.index('--only') + 1:] if '--only' in a else None
    build(pdf='--pdf' in a, only=only)
