"""Igapäevane korjaja: loeb iga kanali numbrid, salvestab päeva hetktõmmise ja ehitab lehe andmed.

Käivita:  python korja.py            (korjab ja ehitab)
          python korja.py --ehita    (ainult ehitab lehe andmed olemasolevatest hetktõmmistest)

Failid:
  kanalid.csv                 nimekiri (id, nimi, kategooria, peidus)
  andmed/hetked/AAAA-KK-PP.json   iga päeva numbrid
  sait/andmed.js              see, mida leht näitab
"""
import csv
import datetime as dt
import glob
import json
import os
import sys
import time
from urllib.parse import unquote

import lehed
import yt

SIIN = os.path.dirname(os.path.abspath(__file__))
KANALID = os.path.join(SIIN, "kanalid.csv")
# GitHubis on failid hoidla juurkaustas, seal annab töövoog need kaks teed ette
HETKED = os.environ.get("EDETABEL_HETKED") or os.path.join(SIIN, "andmed", "hetked")
VALJUND = os.environ.get("EDETABEL_VALJUND") or os.path.join(SIIN, "sait", "andmed.js")
VIIMANE = os.path.join(HETKED, "viimane.json")  # täielik viimane seis koos videotega

# Kanali vaatamiste arv hüppas, aga videote vaatamised seda ei kinnita: kasvu loeme alles sellest hetktõmmisest.
# Lolala: 22.–23.12 +667 026, samal ajal said 15 viimast videot kokku umbes 12 000 vaatamist juurde.
KASV_ALATES = {"UCMs1kSXBvdz6FNUspm2awmg": "2026-12-23"}


def luhike(hetk):
    """Ajaloo jaoks piisab numbritest, videod on ainult failis viimane.json."""
    return {"kuupaev": hetk["kuupaev"], "kanalid": {
        cid: {"tellijad": k.get("tellijad"), "vaatamisi": k.get("vaatamisi"), "videoid": k.get("videoid")}
        for cid, k in hetk["kanalid"].items()}}


def loe_kanalid():
    with open(KANALID, encoding="utf-8-sig", newline="") as f:
        return [r for r in csv.DictReader(f) if r.get("id") and r.get("peidus", "") != "1"]


def korja(tana):
    kanalid = loe_kanalid()
    eelmine = loe(VIIMANE) if os.path.exists(VIIMANE) else None
    tulemus = {}
    vigu = 0
    for i, k in enumerate(kanalid):
        cid = k["id"]
        try:
            info = yt.kanal_info(cid)
            if not info or info["vaatamisi"] is None:
                raise RuntimeError("numbreid ei leitud")
            videod = yt.kanal_rss(cid)
            tulemus[cid] = {
                "nimi": info["nimi"], "handle": info["handle"], "pilt": info["pilt"],
                "tellijad": info["tellijad"], "vaatamisi": info["vaatamisi"],
                "videoid": info["videoid"], "videod": videod,
            }
        except Exception as e:
            vigu += 1
            print(f"VIGA {cid} {k.get('nimi')}: {e}", flush=True)
            if eelmine and cid in eelmine["kanalid"]:
                vana = dict(eelmine["kanalid"][cid])
                vana["vana"] = True
                tulemus[cid] = vana
        if i % 25 == 0:
            print(f"{i}/{len(kanalid)}", flush=True)
        time.sleep(0.5)
    if vigu > 0.3 * len(kanalid):
        # YouTube ei vastanud (nt blokeeris): ära salvesta poolikut päeva
        print(f"KATKESTAN: {vigu} viga {len(kanalid)} kanalist, midagi ei salvestatud", flush=True)
        sys.exit(1)
    os.makedirs(HETKED, exist_ok=True)
    hetk = {"kuupaev": tana, "kanalid": tulemus}
    with open(VIIMANE, "w", encoding="utf-8") as f:
        json.dump(hetk, f, ensure_ascii=False)
    tee = os.path.join(HETKED, f"{tana}.json")
    with open(tee, "w", encoding="utf-8") as f:
        json.dump(luhike(hetk), f, ensure_ascii=False)
    print(f"hetktõmmis {tee}: {len(tulemus)} kanalit, vigu {vigu}", flush=True)


def hetked():
    return sorted(t for t in glob.glob(os.path.join(HETKED, "*.json"))
                  if os.path.basename(t)[:4].isdigit())


def loe(tee):
    with open(tee, encoding="utf-8") as f:
        return json.load(f)


def viimane_hetk(enne=None):
    for tee in reversed(hetked()):
        kp = os.path.basename(tee)[:10]
        if enne is None or kp < enne:
            return loe(tee)
    return None


def ehita():
    failid = hetked()
    if not failid:
        print("hetktõmmiseid pole")
        return
    uus = loe(failid[-1])
    if any("videod" in k for k in uus["kanalid"].values()):
        # vana kuju (videod ajaloofailis): tõsta täielik seis faili viimane.json
        with open(VIIMANE, "w", encoding="utf-8") as f:
            json.dump(uus, f, ensure_ascii=False)
        with open(failid[-1], "w", encoding="utf-8") as f:
            json.dump(luhike(uus), f, ensure_ascii=False)
    elif os.path.exists(VIIMANE):
        uus = loe(VIIMANE)
    tana = dt.date.fromisoformat(uus["kuupaev"])
    kuupaevad = [os.path.basename(t)[:10] for t in failid]

    def hetk_paevi_tagasi(n):
        """Hetktõmmis, mis on vähemalt n päeva vana (kõige uuem selline)."""
        piir = (tana - dt.timedelta(days=n)).isoformat()
        sobivad = [kp for kp in kuupaevad if kp <= piir]
        return loe(os.path.join(HETKED, sobivad[-1] + ".json")) if sobivad else None

    h1 = hetk_paevi_tagasi(1)
    h7 = hetk_paevi_tagasi(7)
    h30 = hetk_paevi_tagasi(30)
    algus = loe(failid[0]) if len(failid) > 1 else None

    parandus = {kp: loe(os.path.join(HETKED, kp + ".json")) for kp in set(KASV_ALATES.values()) if kp in kuupaevad}

    def vahe(cid, vana, voti, nyyd):
        alates = KASV_ALATES.get(cid)
        if voti == "vaatamisi" and vana and alates and vana["kuupaev"] < alates:
            vana = parandus.get(alates) if alates < uus["kuupaev"] else None
        if not vana or cid not in vana["kanalid"]:
            return None
        v = vana["kanalid"][cid].get(voti)
        if v is None or nyyd is None:
            return None
        return nyyd - v

    piir30 = (dt.datetime.combine(tana, dt.time(23, 59), dt.timezone.utc) - dt.timedelta(days=30)).isoformat()
    piir7 = (dt.datetime.combine(tana, dt.time(23, 59), dt.timezone.utc) - dt.timedelta(days=7)).isoformat()

    meta = {k["id"]: k for k in loe_kanalid()}
    read = []
    for cid, k in uus["kanalid"].items():
        if cid not in meta:
            continue
        videod = k.get("videod") or []
        v30 = [v for v in videod if v["aeg"] >= piir30]
        v7 = [v for v in videod if v["aeg"] >= piir7]
        parim7 = max(v7, key=lambda v: v["vaatamisi"] or 0) if v7 else None
        viimane = videod[0] if videod else None
        read.append({
            "id": cid,
            "nimi": meta[cid].get("nimi") or k["nimi"],
            "handle": unquote(k.get("handle") or "") or None,  # YouTube annab täpitähed kujul %C3%A4
            "pilt": k.get("pilt"),
            "kat": meta[cid].get("kategooria") or "looja",
            "tellijad": k.get("tellijad"),
            "vaatamisi": k.get("vaatamisi"),
            "videoid": k.get("videoid"),
            "v30": sum(v["vaatamisi"] or 0 for v in v30),
            "n30": len(v30),
            "n30_tais": len(videod) >= 15 and len(v30) == len(videod),
            "k1": vahe(cid, h1, "vaatamisi", k.get("vaatamisi")),
            "k7": vahe(cid, h7, "vaatamisi", k.get("vaatamisi")),
            "k30": vahe(cid, h30, "vaatamisi", k.get("vaatamisi")),
            "kalg": vahe(cid, algus, "vaatamisi", k.get("vaatamisi")),
            "t7": vahe(cid, h7, "tellijad", k.get("tellijad")),
            "talg": vahe(cid, algus, "tellijad", k.get("tellijad")),
            "viimane": {"id": viimane["id"], "pealkiri": viimane["pealkiri"], "aeg": viimane["aeg"],
                        "vaatamisi": viimane["vaatamisi"]} if viimane else None,
            "parim7": {"id": parim7["id"], "pealkiri": parim7["pealkiri"], "aeg": parim7["aeg"],
                       "vaatamisi": parim7["vaatamisi"], "short": parim7.get("short", False)} if parim7 else None,
        })

    lehed.lisa_slugid(read)
    andmed = {
        "uuendatud": uus["kuupaev"],
        "algus": kuupaevad[0],
        # 0 = kasvu veel ei näidata (teist mõõtmist pole või ükski number ei ole muutunud)
        "paevi": (tana - dt.date.fromisoformat(kuupaevad[0])).days if any(r["kalg"] for r in read) else 0,
        "on_k1": h1 is not None, "on_k7": any(r["k7"] for r in read), "on_k30": h30 is not None,
        "kanalid": read,
    }
    if os.path.dirname(VALJUND):
        os.makedirs(os.path.dirname(VALJUND), exist_ok=True)
    with open(VALJUND, "w", encoding="utf-8") as f:
        f.write("window.EDETABEL = ")
        json.dump(andmed, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")
    print(f"leht: {len(read)} kanalit, uuendatud {uus['kuupaev']}", flush=True)
    lehed.ehita(andmed, {cid: k.get("videod") or [] for cid, k in uus["kanalid"].items()},
                os.path.dirname(VALJUND) or ".")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--ehita" not in sys.argv:
        korja(dt.date.today().isoformat())
    ehita()
