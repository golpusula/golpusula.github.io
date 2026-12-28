import csv, io, json, sys, datetime, urllib.request

KOK = "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data"
LIGLER = {
    "Süper Lig": "TUR_1_super-lig", "İngiltere": "ENG_1_premier-league",
    "İspanya": "ESP_1_la-liga", "İtalya": "ITA_1_serie-a", "Almanya": "GER_1_bundesliga",
    "Fransa": "FRA_1_ligue-1", "Hollanda": "NED_1_eredivisie", "Portekiz": "POR_1_primeira-liga",
    "Belçika": "BEL_1_pro-league", "Yunanistan": "GRE_1_super-league", "İskoçya": "SCO_1_premiership",
    "Suudi Arabistan": "SAU_1_pro-league", "BAE": "UAE_1_uae-league", "Mısır": "EGY_1_premier-league",
    "Fas": "MAR_1_botola-pro", "Cezayir": "ALG_1_ligue-1", "Irak": "IRQ_1_stars-league",
    "Ürdün": "JOR_1_premier-league", "Kuveyt": "KUW_1_premier-league",
    "İngiltere 2": "ENG_2_championship",
    "İngiltere 3": "ENG_3_league-one",
    "İspanya 2": "ESP_2_segunda-division",
    "İtalya 2": "ITA_2_serie-b",
    "Almanya 2": "GER_2_2-bundesliga",
    "Fransa 2": "FRA_2_ligue-2",
    "Hollanda 2": "NED_2_eerste-divisie",
    "Portekiz 2": "POR_2_liga-portugal-2",
    "Belçika 2": "BEL_2_challenger-pro-league",
    "Türkiye 1. Lig": "TUR_2_1-lig",
    "İskoçya 2": "SCO_2_championship",
    "Yunanistan 2": "GRE_2_super-league-2",
}
yerel = sys.argv[1] if len(sys.argv) > 1 else None  # test icin data klasoru
bugun = datetime.date.today().isoformat()
sezon = datetime.date.today()
y = sezon.year if sezon.month >= 7 else sezon.year - 1
kod = f"{y % 100:02d}{(y + 1) % 100:02d}"

def oku(yol):
    try:
        if yerel:
            veri = open(f"{yerel}/{yol}", "rb").read()
        else:
            veri = urllib.request.urlopen(f"{KOK}/{yol}", timeout=30).read()
    except OSError as e:
        print("alinamadi:", yol, e)
        return []
    return list(csv.DictReader(io.StringIO(veri.decode("utf-8-sig", "replace"))))

V = {}
for ad, klasor in LIGLER.items():
    res = [r for r in oku(f"{klasor}/results_{kod}.csv") if r["ft_home"] and r["ft_away"]]
    if len(res) < 30:
        print("atlandi (az mac):", ad, len(res))
        continue
    fik = sorted(oku(f"{klasor}/fixtures_{kod}.csv"), key=lambda r: r["date"])
    V[ad] = {
        "mac": [[r["home"], r["away"], int(r["ft_home"]), int(r["ft_away"]), r["date"]] for r in res],
        "fikstur": [[r["home"], r["away"], ".".join(reversed(r["date"].split("-")))]
                    for r in fik if r["date"] >= bugun][:10],
        "son": ".".join(reversed(max(r["date"] for r in res).split("-"))),
    }
    print(ad, len(res), "mac,", len(V[ad]["fikstur"]), "yaklasan")
# sira: once Avrupa, sonra Turkiye, en altta Arap ligleri
TURK = ["Süper Lig", "Türkiye 1. Lig"]
ARAP = ["Suudi Arabistan", "BAE", "Mısır", "Fas", "Cezayir", "Irak", "Ürdün", "Kuveyt"]
V = dict(sorted(V.items(), key=lambda kv: 2 if kv[0] in ARAP else 1 if kv[0] in TURK else 0))
if not V:
    sys.exit("Veri yok, sayfa degistirilmedi.")
sayfa = open("sablon.html", encoding="utf-8").read().replace("/*VERI*/null", json.dumps(V, ensure_ascii=False).replace("<", "\\u003c"))
# --- xG (gol beklentisi): gole eklenince gecmis testte tahmin iyilesti ---
import difflib
XG_KOK = "https://raw.githubusercontent.com/TuncErdoganlar/futbol-veri-aynasi/main/data/fd"
XG_KOD = {"İngiltere": "E0", "İngiltere 2": "E1", "İngiltere 3": "E2", "İspanya": "SP1", "İspanya 2": "SP2",
          "Almanya": "D1", "Almanya 2": "D2", "İtalya": "I1", "İtalya 2": "I2", "Fransa": "F1", "Fransa 2": "F2",
          "Hollanda": "N1", "Portekiz": "P1", "Belçika": "B1", "Yunanistan": "G1", "İskoçya": "SC0",
          "İskoçya 2": "SC1", "Süper Lig": "T1"}
AGIRLIK = 0.6  # xG'nin payi, kalan 0.4 gercek gol

def benzer(a, b):
    return difflib.SequenceMatcher(None, a.lower(), b.lower()).ratio()

for lig, k in XG_KOD.items():
    if lig not in V:
        continue
    try:
        if yerel:
            continue
        metin = urllib.request.urlopen(f"{XG_KOK}/{kod}/{k}.csv", timeout=30).read().decode("utf-8-sig", "replace")
    except OSError as e:
        print("xg alinamadi:", lig, e)
        continue
    gunluk = {}
    for r in csv.DictReader(io.StringIO(metin)):
        if r.get("HxG") and r.get("AxG") and r.get("FTHG"):
            t = datetime.datetime.strptime(r["Date"], "%d/%m/%Y").date()
            gunluk.setdefault((int(r["FTHG"]), int(r["FTAG"])), []).append((t, r))
    eslesen = 0
    for m in V[lig]["mac"]:
        t = datetime.date.fromisoformat(m[4])
        aday = [(benzer(m[0], r["HomeTeam"]) + benzer(m[1], r["AwayTeam"]), r)
                for g, r in gunluk.get((m[2], m[3]), []) if abs((g - t).days) <= 1]
        if not aday:
            continue
        puan, r = max(aday, key=lambda x: x[0])
        if puan < 0.8 and len(aday) > 1:
            continue
        m += [round((1 - AGIRLIK) * m[2] + AGIRLIK * float(r["HxG"]), 2),
              round((1 - AGIRLIK) * m[3] + AGIRLIK * float(r["AxG"]), 2)]
        eslesen += 1
    print("xg", lig, eslesen, "/", len(V[lig]["mac"]))

# --- Avrupa kupalari: farkli ligleri kiyaslamak icin lig gucu ---
import math, unicodedata
UEFA = {"Şampiyonlar Ligi": "UEFA_1_champions-league", "Avrupa Ligi": "UEFA_1_europa-league", "Konferans Ligi": "UEFA_1_conference-league"}
BIRINCI = ["İngiltere", "İspanya", "İtalya", "Almanya", "Fransa", "Hollanda", "Portekiz", "Belçika", "Yunanistan", "İskoçya", "Süper Lig"]
ESAD = {"atletico madrid": "atletico de madrid", "atleti": "atletico de madrid", "paris": "paris sg", "inter escaldes": "escaldes", "bayern munich": "bayern munchen", "rennes": "stade rennais", "union sg": "union st gilloise", "hearts": "heart of midlothian",
        "manchester city": "man city", "manchester united": "man utd", "tottenham hotspur": "spurs", "tottenham": "spurs",
        "paris saint germain": "paris sg", "internazionale": "inter", "borussia dortmund": "dortmund",
        "bayer leverkusen": "leverkusen", "sporting cp": "sporting lisbon", "nottingham forest": "nottm forest",
        "vfb stuttgart": "stuttgart", "real betis": "betis", "celta vigo": "celta", "olympique lyonnais": "lyon",
        "olympique marseille": "marseille", "eintracht frankfurt": "ein frankfurt", "union saint gilloise": "union st gilloise"}
EK = {"fc", "cf", "sc", "ac", "as", "afc", "sk", "fk", "cp", "rc", "ssc", "losc", "ogc", "rsc", "kv", "krc", "kaa", "sv", "vfb", "tsg", "rb"}
def sade(ad):
    a = unicodedata.normalize("NFD", ad.lower().replace("ı", "i").replace("ø", "o"))
    a = "".join(c for c in a if c.isalnum() or c in " -").replace("-", " ")
    a = " ".join(w for w in a.split() if not w.isdigit())
    a = ESAD.get(a, a)
    return " ".join(w for w in a.split() if w not in EK) or a

takimlar = {}
for lig in BIRINCI:
    for m in V.get(lig, {}).get("mac", []):
        for ad in m[:2]:
            takimlar[sade(ad)] = (lig, ad)

def bul(ad):
    a = sade(ad)
    if a in takimlar:
        return takimlar[a]
    w = set(a.split())
    aday = [v for k, v in takimlar.items() if set(k.split()) <= w or w <= set(k.split())]
    return aday[0] if len(aday) == 1 else None

kupa, gorulen, fikstur, bulunamayan = [], set(), {}, set()
for kupa_adi, klasor in UEFA.items():
    for r in oku(f"{klasor}/results_{kod}.csv"):
        if not (r["ft_home"] and r["ft_away"]):
            continue
        anahtar = (r["date"], r["ft_home"], r["ft_away"], sade(r["home"])[:4], sade(r["away"])[:4])
        if anahtar in gorulen:
            continue
        gorulen.add(anahtar)
        bulunamayan.update(t for t in (r["home"], r["away"]) if not bul(t))
        kupa.append((bul(r["home"]), bul(r["away"]), int(r["ft_home"]), int(r["ft_away"])))
    for r in oku(f"{klasor}/fixtures_{kod}.csv"):
        h, a = bul(r["home"]), bul(r["away"])
        if r["date"] >= bugun and h and a:
            fikstur[(r["date"], h[1], a[1])] = [kupa_adi, h[0], h[1], a[0], a[1], ".".join(reversed(r["date"].split("-")))]

def oran(t, i):  # takimin kendi ligine gore gol atma (i=0) / yeme (i=1) orani
    mac = V[t[0]]["mac"]
    G = sum(m[2] + m[3] for m in mac) / len(mac) / 2
    G = sum(sum(m[-2:] if len(m) > 5 else m[2:4]) for m in mac) / len(mac) / 2
    g = []
    for m in mac:
        if t[1] in m[:2]:
            x, y = m[5:7] if len(m) > 5 else m[2:4]
            g.append((x, y) if m[0] == t[1] else (y, x))
    return (sum(x[i] for x in g) + 4 * G) / (len(g) + 4) / G

EH = sum(k[2] for k in kupa) / max(len(kupa), 1)
DP = sum(k[3] for k in kupa) / max(len(kupa), 1)
iki = [(h, a, x, y, EH * oran(h, 0) * oran(a, 1), DP * oran(a, 0) * oran(h, 1))
       for h, a, x, y in kupa if h and a and h[0] != a[0]]
guc = {h[0]: 0.0 for h, *_ in iki} | {a[0]: 0.0 for _, a, *_ in iki}
for _ in range(2000):
    egim = {k: -8 * v for k, v in guc.items()}  # az macta ortalamaya cek
    for h, a, x, y, lh, la in iki:
        f = math.exp(guc[h[0]] - guc[a[0]])
        e = (x - lh * f) - (y - la / f)
        egim[h[0]] += e
        egim[a[0]] -= e
    for k in guc:
        guc[k] += 0.003 * egim[k]
AVR = {"eh": EH, "dp": DP, "guc": guc, "mac": len(iki), "fikstur": list(fikstur.values())}
sayfa = sayfa.replace("/*AVR*/null", json.dumps(AVR, ensure_ascii=False).replace("<", "\\u003c"))
print("kupa:", len(kupa), "kiyaslanan:", len(iki), "fikstur:", len(fikstur), {k: round(v, 2) for k, v in guc.items()})

satirlar = [s.strip() for s in open("toto.txt", encoding="utf-8-sig") if s.strip() and not s.startswith("#")]
toto = {"baslik": satirlar[0], "mac": [s.split(" - ") for s in satirlar[1:] if " - " in s]}
sayfa = sayfa.replace("/*TOTO*/null", json.dumps(toto, ensure_ascii=False).replace("<", "\\u003c"))
SAYAC = ""  # goatcounter.com'da sectigin kod, ornek: "golpusula"
if SAYAC:
    sayfa = sayfa.replace("</body>", f'<script data-goatcounter="https://{SAYAC}.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script></body>')
open("index.html", "w", encoding="utf-8").write(sayfa)
