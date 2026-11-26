import shutil
from pathlib import Path
p = Path("app/directory.py")
t = p.read_text(encoding="utf-8").replace("\r\n", "\n")
a = t.index("def _osm(")
b = t.index("def _reply(")
new = r'''OVERPASS = ["https://overpass-api.de/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter",
            "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
_geo = {}
_osm_down = False


def _geocode(city):
    k = normaliser(city)
    if k in _geo:
        return _geo[k]
    g = httpx.get("https://nominatim.openstreetmap.org/search",
                  params={"q": f"{city}, {COUNTRY}", "format": "json", "limit": 1}, headers=UA, timeout=10).json()
    _geo[k] = g[0]["boundingbox"] if g else None
    return _geo[k]


def _osm(kind, spec_osm, city):
    global _osm_down
    _osm_down = False
    key = (kind, spec_osm, normaliser(city))
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < 3600:
        return hit[1]
    try:
        bb = _geocode(city)
        if not bb:
            return []
        s, n, w, e = bb
    except Exception as ex:
        print("annuaire OSM (geocodage) :", type(ex).__name__, str(ex)[:120])
        _osm_down = True
        return []
    filt = {"pharmacy": '["amenity"="pharmacy"]',
            "hospital": '["amenity"~"^(hospital|clinic)$"]',
            "dentist": '["amenity"="dentist"]',
            "doctor": '["amenity"~"^(doctors|clinic)$"]'}[kind]
    if kind == "doctor" and spec_osm:
        filt += f'["healthcare:speciality"~"{spec_osm}",i]'
    q = f"[out:json][timeout:12];nwr{filt}({s},{w},{n},{e});out center 30;"
    data = None
    for url in OVERPASS:
        try:
            r = httpx.post(url, data={"data": q}, headers=UA, timeout=15)
            if r.status_code == 200:
                data = r.json()
                break
            print("annuaire OSM :", url, r.status_code)
        except Exception as ex:
            print("annuaire OSM :", url, type(ex).__name__)
    if data is None:
        _osm_down = True
        return []
    items = []
    for el in data.get("elements", []):
        tg = el.get("tags", {})
        name = tg.get("name") or tg.get("name:fr")
        if not name:
            continue
        ctr = el.get("center") or {}
        items.append({"name": name, "specialty": tg.get("healthcare:speciality", "").replace(";", ", ").replace("_", " "),
                      "address": " ".join(x for x in (tg.get("addr:housenumber"), tg.get("addr:street")) if x),
                      "city": tg.get("addr:city", city), "phone": tg.get("phone") or tg.get("contact:phone") or "",
                      "source": "osm", "lat": el.get("lat") or ctr.get("lat"), "lon": el.get("lon") or ctr.get("lon")})
    items.sort(key=lambda i: (not i["phone"], not i["address"]))
    items = items[:6]
    _cache[key] = (time.time(), items)
    return items


'''
t = t[:a] + new + t[b:]
old = '''    if not items:
        return _reply(f"Je n'ai trouvé'''
add = '''    if not items and _osm_down:
        return _reply("Le service de recherche de contacts est momentanément indisponible. Réessaie dans quelques minutes, "
                      "ou demande à ton pharmacien, à ton médecin ou à ta mutuelle.", [])
    if not items:
        return _reply(f"Je n'ai trouvé'''
t = t.replace(old, add, 1)
shutil.copy(p, str(p) + ".bak28")
p.write_text(t, encoding="utf-8", newline="\n")
print("applique")
