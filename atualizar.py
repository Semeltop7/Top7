"""Descarrega jogos e resultados do football-data.co.uk e gera dados.json"""
import csv, io, json, sys, urllib.request
from datetime import datetime, timezone

LIGAS = {"E0": "Premier League", "SP1": "La Liga", "I1": "Serie A",
         "D1": "Bundesliga", "F1": "Ligue 1", "P1": "Liga Portugal"}
BASE = "https://www.football-data.co.uk"
N, MIN = 10, 5  # últimos 10 jogos em casa / fora; mínimo 5

def ler(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    raw = urllib.request.urlopen(req, timeout=60).read()
    try: txt = raw.decode("utf-8-sig")
    except UnicodeDecodeError: txt = raw.decode("latin-1")
    return list(csv.DictReader(io.StringIO(txt)))

def data(s):
    return datetime.strptime(s, "%d/%m/%Y" if len(s) == 10 else "%d/%m/%y").date()

def num(r, *campos):
    try: return sum(float(r[c]) for c in campos)
    except (KeyError, TypeError, ValueError): return None

def media(v):
    v = [x for x in v if x is not None]
    return round(sum(v) / len(v), 2) if v else 0

hoje = datetime.now(timezone.utc).date()
y = hoje.year if hoje.month >= 7 else hoje.year - 1
epocas = [f"{a % 100:02d}{(a + 1) % 100:02d}" for a in (y - 1, y)]
hist = {}
for d in LIGAS:
    hist[d] = []
    for e in epocas:
        try: rows = ler(f"{BASE}/mmz4281/{e}/{d}.csv")
        except Exception as ex:
            print("aviso:", d, e, ex); continue
        hist[d] += [r for r in rows if r.get("Date") and num(r, "FTHG", "FTAG") is not None]
    hist[d].sort(key=lambda r: data(r["Date"]))

jogos = []
for f in ler(f"{BASE}/fixtures.csv"):
    d = f.get("Div")
    if d not in LIGAS or not f.get("Date") or data(f["Date"]) < hoje: continue
    h, a = f["HomeTeam"], f["AwayTeam"]
    H = [r for r in hist[d] if r["HomeTeam"] == h][-N:]
    A = [r for r in hist[d] if r["AwayTeam"] == a][-N:]
    if len(H) < MIN or len(A) < MIN:
        print("poucos dados:", h, "vs", a); continue
    jogos.append({
        "liga": LIGAS[d], "data": str(data(f["Date"])), "h": h, "a": a,
        "hs": media(num(r, "FTHG") for r in H), "hc": media(num(r, "FTAG") for r in H),
        "as": media(num(r, "FTAG") for r in A), "ac": media(num(r, "FTHG") for r in A),
        "co": media(num(r, "HC", "AC") for r in H + A),
        "ca": media(num(r, "HY", "AY", "HR", "AR") for r in H + A)})

if not any(hist.values()): sys.exit("Nenhum histórico descarregado; dados.json não foi alterado.")
out = {"atualizado": datetime.now(timezone.utc).isoformat(timespec="minutes"), "jogos": jogos}
with open("dados.json", "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1)
print(len(jogos), "jogos guardados")
