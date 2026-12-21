#!/usr/bin/env python3
"""Ceroc weekly What's On guide: JSON in, 1080x1350 JPG and 1080x1920 MP4 out.

Usage: python3 make_whats_on.py guide.json out.jpg out.mp4
Images are looked up in ../whats-on/images next to this script (name without .jpg),
or can be given as a full path.

guide.json:
{"dates": "4 – 10 JAN", "kicker": "THIS WEEK AT CEROC", "banner": "", "festive": false,
 "rows": [
  {"day": "MON", "date": "4", "month": "JAN", "type": "class", "title": "Bradford on Avon",
   "venue": "St Margaret’s Hall", "time": "7.30–10.30pm", "image": "venue-bradford"},
  {"day": "WED", "date": "6", "type": "closed", "title": "Chippenham", "note": "Back Wed 13 Jan"},
  {"day": "SAT", "date": "9", "month": "JAN", "type": "event", "tag": "FREESTYLE",
   "title": "The Mix @ Salisbury", "venue": "Michael Herbert Hall, Wilton",
   "time": "8pm–midnight", "image": "the-mix-salisbury"}],
 "strip": "Beginners welcome every class night · No partner needed"}
"""
import html
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
KIT = HERE.parent / "whats-on"
ACCENT = "#F5A524"
FOCUS = {"venue-bradford": "50% 58%", "venue-salisbury": "50% 55%", "venue-swindon": "50% 36%",
         "venue-chippenham": "50% 65%", "venue-bath": "50% 62%"}
e = html.escape


def image(name):
    p = pathlib.Path(name)
    if not p.is_file():
        p = KIT / "images" / f"{name}.jpg"
    if not p.is_file():
        sys.exit(f"Image not found: {name}. Available: "
                 + ", ".join(sorted(x.stem for x in (KIT / "images").glob("*.jpg"))))
    return p.resolve()


def row_html(r, img_w, img_h, big):
    closed = r["type"] == "closed"
    if closed:
        return f"""<div class="row closed"><div class="when"><b>{e(r['day'])}</b><i>{e(r['date'])}</i></div>
<span class="tag shut">CLOSED</span><div class="ct">{e(r['title'])}</div><div class="note">{e(r.get('note', ''))}</div></div>"""
    event = r["type"] == "event"
    tag = r.get("tag") or ("EVENT" if event else "CLASS NIGHT")
    p = image(r["image"])
    sep = "<br>" if big else " · "
    return f"""<div class="row {'event' if event else ''}"><div class="when"><b>{e(r['day'])}</b><i>{e(r['date'])}</i><s>{e(r['month'])}</s></div>
<img src="{p.as_uri()}" style="width:{img_w}px;height:{img_h}px;object-position:{FOCUS.get(p.stem, '50% 30%')}">
<div class="txt"><span class="tag">{e(tag)}</span><div class="title">{e(r['title'])}</div>
<div class="venue">{e(r['venue'])}{sep}<em>{e(r['time'])}</em></div></div></div>"""


def main():
    data = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    out_jpg, out_mp4 = pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
    rows = data["rows"]
    n_open = sum(r["type"] != "closed" for r in rows)
    n_shut = len(rows) - n_open
    if n_open == 0 or n_open > 7:
        sys.exit("Needs 1 to 7 open rows")
    space = 1350 - 60 - 40 - 110 - 20 - 95 - (68 if data.get("banner") else 0) - (32 if data.get("festive") else 0)
    each = min(290, (space - 76 * n_shut) / n_open - 12)
    img_h = int(min(220, each - 22))
    img_w = int(min(392, img_h * 1.78))
    big = each >= 190
    size = 38 if each >= 150 else 32 if each >= 120 else 28
    top = ""
    if data.get("festive"):
        top = (KIT / "festive.html").read_text(encoding="utf-8")
    banner = f'<div class="banner">{e(data["banner"])}</div>' if data.get("banner") else ""
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><style>
@font-face{{font-family:'Bebas Neue';src:url('{(KIT / "bebas-neue.woff2").as_uri()}') format('woff2')}}
*{{box-sizing:border-box}}body{{margin:0}}
.page{{position:relative;width:1080px;height:1350px;overflow:hidden;background:#120D24;color:#fff;font-family:Montserrat,sans-serif}}
.in{{position:relative;height:1350px;padding:{100 if top else 60}px 48px 40px;display:flex;flex-direction:column;gap:20px}}
.head{{display:flex;align-items:flex-end;justify-content:space-between}}
h1{{margin:0;font:400 128px/.85 'Bebas Neue';letter-spacing:1px}}
.right{{text-align:right}}.kick{{font-size:19px;font-weight:800;letter-spacing:4px;color:{ACCENT};margin-bottom:6px}}
.dates{{font:400 54px/.9 'Bebas Neue'}}
.banner{{padding:11px 20px;background:#D42A3C;border-radius:14px;text-align:center;font-size:22px;font-weight:800;letter-spacing:2px;text-transform:uppercase}}
.rows{{flex:1;min-height:0;display:flex;flex-direction:column;gap:12px;justify-content:center}}
.row{{flex:0 1 {each:.0f}px;min-height:0;display:flex;align-items:center;gap:22px;padding:10px 24px 10px 14px;background:#1B1535;border-radius:16px}}
.event{{background:#261B48;border:2px solid {ACCENT}}}
.when{{width:84px;flex:none;text-align:center;display:flex;flex-direction:column}}
.when b{{font-size:18px;letter-spacing:2px;color:{ACCENT}}}.when i{{font:400 {66 if each >= 130 else 54}px/.95 'Bebas Neue'}}
.when s{{font-size:15px;font-weight:700;letter-spacing:2px;color:#C9C2E8;text-decoration:none}}
img{{object-fit:cover;border-radius:12px;flex:none}}
.txt{{flex:1;min-width:0;display:flex;flex-direction:column;align-items:flex-start;gap:6px}}
.tag{{padding:4px 11px;border:1.5px solid #8F86C9;border-radius:999px;font-size:14px;font-weight:800;letter-spacing:1.5px;color:#D2CCF0}}
.event .tag{{background:{ACCENT};border-color:{ACCENT};color:#150F2B}}
.title{{font-size:{size}px;font-weight:800;line-height:1.1}}
.venue{{font-size:{22 if each >= 120 else 20}px;font-weight:600;line-height:1.3;color:#C9C2E8}}em{{font-style:normal;font-weight:800;color:{ACCENT};white-space:nowrap}}
.closed{{flex:0 0 64px;background:none;border:2px dashed #4A4085}}
.closed .when{{flex-direction:row;justify-content:center;align-items:baseline;gap:8px}}.closed .when b{{font-size:14px;color:#9A92CC}}.closed .when i{{font-size:36px;color:#C9C2E8}}
.shut{{background:#D42A3C;border-color:#D42A3C;color:#fff}}.ct{{font-size:28px;font-weight:800;color:#DAD5F2}}.note{{margin-left:auto;font-size:20px;font-weight:600;color:#B7B0DC}}
.foot{{text-align:center}}.strip{{font-size:20px;font-weight:600;color:#C9C2E8;margin-bottom:8px}}.info{{font-size:30px;font-weight:800}}.info em{{font-weight:800}}
</style></head><body><div class="page">{top}<div class="in">
<div class="head"><h1>WHAT’S ON</h1><div class="right"><div class="kick">{e(data['kicker'])}</div><div class="dates">{e(data['dates'])}</div></div></div>
{banner}<div class="rows">{''.join(row_html(r, img_w, img_h, big) for r in rows)}</div>
<div class="foot"><div class="strip">{e(data['strip'])}</div><div class="info">Tickets &amp; more info @ <em>ceroc.com</em></div></div>
</div></div>
<script>document.fonts.ready.then(()=>{{const bad=[];document.querySelectorAll('.row').forEach(r=>{{const b=r.getBoundingClientRect();
r.querySelectorAll('.txt,.ct,.note').forEach(t=>{{const q=t.getBoundingClientRect();if(q.top<b.top||q.bottom>b.bottom+1||t.scrollWidth>t.clientWidth+1)bad.push(t.innerText.slice(0,40))}})}});
const f=document.querySelector('.foot').getBoundingClientRect();if(f.bottom>1350)bad.push('footer');
document.documentElement.setAttribute('data-fit',bad.length?'BAD '+bad.join(' | '):'OK')}})</script></body></html>"""
    chrome = next(c for c in map(shutil.which, ("google-chrome", "chromium", "chromium-browser")) if c)
    with tempfile.TemporaryDirectory() as d:
        src, png = pathlib.Path(d, "g.html"), pathlib.Path(d, "g.png")
        src.write_text(page, encoding="utf-8")
        base = [chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                "--allow-file-access-from-files", "--window-size=1080,1350", "--virtual-time-budget=4000"]
        dom = subprocess.run(base + ["--dump-dom", src.as_uri()], capture_output=True, text=True).stdout
        subprocess.run(base + [f"--screenshot={png}", src.as_uri()], capture_output=True, check=True)
        from PIL import Image
        im = Image.open(png).convert("RGB")
        im.save(out_jpg, quality=93)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", "30", "-i", str(out_jpg),
                    "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", "10",
                    "-vf", "pad=1080:1920:0:285:color=0x120D24,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "18", "-tune", "stillimage", "-c:a", "aac", "-movflags", "+faststart", str(out_mp4)], check=True)
    fit = re.search(r'data-fit="([^"]*)"', dom)
    print("size", im.size, "| fit:", fit.group(1) if fit else "unknown")


main()
