#!/usr/bin/env python3
"""Render one illustrated post (1080x1350 JPEG) from a small HTML file.

Usage: python3 scripts/make_post.py posts/art/<name>.html out.jpg --url ceroc.com [--foot "#1b1b1b"] [--avatar assets/headshot.jpg]

The HTML file holds only the picture: a <style> block and the elements (usually one inline <svg>
plus text), laid out on a 1080x1350 canvas. This script adds the fonts and the small footer
(headshot, name, web address) in the bottom 110px, so keep that strip clear of anything important.
Fonts: 'Lilita One' (chunky, friendly), 'Caveat Brush' (handwriting), 'Bricolage' (200-800), 'Anton', 'DM Sans'.
Elements with class "fit" shrink until their text fits their box. Prints "fit: OK" or names what doesn't fit.
"""
import argparse, base64, os, re, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
b64 = lambda p: base64.b64encode(open(p, "rb").read()).decode()
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out"); ap.add_argument("--url", required=True)
    ap.add_argument("--foot", default="#1b1b1b", help="footer text colour")
    ap.add_argument("--avatar", default=os.path.join(ROOT, "assets/headshot.jpg"))
    a = ap.parse_args()
    fonts = "".join(f"@font-face{{font-family:'{n}';src:url(data:font/woff2;base64,{b64(os.path.join(ROOT,'posts/fonts',f))}) format('woff2');font-weight:{w}}}"
        for n, f, w in (("Lilita One","lilita-one.woff2","400"),("Caveat Brush","caveat-brush.woff2","400"),("Bricolage","bricolage.woff2","200 800")))
    av = f'<img src="data:image/jpeg;base64,{b64(a.avatar)}">' if os.path.exists(a.avatar) else ""
    page = f"""<!doctype html><meta charset="utf-8"><style>{fonts}
*{{box-sizing:border-box}}html,body{{margin:0}}body{{width:1080px;height:1350px;position:relative;overflow:hidden;font-family:'Bricolage',sans-serif}}
#sig{{position:absolute;left:60px;right:60px;bottom:36px;height:64px;display:flex;align-items:center;gap:16px;color:{a.foot};font:700 28px 'Bricolage';z-index:50}}
#sig img{{width:64px;height:64px;border-radius:50%;object-fit:cover}}#sig b{{margin-left:auto;font-weight:700}}</style>
{open(a.src, encoding='utf-8').read()}
<div id="sig">{av}<span>Richard Beauvoisin</span><b>{a.url}</b></div>
<script>document.fonts.ready.then(()=>{{const bad=[];
document.querySelectorAll('.fit').forEach(e=>{{let s=parseFloat(getComputedStyle(e).fontSize);const min=s*0.6;
while((e.scrollHeight>e.clientHeight+2||e.scrollWidth>e.clientWidth+2)&&s>min){{s-=2;e.style.fontSize=s+'px'}}
if(e.scrollHeight>e.clientHeight+2||e.scrollWidth>e.clientWidth+2)bad.push(e.textContent.trim().slice(0,40))}});
document.querySelectorAll('body *:not(#sig):not(#sig *):not(script):not(style)').forEach(e=>{{if(e.closest('svg')&&e.tagName!=='text')return;if(!e.textContent.trim()||e.children.length)return;
const g=document.createRange();g.selectNodeContents(e);const r=g.getBoundingClientRect();if(r.width&&(r.left<20||r.right>1060||r.top<20||r.bottom>1250))bad.push('near edge: '+e.textContent.trim().slice(0,40))}});
document.documentElement.dataset.fit=bad.length?bad.join(' | '):'OK'}})</script>"""
    from PIL import Image
    with tempfile.TemporaryDirectory() as td:
        src, png = os.path.join(td, "p.html"), os.path.join(td, "p.png")
        open(src, "w", encoding="utf-8").write(page)
        base = ["google-chrome","--headless=new","--no-sandbox","--disable-gpu","--hide-scrollbars","--force-device-scale-factor=1",
                "--window-size=1080,1350","--virtual-time-budget=4000",f"--user-data-dir={td}/prof"]
        subprocess.run(base+[f"--screenshot={png}","file://"+src], capture_output=True, timeout=90)
        dom = subprocess.run(base+["--dump-dom","file://"+src], capture_output=True, text=True, timeout=90).stdout
        if not os.path.exists(png): sys.exit("Render failed")
        Image.open(png).convert("RGB").save(a.out, "JPEG", quality=93)
        m = re.search(r'data-fit="([^"]*)"', dom)
        print("fit:", m.group(1) if m else "unknown"); print(os.path.abspath(a.out))
if __name__ == "__main__": main()
