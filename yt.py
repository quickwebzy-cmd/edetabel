"""YouTube'i avalike numbrite lugemine ilma API võtmeta.

kanal_info(channel_id)  -> tellijad, vaatamised kokku, videote arv, riik, nimi, pilt
kanal_rss(channel_id)   -> kuni 15 viimast videot (id, pealkiri, kuupäev, vaatamised)
"""
import html
import re
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
PAISED = {
    "User-Agent": UA,
    "Accept-Language": "en-US,en;q=0.9",
    "Cookie": "SOCS=CAI",  # ilma selleta tuleb EL-is küpsiste leht
}


def _get(url, katseid=3):
    viga = None
    for i in range(katseid):
        try:
            req = urllib.request.Request(url, headers=PAISED)
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            viga = e
        except Exception as e:  # võrk, timeout
            viga = e
        time.sleep(2 + 3 * i)
    raise RuntimeError(f"{url}: {viga}")


def _arv(tekst):
    """'627 subscribers' -> 627, '12.3K' -> 12300, '1.2M views' -> 1200000."""
    if not tekst:
        return None
    m = re.search(r"([\d.,]+)\s*([KMB])?", tekst)
    if not m:
        return None
    n = m.group(1)
    k = m.group(2)
    if k:
        return int(round(float(n.replace(",", "")) * {"K": 1e3, "M": 1e6, "B": 1e9}[k]))
    return int(n.replace(",", "").replace(".", ""))


def _json_str(s):
    try:
        return s.encode("utf-8").decode("unicode_escape").encode("latin-1").decode("utf-8")
    except Exception:
        return s


def kanal_info(channel_id):
    t = _get(f"https://www.youtube.com/channel/{channel_id}/about")
    if t is None:
        return None

    def leia(muster):
        m = re.search(muster, t)
        return m.group(1) if m else None

    nimi = leia(r'<meta property="og:title" content="([^"]*)"')
    pilt = leia(r'<meta property="og:image" content="([^"]*)"')
    kirjeldus = leia(r'<meta property="og:description" content="([^"]*)"')
    handle = leia(r'"canonicalBaseUrl":"/(@[^"]+)"') or leia(r'youtube\.com/(@[\w.\-]+)"')
    riik = leia(r'"country":"([^"]+)"')
    return {
        "id": channel_id,
        "nimi": html.unescape(nimi) if nimi else None,
        "handle": handle,
        "pilt": pilt,
        "kirjeldus": html.unescape(kirjeldus) if kirjeldus else "",
        "riik": _json_str(riik) if riik else None,
        "tellijad": _arv(leia(r'"subscriberCountText":"([^"]+)"')),
        "vaatamisi": _arv(leia(r'"viewCountText":"([^"]+)"')),
        "videoid": _arv(leia(r'"videoCountText":"([^"]+)"')),
        "liitus": leia(r'"joinedDateText":\{"content":"Joined ([^"]+)"'),
    }


NS = {
    "a": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "m": "http://search.yahoo.com/mrss/",
}


def kanal_rss(channel_id):
    t = _get(f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}")
    if not t:
        return []
    try:
        juur = ET.fromstring(t)
    except ET.ParseError:
        return []
    videod = []
    for e in juur.findall("a:entry", NS):
        st = e.find("m:group/m:community/m:statistics", NS)
        link = e.find("a:link", NS)
        href = link.get("href") if link is not None else ""
        videod.append({
            "id": e.findtext("yt:videoId", "", NS),
            "pealkiri": e.findtext("a:title", "", NS),
            "aeg": e.findtext("a:published", "", NS),
            "vaatamisi": int(st.get("views")) if st is not None and st.get("views") else None,
            "short": "/shorts/" in href,
        })
    return videod
