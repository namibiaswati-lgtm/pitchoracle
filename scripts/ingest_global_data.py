import csv, io, json, re, sqlite3, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine.stats_predictor import predict_fixture, summarize_team

DB_PATH = ROOT / "data" / "pitchoracle.sqlite3"
FD_DIVS = [("2627", d) for d in ("E0","E1","E2","E3","SP1","SP2","D1","D2","I1","I2","F1","F2","N1","B1","P1","T1","G1","SC0")] + [("2526", d) for d in ("E0","E1","SP1","D1","I1","F1","N1","P1")]
ESPN_LEAGUES = [("eng.1","Premier League"),("eng.2","Championship"),("eng.3","League One"),("esp.1","La Liga"),("esp.2","La Liga 2"),("ger.1","Bundesliga"),("ger.2","2. Bundesliga"),("ita.1","Serie A"),("ita.2","Serie B"),("fra.1","Ligue 1"),("fra.2","Ligue 2"),("ned.1","Eredivisie"),("por.1","Primeira Liga"),("bel.1","Belgian Pro League"),("tur.1","Super Lig"),("sco.1","Scottish Premiership"),("gre.1","Greek Super League"),("uefa.champions","Champions League"),("uefa.europa","Europa League"),("uefa.europa.conf","Conference League"),("bra.1","Brasileirao"),("arg.1","Argentine Liga"),("mex.1","Liga MX"),("ksa.1","Saudi Pro League"),("aus.1","A-League"),("rsa.1","South African PSL")]
ALIASES = {"man city":"manchester city","man united":"manchester united","man utd":"manchester united","spurs":"tottenham","tottenham hotspur":"tottenham","nottm forest":"nottingham forest","wolves":"wolverhampton","newcastle united":"newcastle","west ham united":"west ham","fc barcelona":"barcelona","real sociedad":"sociedad","atletico madrid":"ath madrid","bayern munich":"bayern","borussia dortmund":"dortmund","inter milan":"inter","ac milan":"milan","paris saint germain":"paris sg","afc ajax":"ajax"}

def norm_team(name):
    s = re.sub(r"[^a-z0-9\s]", "", name.lower()).strip()
    s = re.sub(r"\b(fc|cf|afc|sc|ac|as|fk|sk|aif|united|city)\b", "", s).strip()
    return ALIASES.get(re.sub(r"\s+", " ", s), re.sub(r"\s+", " ", s)) or name.lower().strip()

def fetch_url(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=10) as r: return r.read().decode("utf-8", errors="ignore")

def ti(v, d=0):
    try: return int(float(v))
    except Exception: return d

def parse_fd(args):
    s, d = args
    out = []
    try:
        for r in csv.DictReader(io.StringIO(fetch_url("https://www.football-data.co.uk/mmz4281/" + f"{s}/{d}.csv"))):
            h, a = r.get("HomeTeam","").strip(), r.get("AwayTeam","").strip()
            if h and a and r.get("FTHG"):
                out.append({"date":r.get("Date",""),"home":norm_team(h),"away":norm_team(a),"fthg":ti(r.get("FTHG")),"ftag":ti(r.get("FTAG")),"hthg":ti(r.get("HTHG")),"htag":ti(r.get("HTAG")),"hc":ti(r.get("HC"),5),"ac":ti(r.get("AC"),5),"hy":ti(r.get("HY"),2),"ay":ti(r.get("AY"),2),"hr":ti(r.get("HR")),"ar":ti(r.get("AR"))})
    except Exception: pass
    return out

def fetch_espn(args):
    slug, lname, dstr = args
    out = []
    try:
        data = json.loads(fetch_url("https://site.api.espn.com/apis/site/v2/sports/soccer/" + f"{slug}/scoreboard?dates={dstr}"))
        for ev in data.get("events", []):
            comp = (ev.get("competitions") or [{}])[0]
            ts = comp.get("competitors") or []
            if len(ts) < 2: continue
            ho = next((t for t in ts if t.get("homeAway") == "home"), ts[0])
            ao = next((t for t in ts if t.get("homeAway") == "away"), ts[1])
            hn, an = ho.get("team",{}).get("displayName",""), ao.get("team",{}).get("displayName","")
            out.append({"fixture_id":f"espn-{ev.get('id')}","league":lname,"date_str":dstr,"kickoff":ev.get("date",""),"home_team":hn,"away_team":an,"home_norm":norm_team(hn),"away_norm":norm_team(an),"hf":ho.get("form",""),"af":ao.get("form","")})
    except Exception: pass
    return out

def run():
    print("1/3 Downloading historical stats...")
    hist = []
    with ThreadPoolExecutor(max_workers=10) as ex:
        for b in ex.map(parse_fd, FD_DIVS): hist.extend(b)
    print(f"    Loaded {len(hist)} matches.")
    print("2/3 Fetching global fixtures (Thu-Sun)...")
    today = datetime.now(timezone.utc)
    dates = [(today + timedelta(days=i)).strftime("%Y%m%d") for i in range(4)]
    raw = []
    with ThreadPoolExecutor(max_workers=12) as ex:
        for b in ex.map(fetch_espn, [(s, n, d) for s, n in ESPN_LEAGUES for d in dates]): raw.extend(b)
    print(f"    Collected {len(raw)} fixtures.")
    print("3/3 Computing 26-market probabilities...")
    cache, out = {}, []
    for f in raw:
        hn, an = f["home_norm"], f["away_norm"]
        if hn not in cache: cache[hn] = summarize_team(hist, hn)
        if an not in cache: cache[an] = summarize_team(hist, an)
        hp, ap = cache[hn], cache[an]
        if hp and f["hf"] and hp["form_l5"] == "-----": hp["form_l5"] = f["hf"][:5]
        if ap and f["af"] and ap["form_l5"] == "-----": ap["form_l5"] = f["af"][:5]
        out.append({**f, "prediction": predict_fixture(hp, ap)})
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("CREATE TABLE IF NOT EXISTS snapshots (id INTEGER PRIMARY KEY, updated_at TEXT, payload TEXT)")
    conn.execute("DELETE FROM snapshots")
    conn.execute("INSERT INTO snapshots (updated_at, payload) VALUES (?, ?)", (datetime.now(timezone.utc).isoformat(), json.dumps(out)))
    conn.commit(); conn.close()
    print(f"    Saved {len(out)} analyzed fixtures!")

if __name__ == "__main__": run()
