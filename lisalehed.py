"""Lehed, mida inimesed päriselt otsivad (Google'i soovitused 23.12.2026): „eesti youtuberid 2016“,
„eesti podcastide edetabel“, „eesti minecraft youtuber“, „eesti top youtuberid“. Lisaks mäng „Kumb on suurem?“.

lehed.py kutsub seda iga päev. Iga leht tagastab oma tee, et see läheks sisukaarti.
"""
import json
import os
import re
from html import escape

from lehed import AADRESS, arv, kuupaev, leht

SIIN = os.path.dirname(os.path.abspath(__file__))
MENYY = [("2016/", "2016 vs 2026"), ("kumb/", "Mäng: kumb on suurem?"), ("videod/", "Nädala videod"),
         ("podcastid/", "Podcastid"), ("mangud/", "Mängukanalid"), ("minecraft/", "Minecraft")]


def pilt(r, suurus=88):
    if not r.get("pilt"):
        return '<span class="pisi" aria-hidden="true"></span>'
    u = re.sub(r"=s\d+.*$", f"=s{suurus}-c-k-c0x00ffffff-no-rj", r["pilt"])
    return f'<img class="pisi" src="{escape(u)}" alt="" width="40" height="40" loading="lazy" referrerpolicy="no-referrer">'


def menyy(praegu):
    lingid = "".join(f'<a href="../{t}">{n}</a>' for t, n in MENYY if t != praegu)
    return f'<nav class="veel" aria-label="Veel edetabeleid"><a href="../">Kogu edetabel</a>{lingid}</nav>'


def raam(tee, silt, h1, sissejuhatus, sisu, allikas):
    return f"""<nav class="tagasi"><a href="../">Eesti YouTube'i edetabel</a></nav><main><header><p class="silt">{silt}</p><h1>{h1}</h1><p>{sissejuhatus}</p></header>
{sisu}
{menyy(tee)}</main>
<footer><p>{allikas}</p><p>Tabelit peab <a href="https://clipflow.store" rel="noopener">ClipFlow</a>. Leht ei ole YouTube'iga seotud.</p></footer>"""


def kirjuta(juur, tee, pealkiri, kirjeldus, sisu):
    os.makedirs(os.path.join(juur, tee), exist_ok=True)
    with open(os.path.join(juur, tee, "index.html"), "w", encoding="utf-8") as f:
        f.write(leht(pealkiri, kirjeldus, tee, sisu, "../"))
    return tee


def read_html(kanalid, lisa):
    """Nummerdatud nimekiri piltidega. lisa(r) annab parema serva teksti."""
    return '<ol class="edetabel">' + "".join(
        f'<li><b class="num">{i}</b>{pilt(r)}<a href="../kanal/{r["leht"]}/">{escape(r["nimi"])}</a><span class="num">{lisa(r)}</span></li>'
        for i, r in enumerate(kanalid, 1)) + "</ol>"


def aasta_2016(juur, slugid):
    with open(os.path.join(SIIN, "ajalugu_2016.json"), encoding="utf-8") as f:
        d = json.load(f)
    seis = kuupaev(d["seisuga"])
    read = []
    for k in d["kanalid"]:
        kord = k["t26"] / k["t16"]
        nimi = escape(k["nimi"])
        if k["id"] in slugid:
            nimi = f'<a href="../kanal/{slugid[k["id"]]}/">{nimi}</a>'
        elif k["handle"]:
            nimi = f'<a href="https://www.youtube.com/{escape(k["handle"])}" rel="noopener">{nimi}</a>'
        silt = f"{kord:.0f}×" if kord >= 10 else f"{kord:.1f}×".replace(".", ",")
        read.append(f'<tr{" class=esile" if kord >= 10 else ""}><td class="num">{k["koht"]}</td><th scope="row">{nimi}</th>'
                    f'<td class="num">{arv(k["t16"])}</td><td class="num">{arv(k["t26"])}</td><td class="num">{silt}</td></tr>')
    suurim = max(d["kanalid"], key=lambda k: k["t26"] / k["t16"])
    kasvas = sum(1 for k in d["kanalid"] if k["t26"] > k["t16"])
    sisu = f"""<ul class="kohad"><li><b class="num">{suurim["t26"] / suurim["t16"]:.0f}×</b>nii palju kasvas {escape(suurim["nimi"])}, kes oli 2016. aastal alles {suurim["koht"]}. kohal. Nüüd teeb ta videoid inglise keeles</li>
<li><b class="num">{arv(d["kokku16"])}</b>tellijat oli 2016. aastal tabeli {d["kanaleid16"]} kanalil kokku. Artur Rehil üksi on nüüd {arv(suurim["t26"])}</li>
<li><b class="num">{kasvas} / {len(d["kanalid"])}</b>kontrollitud kanalist on praegu suuremad kui 2016. aastal</li></ul>
<h2>Kes oli tabelis siis ja kus ta on nüüd</h2>
<div class="keri"><table class="vordlus"><thead><tr><th scope="col">Koht 2016</th><th scope="col">Kanal</th><th scope="col">Okt 2016</th><th scope="col">Dets 2026</th><th scope="col">Muutus</th></tr></thead><tbody>{"".join(read)}</tbody></table></div>
<p class="selgitus">Tabelis on {len(d["kanalid"])} kanalit, mille puhul saime kontrollida, et tegu on sama kanaliga. Ülejäänuid me ei leidnud või ei olnud me kindlad.</p>"""
    return kirjuta(juur, "2016/", "Eesti YouTuberid 2016 ja 2026: kes kasvas kõige rohkem?",
                   f"Eesti YouTuberite TOP 2016. aastast ja samad kanalid 10 aastat hiljem. {suurim['nimi']} oli {suurim['koht']}. kohal ja kasvas {suurim['t26'] / suurim['t16']:.0f} korda.",
                   raam("2016/", "10 aastat hiljem", "Eesti YouTuberid 2016 ja 2026",
                        "2016. aasta sügisel oli Eesti suurimal eestikeelsel YouTuberil 38 804 tellijat. Võtsime vana tabeli ja vaatasime, kus samad kanalid nüüd on.", sisu,
                        f'2016. aasta numbrid: Reigo Kimmel, <a href="{escape(d["allikas"])}" rel="noopener">„Eesti youtuberite edetabelid“</a>, 27.10.2016 (eestikeelsed kanalid, vähemalt 2000 tellijat). '
                        f"Tänased numbrid on YouTube'i avalikud numbrid seisuga {seis}."))


def nadala_videod(juur, loojad, uuendatud):
    v = sorted((r for r in loojad if r["parim7"] and r["parim7"]["vaatamisi"]), key=lambda r: -r["parim7"]["vaatamisi"])[:20]
    sisu = '<ol class="videod">' + "".join(
        f'<li><a href="https://www.youtube.com/watch?v={escape(r["parim7"]["id"])}" rel="noopener"><img src="https://i.ytimg.com/vi/{escape(r["parim7"]["id"])}/mqdefault.jpg" alt="" width="320" height="180" loading="lazy">'
        f'<strong>{i}. {escape(r["parim7"]["pealkiri"])}</strong></a><span class="num"><a href="../kanal/{r["leht"]}/">{escape(r["nimi"])}</a> · {arv(r["parim7"]["vaatamisi"])} vaatamist</span></li>'
        for i, r in enumerate(v, 1)) + "</ol>"
    return kirjuta(juur, "videod/", "Eesti YouTube'i nädala enim vaadatud videod: TOP 20",
                   f"Eesti YouTuberite viimase 7 päeva enim vaadatud uued videod. Uueneb iga päev, viimati {uuendatud}.",
                   raam("videod/", f"Uuendatud {uuendatud}", "Nädala enim vaadatud videod",
                        "Viimase 7 päeva uued videod Eesti kanalitelt. Igalt kanalilt läheb arvesse üks, kõige vaadatum.", sisu,
                        "Vaatamised on YouTube'i avalikud numbrid ja uuenevad iga päev."))


def kategooria(juur, tee, pealkiri, h1, tekst, kanalid, uuendatud):
    kanalid = sorted(kanalid, key=lambda r: -(r["tellijad"] or 0))
    return kirjuta(juur, tee, pealkiri, f"{tekst} {len(kanalid)} kanalit, uuendatud {uuendatud}.",
                   raam(tee, f"{len(kanalid)} kanalit · uuendatud {uuendatud}", h1, tekst,
                        read_html(kanalid, lambda r: f'{arv(r["tellijad"])}<small> tellijat</small>'),
                        "Numbrid on YouTube'i avalikud numbrid ja uuenevad iga päev. Üle 1000 tellijaga kanalitel ümardab YouTube tellijate arvu."))


def mang(juur):
    with open(os.path.join(SIIN, "mall_kumb.html"), encoding="utf-8") as f:
        html = f.read()
    os.makedirs(os.path.join(juur, "kumb"), exist_ok=True)
    with open(os.path.join(juur, "kumb", "index.html"), "w", encoding="utf-8") as f:
        f.write(html.replace("{{AADRESS}}", AADRESS))
    return "kumb/"


def ehita(andmed, videod, juur):
    read = andmed["kanalid"]
    aasta, uuendatud = andmed["uuendatud"][:4], kuupaev(andmed["uuendatud"])
    loojad = [r for r in read if r["kat"] != "firma"]

    def minecraft(r):
        return sum("minecraft" in v["pealkiri"].lower() for v in videod.get(r["id"]) or []) >= 2

    return [
        aasta_2016(juur, {r["id"]: r["leht"] for r in read}),
        nadala_videod(juur, loojad, uuendatud),
        kategooria(juur, "podcastid/", f"Eesti podcastide edetabel {aasta}: suurimad YouTube'is", "Eesti podcastide edetabel",
                   "Eesti podcastid YouTube'i tellijate järgi. Spotify ja Apple'i kuulajaid siin ei ole, sest neid numbreid avalikult ei näe.",
                   [r for r in loojad if r["kat"] == "podcast"], uuendatud),
        kategooria(juur, "mangud/", f"Eesti mänguyoutuberid ja striimijad {aasta}", "Eesti mänguyoutuberid",
                   "Eesti mängukanalid ja striimijad YouTube'i tellijate järgi.", [r for r in loojad if r["kat"] == "mang"], uuendatud),
        kategooria(juur, "minecraft/", f"Eesti Minecrafti youtuberid {aasta}", "Eesti Minecrafti youtuberid",
                   "Eesti kanalid, mille viimase 15 video seas on vähemalt 2 Minecrafti videot.", [r for r in loojad if minecraft(r)], uuendatud),
        mang(juur),
    ]
