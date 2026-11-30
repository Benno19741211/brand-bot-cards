#!/usr/bin/env python3
"""Render a branded quote card (1080x1350 PNG) for Richard Beauvoisin.

Usage:
  python3 make_card.py --line "..." [--highlight "..."] --footer-title "..." \
      [--footer-sub "..."] [--avatar photo.jpg] --out card.png
"""
import argparse, base64, html, os, subprocess, sys, tempfile

NAVY = "#131a3b"
MUSTARD = "#E3A72F"
CREAM = "#F7F3EA"
MUTED = "#9AA3C9"

TEMPLATE = """<!doctype html>
<html><head><meta charset="utf-8">
<style>
  html, body {{ margin:0; padding:0; }}
  body {{ width:1080px; height:1350px; background:{navy}; color:{cream};
         font-family:'DM Sans','Inter',sans-serif; position:relative; overflow:hidden; }}
  .glow {{ position:absolute; inset:0;
          background: radial-gradient(1100px 800px at 10% -5%, rgba(255,255,255,0.07), transparent 60%); }}
  .bar {{ position:absolute; left:0; top:0; bottom:0; width:18px; background:{mustard}; }}
  .wrap {{ position:absolute; left:100px; right:100px; top:100px; bottom:300px;
          display:flex; flex-direction:column; justify-content:center; }}
  .head {{ display:flex; align-items:center; gap:30px; margin-bottom:60px; flex-shrink:0; }}
  .avatar {{ width:132px; height:132px; border-radius:50%; background:{mustard}; flex-shrink:0;
            display:flex; align-items:center; justify-content:center; overflow:hidden;
            font-family:'Lora',serif; font-weight:700; font-size:58px; color:{navy};
            box-shadow:0 0 0 5px {navy}, 0 0 0 9px {mustard}; }}
  .avatar img {{ width:100%; height:100%; object-fit:cover; }}
  .name {{ font-weight:700; font-size:46px; letter-spacing:-0.5px; line-height:1.1; }}
  .handle {{ font-size:32px; color:{muted}; margin-top:8px; }}
  .line {{ font-weight:700; font-size:86px; line-height:1.17; letter-spacing:-1.5px; }}
  .line em {{ font-style:normal; color:{mustard}; }}
  .foot {{ position:absolute; left:100px; right:100px; bottom:96px;
          border-top:3px solid {mustard}; padding-top:30px; }}
  .foot .title {{ font-family:'Lora',serif; font-style:italic; font-weight:600;
                 font-size:40px; color:{mustard}; line-height:1.15; }}
  .foot .sub {{ font-size:28px; color:{muted}; margin-top:10px; letter-spacing:0.3px; }}
  .foot .url {{ font-size:31px; font-weight:700; color:{cream}; margin-top:16px; letter-spacing:0.2px; }}
  .foot .url span {{ font-weight:400; color:{muted}; }}
</style></head>
<body>
<div class="glow"></div><div class="bar"></div>
<div class="wrap" id="wrap">
  <div class="head">
    <div class="avatar">{avatar}</div>
    <div><div class="name">Richard Beauvoisin</div>
         <div class="handle">@richardbeauvoisin_ceroc</div></div>
  </div>
  <div class="line" id="line">{line}</div>
</div>
<div class="foot"><div class="title">{ftitle}</div>{fsub}{furl}</div>
<script>
  // Shrink the line until the header + line fit the space above the footer.
  const wrap = document.getElementById('wrap'), line = document.getElementById('line');
  let size = 86;
  while (wrap.scrollHeight > wrap.clientHeight && size > 44) {{
    size -= 2; line.style.fontSize = size + 'px';
    line.style.letterSpacing = (size > 70 ? -1.5 : -1) + 'px';
  }}
</script>
</body></html>
"""


def smart_quotes(s):
    import re
    s = re.sub(r"(^|[\s(\[—–-])'", "\\1\u2018", s)   # opening single
    s = s.replace("'", "\u2019")                      # apostrophes / closing single
    s = re.sub(r'(^|[\s(\[—–-])"', "\\1\u201c", s)   # opening double
    s = s.replace('"', "\u201d")
    return s


def avatar_html(path):
    """Square-crop, upright and shrink the headshot; fall back to an RB monogram."""
    if not path:
        return "RB"
    try:
        import io
        from PIL import Image, ImageOps
        try:
            import pillow_heif
            pillow_heif.register_heif_opener()
        except Exception:
            pass
        im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        s = min(im.size)
        left, top = (im.width - s) // 2, (im.height - s) // 3   # keep faces in portrait shots
        im = im.crop((left, top, left + s, top + s)).resize((400, 400))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=90)
        data = base64.b64encode(buf.getvalue()).decode()
        return f'<img src="data:image/jpeg;base64,{data}" alt="">'
    except Exception as e:
        print("Headshot skipped:", e, file=sys.stderr)
        return "RB"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--line", required=True)
    ap.add_argument("--highlight", default="")
    ap.add_argument("--footer-title", required=True)
    ap.add_argument("--footer-sub", default="")
    ap.add_argument("--avatar", default="")
    ap.add_argument("--url", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    line = html.escape(smart_quotes(a.line), quote=False)
    if a.highlight:
        hl = html.escape(smart_quotes(a.highlight), quote=False)
        if hl in line:
            line = line.replace(hl, f"<em>{hl}</em>", 1)
    fsub = f'<div class="sub">{html.escape(a.footer_sub)}</div>' if a.footer_sub else ""
    furl = (f'<div class="url">{html.escape(a.url)}<span> · link in bio</span></div>'
            if a.url else "")
    page = TEMPLATE.format(navy=NAVY, mustard=MUSTARD, cream=CREAM, muted=MUTED,
                           avatar=avatar_html(a.avatar), line=line,
                           ftitle=html.escape(a.footer_title), fsub=fsub, furl=furl)

    out = os.path.abspath(a.out)
    with tempfile.TemporaryDirectory() as td:
        src = os.path.join(td, "card.html")
        with open(src, "w", encoding="utf-8") as f:
            f.write(page)
        cmd = ["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu",
               "--hide-scrollbars", "--force-device-scale-factor=1",
               "--window-size=1080,1350", "--virtual-time-budget=4000",
               f"--user-data-dir={os.path.join(td, 'profile')}",
               f"--screenshot={out}", "file://" + src]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        if not os.path.exists(out):
            sys.exit("Render failed:\n" + r.stderr[-2000:])
    print(out)


if __name__ == "__main__":
    main()
