import math

def poisson_pmf(k, lam):
    return (1.0 if k == 0 else 0.0) if lam <= 0 else (lam ** k) * math.exp(-lam) / math.factorial(k)

def dc_tau(x, y, lh, la, rho=-0.08):
    if x == 0 and y == 0: return 1.0 - (lh * la * rho)
    if x == 0 and y == 1: return 1.0 + (lh * rho)
    if x == 1 and y == 0: return 1.0 + (la * rho)
    if x == 1 and y == 1: return 1.0 - rho
    return 1.0

def clamp_pct(v): return round(max(1.0, min(99.0, v * 100.0)), 1)
def tier_for(p): return "HIGH" if p >= 75 else ("STRONG" if p >= 65 else ("MODERATE" if p >= 55 else "LOW"))

def summarize_team(matches, team):
    tm = sorted([m for m in matches if m["home"] == team or m["away"] == team], key=lambda x: x["date"], reverse=True)[:10]
    if not tm: return None
    n = len(tm)
    gf = ga = htgf = htga = cf = ca = crd = btts = o25 = u25 = ht00 = ht_fts = 0
    res = []
    for m in tm:
        h = m["home"] == team
        sf, sa = (m["fthg"], m["ftag"]) if h else (m["ftag"], m["fthg"])
        hsf, hsa = (m["hthg"], m["htag"]) if h else (m["htag"], m["hthg"])
        gf += sf; ga += sa; htgf += hsf; htga += hsa
        cf += m["hc"] if h else m["ac"]; ca += m["ac"] if h else m["hc"]
        crd += m["hy"] + m["ay"] + m["hr"] + m["ar"]
        if sf > 0 and sa > 0: btts += 1
        if sf + sa > 2: o25 += 1
        else: u25 += 1
        if hsf + hsa == 0: ht00 += 1
        if hsf == 0: ht_fts += 1
        res.append("W" if sf > sa else ("D" if sf == sa else "L"))
    st = []
    w = next((i for i, r in enumerate(res) if r != "W"), len(res))
    l = next((i for i, r in enumerate(res) if r != "L"), len(res))
    if w >= 3: st.append(f"Won {w} straight")
    if l >= 3: st.append(f"Lost {l} straight")
    if ga / n >= 1.9: st.append(f"Weak def ({ga/n:.1f} GA/g)")
    elif ga / n <= 0.7: st.append(f"Strong def ({ga/n:.1f} GA/g)")
    if btts / n >= 0.7: st.append(f"BTTS {btts}/{n}")
    if u25 / n >= 0.7: st.append(f"Under 2.5 {u25}/{n}")
    if ht_fts / n >= 0.7: st.append(f"0 1H goals {ht_fts}/{n}")
    if (cf + ca) / n >= 11.0: st.append(f"{(cf+ca)/n:.1f} avg corners")
    if crd / n >= 4.5: st.append(f"{crd/n:.1f} avg cards")
    return {"form_l5": "".join(res[:5]), "gf_pg": round(gf/n,2), "ga_pg": round(ga/n,2), "ht_gf_pg": round(htgf/n,2), "ht_ga_pg": round(htga/n,2), "cf_pg": round(cf/n,2), "ca_pg": round(ca/n,2), "cards_pg": round(crd/n,2), "btts_rate": round(btts/n,2), "o25_rate": round(o25/n,2), "ht00_rate": round(ht00/n,2), "ht_fts_rate": round(ht_fts/n,2), "streaks": st}

def predict_fixture(hs, as_):
    hs = hs or {"form_l5":"-----","gf_pg":1.4,"ga_pg":1.25,"ht_gf_pg":0.6,"ht_ga_pg":0.55,"cf_pg":5.1,"ca_pg":4.9,"cards_pg":3.8,"btts_rate":0.52,"o25_rate":0.5,"ht00_rate":0.3,"ht_fts_rate":0.52,"streaks":[]}
    as_ = as_ or {"form_l5":"-----","gf_pg":1.2,"ga_pg":1.35,"ht_gf_pg":0.52,"ht_ga_pg":0.6,"cf_pg":4.7,"ca_pg":5.2,"cards_pg":3.9,"btts_rate":0.52,"o25_rate":0.5,"ht00_rate":0.32,"ht_fts_rate":0.55,"streaks":[]}
    lh = max(0.35, min(3.8, ((hs["gf_pg"] + as_["ga_pg"]) / 2.0) * 1.08))
    la = max(0.30, min(3.5, ((as_["gf_pg"] + hs["ga_pg"]) / 2.0) * 0.94))
    mat = [[poisson_pmf(i, lh) * poisson_pmf(j, la) * dc_tau(i, j, lh, la) for j in range(7)] for i in range(7)]
    tp = sum(sum(r) for r in mat)
    ph = pd = pa = pb = po15 = po25 = po35 = po45 = phb = pab = 0.0
    for i in range(7):
        for j in range(7):
            p = mat[i][j] / tp
            if i > j: ph += p; phb += (p if j > 0 else 0)
            elif i == j: pd += p
            else: pa += p; pab += (p if i > 0 else 0)
            if i > 0 and j > 0: pb += p
            t = i + j
            if t >= 2: po15 += p
            if t >= 3: po25 += p
            if t >= 4: po35 += p
            if t >= 5: po45 += p
    pb = 0.65 * pb + 0.35 * ((hs["btts_rate"] + as_["btts_rate"]) / 2.0)
    po25 = 0.65 * po25 + 0.35 * ((hs["o25_rate"] + as_["o25_rate"]) / 2.0)
    hlh, hla = max(0.15, (hs["ht_gf_pg"] + as_["ht_ga_pg"]) / 2.0), max(0.15, (as_["ht_gf_pg"] + hs["ht_ga_pg"]) / 2.0)
    pht00 = 0.6 * math.exp(-(hlh + hla)) + 0.4 * ((hs["ht00_rate"] + as_["ht00_rate"]) / 2.0)
    p1h = sum(poisson_pmf(i, hlh) * poisson_pmf(j, hla) for i in range(5) for j in range(5) if i > j)
    p1a = sum(poisson_pmf(i, hlh) * poisson_pmf(j, hla) for i in range(5) for j in range(5) if j > i)
    slh, sla = max(0.2, lh - hlh), max(0.2, la - hla)
    p2h = sum(poisson_pmf(i, slh) * poisson_pmf(j, sla) for i in range(5) for j in range(5) if i > j)
    p2a = sum(poisson_pmf(i, slh) * poisson_pmf(j, sla) for i in range(5) for j in range(5) if j > i)
    ec = ((hs["cf_pg"] + as_["ca_pg"]) / 2.0) + ((as_["cf_pg"] + hs["ca_pg"]) / 2.0)
    hcs = ((hs["cf_pg"] + as_["ca_pg"]) / 2.0) / max(1.0, ec)
    po95c = 1.0 - sum(poisson_pmf(k, ec) for k in range(10))
    ecrd = (hs["cards_pg"] + as_["cards_pg"]) / 2.0
    po35crd = 1.0 - sum(poisson_pmf(k, ecrd) for k in range(4))
    mkts = [
        {"key":"home_win","label":"Home Straight Win","pct":clamp_pct(ph)},
        {"key":"away_win","label":"Away Straight Win","pct":clamp_pct(pa)},
        {"key":"draw","label":"Full-Time Draw","pct":clamp_pct(pd)},
        {"key":"dc_1x","label":"Home or Draw (1X)","pct":clamp_pct(ph+pd)},
        {"key":"dc_x2","label":"Away or Draw (X2)","pct":clamp_pct(pa+pd)},
        {"key":"o15","label":"Over 1.5 Goals","pct":clamp_pct(po15)},
        {"key":"o25","label":"Over 2.5 Goals","pct":clamp_pct(po25)},
        {"key":"o35","label":"Over 3.5 Goals","pct":clamp_pct(po35)},
        {"key":"o45","label":"Over 4.5 Goals","pct":clamp_pct(po45)},
        {"key":"u45","label":"Under 4.5 Ceiling","pct":clamp_pct(1-po45)},
        {"key":"u35","label":"Under 3.5 Ceiling","pct":clamp_pct(1-po35)},
        {"key":"u25","label":"Under 2.5 Goals","pct":clamp_pct(1-po25)},
        {"key":"u15","label":"Under 1.5 Goals","pct":clamp_pct(1-po15)},
        {"key":"btts_yes","label":"BTTS Yes","pct":clamp_pct(pb)},
        {"key":"btts_no","label":"BTTS No (Clean Sheet)","pct":clamp_pct(1-pb)},
        {"key":"home_btts","label":"Home Win & BTTS","pct":clamp_pct(phb)},
        {"key":"away_btts","label":"Away Win & BTTS","pct":clamp_pct(pab)},
        {"key":"ht00","label":"1st Half Draw 0-0","pct":clamp_pct(pht00)},
        {"key":"ht_home","label":"1st Half Home Win","pct":clamp_pct(p1h)},
        {"key":"ht_away","label":"1st Half Away Win","pct":clamp_pct(p1a)},
        {"key":"sh_home","label":"2nd Half Home Win","pct":clamp_pct(p2h)},
        {"key":"sh_away","label":"2nd Half Away Win","pct":clamp_pct(p2a)},
        {"key":"c_o95","label":f"Over 9.5 Corners (Proj {ec:.1f})","pct":clamp_pct(po95c)},
        {"key":"c_home","label":"Home Most Corners","pct":clamp_pct(hcs)},
        {"key":"c_away","label":"Away Most Corners","pct":clamp_pct(1-hcs)},
        {"key":"crd_o35","label":f"Over 3.5 Cards (Proj {ecrd:.1f})","pct":clamp_pct(po35crd)},
    ]
    for m in mkts: m["tier"] = tier_for(m["pct"])
    top = sorted([m for m in mkts if m["key"] not in ("u45","u35","dc_1x","dc_x2","o15")], key=lambda x: x["pct"], reverse=True)[:3]
    st = [f"H: {s}" for s in hs.get("streaks",[])[:2]] + [f"A: {s}" for s in as_.get("streaks",[])[:2]]
    return {"expected_goals":{"home":round(lh,2),"away":round(la,2)},"home_profile":hs,"away_profile":as_,"streaks":st,"top_picks":top,"markets":mkts}
