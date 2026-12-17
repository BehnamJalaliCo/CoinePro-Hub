"""Human-readable production book, built from the same data used by the workers."""
from pathlib import Path
import tempfile
from daily import read, approved_chat


def text_file(target,body):
    if target.exists() and target.read_text(encoding="utf-8")==body:
        return
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w",dir=target.parent,encoding="utf-8",delete=False) as f:
        f.write(body)
        path=Path(f.name)
    path.replace(target)


def book(ep,summary,rows,report):
    folder=ep/"production"/"director"
    paths=sorted(folder.glob("S??.json"))
    if not paths:
        return
    edit=ep/"edit"
    if (folder/"edit.json").is_file():
        edit=edit/"directed"
    timing=read(edit/"timeline.json",{})
    beats={b["pic"]:b for b in timing.get("beats",[])}
    cues={e["id"]:e for e in timing.get("effects",[])}
    short=set(read(ep/"edit"/"trailer.json",{}).get("shot_ids",[]))
    flow=summary.get('throughput',{})
    if flow.get("teaser",{}).get("declared"):
        short=set(flow['teaser']['slots'])
    def approved(name):
        row=rows.get(name,{})
        if 'verified' in flow:
            from capacity_watch import checked
            return checked(ep/'production/images',name,row)
        return approved_chat(row) and (ep/"pics"/(name+".png")).is_file()
    reg=read(folder/"register.json",{})
    opening=[f"# دفتر تولید {ep.name}", "",str(reg.get("title","")),"",
             f"از ۳۰۰ تصویر، {summary['approved']} تصویر تأیید شده است. "
             f"وضعیت ظرفیت `{summary['state']}` است. این گزارش رسید انتشار نیست.","",
             f"هشدارهای تولید  {', '.join(report['warnings']) or 'ندارد'}",""]
    if 'verified' in flow:
        opening+=['[ظرفیت، سرعت، صف مرجع‌ها و پیشرفت ریلز](CAPACITY.md)','']
        if flow['warnings']:
            opening+=['هشدارهای ظرفیت  '+', '.join(flow['warnings']),'']
    if film:=summary.get("cinema"):
        sample=film["window"]
        opening+=["","### کارگردانی و قبولی واقعی در اولین برداشت","",
            f"در کل سریال از زمان فعال شدن استوری‌بورد، {film['accepted']} از {film['first']} نمای تازه در بار اول پذیرفته شده است.",
            f"آخرین نمونه شامل {sample['first']} نما، {sample['scenes']} صحنه و {sample['kinds']} نوع قاب است. {sample['accepted']} قبولی بار اول دارد.",
            "هدف ۹۰ درصد در ۱۰۰ نمای متنوع تأیید شد." if film["verified"] else "هدف ۹۰ درصد در ۱۰۰ نمای متنوع هنوز تأیید نشده است.",
            f"از {film['edits']} اصلاح موضعی در چت، {film['saved']} مورد پذیرفته شد. این نتایج جدا حساب می‌شوند.",
            "نقشه‌های قاب و گزارش خطا در پوشهٔ previs-v1 قرار دارد.",""]
        replay=film.get("playback_first",{})
        if film.get("recovered"):
            opening += [f"{film['recovered']} تصویر قبلی با بازبینی در اندازهٔ پخش و با همان فایل تأیید شده‌اند.",""]
        if replay.get("first"):
            opening += [f"با معیار پخش، {replay['accepted']} از {replay['first']} نمای تازه در اولین برداشت پذیرفته شده‌اند.",""]
    design=summary.get("image_focus",{}).get("shot_design",{})
    if design.get("reviewed"):
        opening+=["","### نتیجهٔ دستورهای بازطراحی‌شده","",
                  "هدف، تأیید ۹۰ درصد نماها در اولین برداشت است."]
        if design["first_seen"]:
            rate=100*design["first_accepted"]/design["first_seen"]
            opening.append(f"در اولین برداشت {design['first_accepted']} نما از {design['first_seen']} نما تأیید شد ({rate:.1f}٪).")
        else:
            opening.append("هنوز اولین برداشت هیچ نمای تازه‌ای با این دستورها بررسی نشده است.")
        opening+=[f"از {design['repeat_seen']} برداشت بعدی و گزینهٔ جایگزین، {design['repeat_accepted']} تصویر تأیید شد.",""]
    recent=summary.get("image_focus",{}).get("recent",{})
    if recent.get('reviewed'):
        opening+=["## پایش تصاویر چت‌جی‌پی‌تی","",
                  f"از {recent['reviewed']} تصویر اخیر، {recent['accepted']} تصویر همهٔ بررسی‌ها را گذرانده‌اند. "
                  f"در {recent['band']} تصویر بخشی از دست یا سوژه وارد محدودهٔ زیرنویس شده است."]
        if recent['first_seen']:
            opening.append(f"در این بازه {recent['first_seen']} نما برای اولین بار ساخته شدند و {recent['first_accepted']} نما همان بار اول تأیید شدند.")
        labels={"continuity":"پیوستگی","composition":"قاب‌بندی","anatomy":"آناتومی","props":"وسایل صحنه",
                "lighting":"نور","no_artifacts":"جزئیات ناخواسته","scene_wardrobe":"لباس",
                "screen_direction":"جهت نگاه و حرکت","story_clue":"سرنخ داستان"}
        if recent['failures']:
            opening+=["","هر تصویر ممکن است چند ایراد داشته باشد.",""]
            opening.extend(f"- {labels[k]} در {v} تصویر" for k,v in recent['failures'].items() if k in labels)
        opening.append("")
    if reg.get("promise"):
        for k,title in (("question","پرسش آغاز"),("signature","نشانه"),("payoff","نتیجه"),("cost","بها"),("next_open","پرسش باز")):
            opening.append(f"- **{title}**  {reg['promise'].get(k,'')}")
    signals=read(ep/"production"/"vote.json",{}).get("motif_mentions",{})
    if signals.get("counts") is not None:
        opening+=["","### اشاره به نشانه‌های قسمت پیشین","",
                  "شمار نظر‌دهندگان متمایز در صفحهٔ اول نظرهای عمومی فیلم و شورت  "+str(signals["distinct_commenters"]),
                  "اشارهٔ متنی به هر نشانه برای هر حساب فقط یک بار شمارش شده است. این عدد معیار رضایت یا یادآوری همهٔ تماشاگران نیست.",""]
        opening.extend(f"- {k}  {v}" for k,v in signals["counts"].items())
    opening+=["",str(reg.get("question","")),"","| صحنه | تصویر تأییدشده | بازبینی توالی | تغییر داستانی |","|---|---|---|---|"]
    for path in paths:
        data=read(path)
        key=path.stem
        review=read(folder/"reviews"/path.name,{})
        state=("تأیید" if review.get("approved") else "ایراد ثبت شده" if review else "در انتظار")
        total=sum(approved(p["id"])
                  for p in data["panels"])
        opening.append(f"| [{key}](boards/{key}.md) | {total} از ۲۰ | {state} | "+data["turn"].replace("|","·")+" |")
        page=[f"# {key}","",data["turn"],"",data["set"],"",data["axis"],"",
              "## لباس در این موقعیت",""]+[f"- **{actor}**  {look}" for actor,look in data["wardrobe"].items()]
        page+=["",f"صدای محیط  `{data['bed']}`   موسیقی  `{data['score']}`",
               "",f"بازبینی پیوستگی  {state}","",review.get("memory","")]
        page.extend(str(x) for x in review.get("problems",[]))
        for panel in data["panels"]:
            label=panel["id"]
            receipt=rows.get(label,{})
            ok=approved(label)
            tags=[]
            if panel["keyframe"]:tags.append("نمای کلیدی")
            if label in short:tags.append("ریلز")
            if label in beats:
                b=beats[label]
                tags.append(f"{b['t0']:.2f}–{b['t1']:.2f} s")
            tags.append("تأیید شده" if ok else "نیازمند بازبینی" if receipt else "در انتظار تولید")
            page+=["",f"## {label} · "+ " · ".join(tags),""]
            if ok:
                page.extend([f"![{label}](../../../pics/{label}.png)",""])
            page.extend([panel["still"],"",f"**{panel['move']}**  "+panel.get("camera_reason",panel["why"]),""])
            if panel["match"]:
                page+=["تطبیق پیوستگی با  "+", ".join(panel["match"]),""]
            for k,title in (("visible","در قاب"),("detail","جزئیات بدن"),("portrait","چهره داخل تصویر")):
                if panel[k]:page.append(f"- {title}  "+", ".join(panel[k]))
            if panel.get("line"):
                line=panel["line"]
                page+=["",f"**{line['who']}**  «{line['fa']}»","",line["en"],"",line["style"]]
            else:
                page+=["","بدون دیالوگ"]
            if panel["fx"]:
                stamp=f"{cues[label]['at']:.2f} s" if label in cues else ""
                page+=["",f"افکت  `{panel['fx']}`  {stamp}"]
            failures=[k for k,v in receipt.get("checks",{}).items() if v is False]
            if failures:
                page+=["","موارد نیازمند اصلاح  "+", ".join(failures)]
        text_file(folder/"boards"/(key+".md"),"\n".join(page)+"\n")
    text_file(folder/"INDEX.md","\n".join(opening)+"\n")
