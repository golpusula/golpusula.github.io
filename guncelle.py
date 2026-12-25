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
satirlar = [s.strip() for s in open("toto.txt", encoding="utf-8-sig") if s.strip() and not s.startswith("#")]
toto = {"baslik": satirlar[0], "mac": [s.split(" - ") for s in satirlar[1:] if " - " in s]}
sayfa = sayfa.replace("/*TOTO*/null", json.dumps(toto, ensure_ascii=False).replace("<", "\\u003c"))
SAYAC = ""  # goatcounter.com'da sectigin kod, ornek: "golpusula"
if SAYAC:
    sayfa = sayfa.replace("</body>", f'<script data-goatcounter="https://{SAYAC}.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script></body>')
open("index.html", "w", encoding="utf-8").write(sayfa)
