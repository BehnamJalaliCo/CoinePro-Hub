"""Print a self-contained, private, RTL review copy. No network or AI calls."""
import argparse
import base64
from html import escape
import re
import subprocess
import sys
import daily


def h(text):
    return escape(str(text),quote=True)


def preview(path):
    # Screen-sized preview of an existing, receipt-pinned frame. No generated or redrawn content.
    data=subprocess.run(["ffmpeg","-v","error","-nostdin","-threads","1","-i",str(path),
                         "-frames:v","1","-vf","scale=800:-2","-q:v","4","-f","image2pipe","-vcodec","mjpeg","-"],
                        check=True,capture_output=True,timeout=45).stdout
    return "data:image/jpeg;base64,"+base64.b64encode(data).decode("ascii")


STYLE="""
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:56px}body{background:#121514;color:#f2eee4;margin:0;font:16px/1.94 Tahoma,Arial,sans-serif}
main,header{max-width:1070px;margin:auto;padding:22px}header{border-top:5px solid #efbc44;padding-top:36px}
header small{font:bold 12px monospace;letter-spacing:2px;color:#edc05b}h1{font-size:clamp(28px,5vw,47px);line-height:1.55;margin:.2em 0}
h2{font-size:23px;margin:.2em 0}p{margin:.5em 0}b,a{color:#f3c35c}nav{overflow-x:auto;display:flex;gap:8px;position:sticky;top:0;background:#222725;z-index:2;padding:6px 12px;border-block:1px solid #474b42}
nav a{font:600 16px/32px monospace;min-width:36px;text-align:center;text-decoration:none;background:#141615;border-radius:4px}nav a:hover,nav a:focus-visible{background:#f3c35c;color:#121514}
.en,[lang=en]{direction:ltr;text-align:left;font-family:system-ui,sans-serif;line-height:1.6}section{border-top:1px solid #635437;margin-top:27px;padding-block:22px}
aside{background:#252b29;border-right:3px solid #e6b645;padding:13px 20px;margin-block:15px}
details{border:1px solid #383f3d;background:#1a1e1d;border-radius:8px;margin:.7em 0;overflow:hidden;padding:.85em}
summary{cursor:pointer;line-height:1.95}summary strong{font:600 14px monospace;color:#f6cb73;margin:0 6px}
.tag{color:#c3c4bd;font-size:13px}.ok{color:#82d8bf}em{color:#e4b080;font-style:normal}img{width:100%;height:auto;max-width:800px;display:block;margin:10px auto}
small{color:#c2c7c0}blockquote{margin:.6em 0;padding:.3em .8em;border-right:2px solid #9a814a}progress{width:100%;height:9px;accent-color:#efbc44}
.en{color:#e2e4dc}details>div{border-top:1px solid #41463f;padding-top:8px;margin-top:9px}.jump{text-decoration:none;float:left}code{font:14px monospace}
@media(min-width:850px){nav{justify-content:center}}@media(max-width:600px){main,header{padding:14px}details{padding:.68em}body{font-size:15px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}@media print{body{background:white;color:black}nav{display:none}section{break-before:page}}
"""


def render(ep,stamp=None):
    if not re.fullmatch("ep[0-9]{2}-long",ep.name):
        raise ValueError("Invalid episode name")
    prod=ep/"production"
    folder=prod/"director"
    reg=daily.read(folder/"register.json")
    if not daily.pinned(prod/"screenplay.json",reg,"script"):
        raise daily.Waiting("Register is not pinned to this script")
    timing=daily.read(daily.cut_folder(ep)/"timeline.json",{})
    beats={b["pic"]:b for b in timing.get("beats",[])}
    cues={e["id"]:e for e in timing.get("effects",[])}
    short=set(daily.read(ep/"edit"/"trailer.json",{}).get("shot_ids",[]))
    stamp=stamp or daily.now().strftime("%Y-%m-%d · %H:%M")
    cards=[]
    count=0
    total=0
    for i,scene in enumerate(reg["scenes"],1):
        obj=daily.read(folder/f"S{i:02d}.json")
        if obj["scene"]!=i:
            raise ValueError("Board sequence mismatch")
        if len(obj["panels"])!=20:
            raise ValueError("Incomplete scene")
        cards.append(f'<section id="s{i}"><a class="jump" href="#start">بازگشت ↑</a><h2>صحنهٔ {i:02d}</h2>'
                     f'<p class="en" lang="en">{h(obj["turn"])}</p><p lang="en">{h(obj["set"])}</p>'
                     f'<aside><b>محور دوربین و لباس</b><div lang="en">{h(obj["axis"])}</div>')
        for actor,look in obj["wardrobe"].items():
            cards.append(f'<p lang="en"><b>{h(actor)}</b> · {h(look)}</p>')
        cards.append(f'</aside><small>صدای محیط  {h(obj["bed"])}  ·  موسیقی  {h(obj["score"])}</small>')
        for row in obj["panels"]:
            total+=1
            name=row["id"]
            if name!=f"L{total:03d}":
                raise ValueError("Wrong board order")
            record=daily.read(prod/"images"/(name+".json"),{})
            picture=ep/"pics"/(name+".png")
            ok=daily.approved_chat(record) and daily.pinned(picture,record,"sha256")
            line=row.get("line")
            tags=["نمای کلیدی"] if row["keyframe"] else []
            if name in short:tags.append("ریلز")
            if name in beats:
                b=beats[name]
                tags.append(f'<bdi>{b["t0"]:.2f}–{b["t1"]:.2f} s</bdi>')
            if ok:
                tags.append('<span class="ok">تصویر تأییدشده</span>')
                count+=1
            elif record:
                tags.append("<em>در انتظار اصلاح یا بررسی</em>")
            else:
                tags.append("در صف تصویر")
            cards.append('<details'+(' open' if ok else '')+'><summary><strong>'+name+'</strong>'
                         '<span class="tag">'+" · ".join(tags)+'</span>')
            if line:
                cards.append('<br>'+h(line["fa"]))
            else:
                cards.append(" · بدون دیالوگ")
            cards.append("</summary><div>")
            if ok:
                cards.append(f'<img loading="lazy" src="{preview(picture)}" alt="{name}">')
            if line:
                cards.append(f'<blockquote><b>{h(line["who"])}</b>  «{h(line["fa"])}»<p lang="en">{h(line["en"])}</p>'
                             f'<small lang="en">{h(line["style"])}</small></blockquote>')
            cards.append(f'<p lang="en">{h(row["still"])}</p><p lang="en"><b>{h(row["move"])}</b> · '
                         f'{h(row.get("camera_reason",row["why"]))}</p>')
            for key,caption in (("visible","در قاب"),("detail","صاحب دست یا جزئیات بدن"),("portrait","چهرهٔ داخل عکس"),("match","مرجع پیوستگی")):
                if row[key]:
                    cards.append(f'<p>{caption}  <code>{h(", ".join(row[key]))}</code></p>')
            if row["fx"]:
                at=f'{cues[name]["at"]:.2f} s' if name in cues else ""
                cards.append(f'<p>صدا  <code>{h(row["fx"])} · {at}</code></p>')
            cards.append("</div></details>")
        cards.append("</section>")
    if len(reg["scenes"])!=15:
        raise ValueError("Missing storyboard")
    nav="".join(f'<a href="#s{i}" aria-label="صحنهٔ {i}">{i:02d}</a>' for i in range(1,16))
    return f"""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="dark">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'">
<title>دفتر کارگردانی · {h(reg['title'])}</title><style>{STYLE}</style>
<header id="start"><small dir="ltr">DON'T CALL ZERO  /  EP {reg["episode"]:02d}</small><h1>{h(reg["title"])}</h1>
<p>دفتر کارگردانی و استوری‌بورد · نسخهٔ داخلی</p>
<p><b>{count} تصویر تأییدشده</b> از {total} نما · {len(reg["scenes"])} صحنه · {len(timing.get("voices",[]))} اجرای صوتی</p>
<progress value="{count}" max="{total}"></progress><p>وضعیت در <bdi>{h(stamp)}</bdi> به وقت تهران</p>
<small>این نسخهٔ ثابت جزئیات پایان داستان را نشان می‌دهد. با انتخاب هر شماره وارد صحنه شوید. روی عنوان هر نما بزنید تا قاب، دیالوگ و صدا را ببینید. فقط تصاویر تأییدشده در دفتر نمایش داده می‌شوند.</small></header>
<nav aria-label="فهرست صحنه‌ها">{nav}</nav><main>{''.join(cards)}</main></html>"""


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("episode",type=int,choices=range(2,21))
    opts=parser.parse_args()
    sys.stdout.write(render(daily.ROOT/"episodes"/f"ep{opts.episode:02d}-long"))
