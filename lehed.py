"""Teeb igale kanalile oma lehe, et Google leiaks need üles (põhileht joonistatakse brauseris).

korja.py kutsub seda iga päev pärast andmed.js valmimist. Väljund samasse kausta, kus on andmed.js:
  kanal/<slug>/index.html   iga kanali leht
  kanal/index.html          kõik kanalid ühes nimekirjas
  sitemap.xml, robots.txt
  index.html                märkide STAATILINE-ALGUS ja STAATILINE-LOPP vahele läheb 50 kanalit HTML-ina
"""
import json
import os
import re
import shutil
import unicodedata
from html import escape
from urllib.parse import quote

AADRESS = "https://edetabel.clipflow.store"
KAT = {"looja": "Looja", "mang": "Mängud", "podcast": "Podcast", "firma": "Firma"}
KIRI = "info@clipflow.store"


def slug(handle, cid):
    s = unicodedata.normalize("NFKD", (handle or "").lstrip("@")).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9._-]+", "-", s).strip("-.")
    return s or cid.lower()


def lisa_slugid(read):
    """Annab igale reale välja „leht“. Kui kaks slugi kattuvad, saab teine lõppu kanali id."""
    voetud = set()
    for r in read:
        s = slug(r["handle"], r["id"])
        if s in voetud:
            s = f"{s}-{r['id'].lower()}"
        voetud.add(s)
        r["leht"] = s


def arv(n):
    if n is None:
        return "–"
    return f"{n:,}".replace(",", "\u00a0") if abs(n) >= 10000 else str(n)


def kuupaev(iso):
    a, k, p = iso[:10].split("-")
    return f"{int(p)}.{k}.{a}"


def kiri(teema, sisu):
    return f"mailto:{KIRI}?subject={quote(teema)}&body={quote(sisu)}"


def klipisoov(nimi, link):
    return kiri(f"Tasuta näidisklipp: {nimi}",
                f"Tere, Paul!\n\nSoovin tasuta näidisklippi.\nKanal: {nimi}\n{link}\n\n"
                "Video, millest klipp teha (kui tead): \n")


def paranda(nimi, link):
    return kiri(f"Edetabel: paranda või eemalda {nimi}",
                f"Tere!\n\nKanal: {nimi}\n{link}\n\nPalun paranda / eemalda (kirjuta, mis on valesti): \n")


def leht(pealkiri, kirjeldus, tee, sisu, juur, rada=None):
    url = f"{AADRESS}/{tee}"
    # leivapuru otsingutulemuse jaoks: Edetabel > Kõik kanalid > Kanal
    rada = [("Edetabel", "")] + (rada or [(pealkiri, tee)])
    ld = json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": n, "item": f"{AADRESS}/{t}"} for i, (n, t) in enumerate(rada, 1)]},
        ensure_ascii=False).replace("<", "\\u003c")
    return f"""<!DOCTYPE html>
<html lang="et">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(pealkiri)}</title>
<meta name="description" content="{escape(kirjeldus)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:title" content="{escape(pealkiri)}">
<meta property="og:description" content="{escape(kirjeldus)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{AADRESS}/jagamine.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Big+Shoulders+Display:wght@600;800&family=Hanken+Grotesk:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{juur}kanal.css">
<script type="application/ld+json">{ld}</script>
</head>
<body>
<div class="leht">
{sisu}
</div>
</body>
</html>
"""


def ehita(andmed, videod, juur):
    """andmed = sama sõnastik, mis läheb faili andmed.js; videod = {kanali id: viimased videod}."""
    read = andmed["kanalid"]
    uuendatud = kuupaev(andmed["uuendatud"])
    loojad = [r for r in read if r["kat"] != "firma"]
    firmad = [r for r in read if r["kat"] == "firma"]
    if andmed["on_k7"]:
        kasv_voti, kasv_silt = "k7", "7 päevaga"
    elif andmed["paevi"] >= 1:
        kasv_voti, kasv_silt = "kalg", f"alates {kuupaev(andmed['algus'])}"
    else:
        kasv_voti = kasv_silt = None

    kaust = os.path.join(juur, "kanal")
    if os.path.isdir(kaust):
        shutil.rmtree(kaust)  # nimekirjast välja läinud kanali leht kaob ka

    def koht(r, voti, omad):
        return None if r[voti] is None else 1 + sum(1 for x in omad if x[voti] is not None and x[voti] > r[voti])

    for omad, sona in ((loojad, "looja"), (firmad, "firma")):
        jarjest = sorted(omad, key=lambda r: -(r["tellijad"] or 0))
        for i, r in enumerate(jarjest):
            nimi, tee = r["nimi"], f"kanal/{r['leht']}/"
            url = f"{AADRESS}/{tee}"
            kohad = [("tellijate järgi", koht(r, "tellijad", omad)),
                     ("viimase 30 päeva videote järgi", koht(r, "v30", omad))]
            if kasv_voti and (r[kasv_voti] or 0) > 0:
                kohad.append(("kasvu järgi", koht(r, kasv_voti, omad)))
            nr = kohad[0][1]
            numbrid = [("Tellijad", arv(r["tellijad"])), ("Vaatamisi kokku", arv(r["vaatamisi"])),
                       ("Videoid", arv(r["videoid"])), ("30 päeva videote vaatamised", arv(r["v30"]))]
            if kasv_voti and r[kasv_voti] is not None:
                k = r[kasv_voti]
                numbrid.append((f"Uusi vaatamisi {kasv_silt}", ("+" if k > 0 else "") + arv(k)))
            viimased = "".join(
                f'<li><a href="https://www.youtube.com/watch?v={escape(v["id"])}" rel="noopener">{escape(v["pealkiri"])}</a>'
                f'<span class="num">{kuupaev(v["aeg"])} · {arv(v["vaatamisi"])} vaatamist</span></li>'
                for v in (videod.get(r["id"]) or [])[:5])
            korval = "".join(
                f'<li><a href="../{x["leht"]}/">{escape(x["nimi"])}</a><span class="num">{arv(x["tellijad"])} tellijat</span></li>'
                for x in jarjest[max(0, i - 2):i] + jarjest[i + 1:i + 3])
            yt = "https://www.youtube.com/" + (quote(r["handle"], safe="@") if r["handle"] else "channel/" + r["id"])
            pilt = (f'<img src="{escape(re.sub(r"=s[0-9]+.*$", "=s176-c-k-c0x00ffffff-no-rj", r["pilt"]))}" alt="" width="88" height="88" referrerpolicy="no-referrer">'
                    if r["pilt"] else "")
            sisu = f"""<nav class="tagasi"><a href="../../">Eesti YouTube'i edetabel</a> <span aria-hidden="true">/</span> <a href="../">Kõik kanalid</a></nav>
<main>
<header class="kanal-pea">{pilt}<div><p class="silt">{KAT.get(r["kat"], "")} · uuendatud {uuendatud}</p><h1>{escape(nimi)}</h1><p><a href="{escape(yt)}" rel="noopener">Ava YouTube'is</a></p></div></header>
<ul class="kohad">{"".join(f'<li><b class="num">{n}.</b>koht {len(omad)} {sona} seas, {t}</li>' for t, n in kohad if n)}</ul>
<dl class="numbrid">{"".join(f'<div><dt>{escape(a)}</dt><dd class="num">{b}</dd></div>' for a, b in numbrid)}</dl>
{f'<h2>Viimased videod</h2><ul class="nimekiri">{viimased}</ul>' if viimased else ''}
<aside class="pakkumine"><div><h2>Kas see on sinu kanal?</h2><p>ClipFlow lõikab sinu pikast videost valmis lühiklipi, subtiitritega. Esimene klipp on tasuta.</p><p class="vaike">Nupp avab valmis kirja. Kui see ei avane, kirjuta {KIRI}.</p></div><a class="nupp" href="{escape(klipisoov(nimi, url))}">Küsi tasuta klippi</a></aside>
<h2>Tabelis lähedal</h2><ul class="nimekiri">{korval}</ul>
</main>
<footer><p>Numbrid on YouTube'i avalikud numbrid ja uuenevad iga päev. Üle 1000 tellijaga kanalitel ümardab YouTube tellijate arvu. <a href="{escape(paranda(nimi, url))}">Paranda või eemalda see kanal</a>.</p><p>Tabelit peab <a href="https://clipflow.store" rel="noopener">ClipFlow</a>. Leht ei ole YouTube'iga seotud.</p></footer>"""
            os.makedirs(os.path.join(juur, tee), exist_ok=True)
            with open(os.path.join(juur, tee, "index.html"), "w", encoding="utf-8") as f:
                f.write(leht(f"{nimi}: {nr}. koht Eesti YouTube'i edetabelis" if nr else f"{nimi} Eesti YouTube'i edetabelis",
                             f"{nimi} YouTube'is: {arv(r['tellijad'])} tellijat, {arv(r['vaatamisi'])} vaatamist kokku. "
                             f"Koht Eesti edetabelis, viimased videod ja kasv. Uuendatud {uuendatud}.", tee, sisu, "../../",
                             [("Kõik kanalid", "kanal/"), (nimi, tee)]))

    def nimekiri(kanalid, ees):
        return "".join(f'<li><a href="{ees}{r["leht"]}/">{escape(r["nimi"])}</a><span class="num">{arv(r["tellijad"])} tellijat</span></li>'
                       for r in sorted(kanalid, key=lambda r: -(r["tellijad"] or 0)))

    osad = "".join(f'<h2>{pealk}</h2><ol class="nimekiri">{nimekiri([r for r in read if r["kat"] == kat], "")}</ol>'
                   for kat, pealk in (("looja", "Loojad"), ("mang", "Mängud"), ("podcast", "Podcastid"), ("firma", "Firmad")))
    with open(os.path.join(kaust, "index.html"), "w", encoding="utf-8") as f:
        f.write(leht("Eesti YouTuberid: kõik kanalid tellijate järgi",
                     f"{len(loojad)} Eesti YouTuberit, striimijat ja podcasti ühes nimekirjas, tellijate järgi. Uuendatud {uuendatud}.",
                     "kanal/",
                     f"""<nav class="tagasi"><a href="../">Eesti YouTube'i edetabel</a></nav><main><header><p class="silt">Uuendatud {uuendatud}</p><h1>Kõik kanalid</h1><p>Tellijate arvu järgi. Vajuta nimele, et näha kanali kohta tabelis ja viimaseid videoid.</p></header>{osad}</main>""", "../"))

    import lisalehed  # siin, sest lisalehed kasutab ise seda faili
    lisa = lisalehed.ehita(andmed, videod, juur)

    pohi = os.path.join(juur, "index.html")
    if os.path.exists(pohi):
        with open(pohi, encoding="utf-8") as f:
            html = f.read()
        top = sorted(loojad, key=lambda r: -(r["tellijad"] or 0))[:50]
        uus = f'<!--STAATILINE-ALGUS--><ol class="staatiline">{nimekiri(top, "kanal/")}</ol><!--STAATILINE-LOPP-->'
        html, n = re.subn(r"<!--STAATILINE-ALGUS-->.*?<!--STAATILINE-LOPP-->", lambda _: uus, html, flags=re.S)
        html = re.sub(r"Eesti YouTuberid \d{4}:", f"Eesti YouTuberid {andmed['uuendatud'][:4]}:", html)
        if n != 1:
            print("HOIATUS: index.html-is pole märke STAATILINE-ALGUS/LOPP", flush=True)
        else:
            with open(pohi, "w", encoding="utf-8", newline="\n") as f:
                f.write(html)

    teed = ["", "kanal/"] + lisa + [f"kanal/{r['leht']}/" for r in read]
    with open(os.path.join(juur, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
                "".join(f"<url><loc>{AADRESS}/{t}</loc><lastmod>{andmed['uuendatud']}</lastmod></url>\n" for t in teed) + "</urlset>\n")
    with open(os.path.join(juur, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(f"User-agent: *\nAllow: /\n\nSitemap: {AADRESS}/sitemap.xml\n")
    print(f"kanalilehti: {len(read)}", flush=True)
