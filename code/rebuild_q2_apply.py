#!/usr/bin/env python3
"""
rebuild_q2_apply.py — Module Q2, Deviation 1 (2026-12-25): turns the language-model reading into an appointment status, validates it against the
hand-labelled cases and writes data/q2_status_llm.csv (key, status) and the drop list data/q2_drop_appointments.csv. Results: results_rebuild/Q2_proxy_dates{suffix}.json
"""
import argparse, json, os, sys
import numpy as np, pandas as pd
from statsmodels.stats.proportion import proportion_confint
ap = argparse.ArgumentParser(); ap.add_argument("--suffix", default="_art"); ap.add_argument("--data", default="data"); ap.add_argument("--out", default="results_rebuild")
A = ap.parse_args(); D = A.data; SFX = A.suffix
OUTF = f"{A.out}/Q2_proxy_dates{SFX}.json"; OUT = json.load(open(OUTF))
rows = [json.loads(l) for l in open(f"{D}/q2_proxy_parse.jsonl")]
P = pd.DataFrame([r for r in rows if "status" in r]).drop_duplicates(["director", "dst", "birth"], keep="last")
P["key"] = P.director + "#" + P.dst + "#" + P.birth
ans = pd.DataFrame([json.loads(l) for l in open(f"{D}/q2_llm_answers.jsonl")]).drop_duplicates("key", keep="last")
ctx_keys = {json.loads(l)["key"]: json.loads(l)["set"] for l in open(f"{D}/q2_llm_contexts.jsonl")}
def llm_status(r):
    sy = r.llm_start_year
    if not r.quote_verified or sy is None or (isinstance(sy, float) and np.isnan(sy)): return "unknown"
    sy = int(sy); fy = int(r.formation_year)
    return "earlier" if sy <= fy - 1 else ("later" if sy >= fy + 2 else "confirmed")
ans["status_llm"] = [llm_status(r) for r in ans.itertuples()]
P = P.merge(ans[["key", "status_llm", "llm_start_year", "quote", "quote_verified"]], on="key", how="left")
P["set"] = P.key.map(ctx_keys)
P["status_llm"] = P.status_llm.fillna("unknown")

# ---- validation against hand labels
hand = {}
H2 = open(f"{A.out}/../reviews/ten_round/Q2_hand_reading_2026-12-25.md").read() if os.path.exists(f"{A.out}/../reviews/ten_round/Q2_hand_reading_2026-12-25.md") else None
sheet = json.load(open(OUTF))["Q2_hand_sheet"]
ok_names = "decker lieberman gordon rayne chisholm armacost hauswald demarines duberstein evans lorch crain goodrich gillis gildea kohlhepp ravich macleod".split()
for k in sheet["earlier_cases"]:
    ln = k.split("#")[0].split("|")[1]
    hand[k] = "earlier" if ln in ok_names else "misparse"
for k in sheet["confirmed_cases"]:
    ln = k.split("#")[0].split("|")[1]
    hand[k] = "misparse_confirmed" if ln in ("serota",) else "confirmed"       # steinberg: the director's own start equals the feed year (hand note)
q1 = json.load(open(f"{A.out}/Q_feed_dating{SFX}.json"))["Q1b_dev1_hand"]["rows"]
P["name"] = P.director.str.split("|").str[:2].str.join("|")
for r in q1:
    if r["status_hand"] == "earlier" or r["name"] == "peter|greenleaf":
        m = P[(P.name == r["name"]) & (P.dst == str(r["dst"])) & (P.birth == r["birth"])]
        if len(m) and m.key.iloc[0] not in hand: hand[m.key.iloc[0]] = r["status_hand"]
V = P[P.key.isin(hand)].copy(); V["hand"] = V.key.map(hand)
okset = V[V.hand.isin(["earlier", "confirmed"])]
agree = float((okset.status_llm == okset.hand).mean())
mis_as_earlier = int(((V.hand == "misparse") & (V.status_llm == "earlier")).sum())
OUT["Q2_llm_validation"] = {"n_hand_ok": int(len(okset)), "agreement_on_ok": round(agree, 4), "n_hand_misparse": int((V.hand == "misparse").sum()), "misparse_classified_earlier": mis_as_earlier,
                            "pass": bool(agree >= 0.90 and mis_as_earlier <= 2),
                            "disagreements": V[(V.hand.isin(["earlier", "confirmed"])) & (V.status_llm != V.hand)][["key", "hand", "status_llm", "llm_start_year", "quote"]].to_dict("records"),
                            "misparse_cases": V[V.hand == "misparse"][["key", "status_llm", "llm_start_year", "quote"]].astype(object).where(lambda d: d.notna(), None).to_dict("records")}   # 2026-12-31: missing year written as null, not NaN (gate 6 finite-JSON check)
def rate(sub):
    p = sub[sub.status_llm.isin(["earlier", "confirmed", "later"])]; e = int((p.status_llm == "earlier").sum()); n = len(p)
    lo, hi = proportion_confint(e, n, method="wilson") if n else (np.nan, np.nan)
    return {"n": int(len(sub)), "n_read": n, "n_earlier": e, "share_earlier": round(e / n, 4) if n else None, "wilson95": [round(lo, 4), round(hi, 4)] if n else None,
            "n_later": int((p.status_llm == "later").sum())}
OUT["Q2_llm_counts"] = {"status_llm": P.status_llm.value_counts().to_dict(),
                        "by_regex_set": {s: rate(P[P.set == s]) for s in ("earlier", "confirmed", "not_parsed_sample", "not_parsed_rest")},
                        "read_all": rate(P), "formed_2004_2007": rate(P[P.formation_year <= 2007]), "formed_2008_2014": rate(P[(P.formation_year >= 2008) & (P.formation_year <= 2014)]),
                        "formed_2015_2022": rate(P[P.formation_year >= 2015])}
P["regex_parsed"] = P.set.isin(["earlier", "confirmed"]).astype(int)
P[["key", "status_llm", "regex_parsed"]].rename(columns={"status_llm": "status"}).to_csv(f"{D}/q2_status_llm.csv", index=False)
P.loc[P.status_llm == "earlier", ["director", "dst", "birth"]].to_csv(f"{D}/q2_drop_appointments.csv", index=False)
json.dump(OUT, open(OUTF, "w"), indent=1, default=str)
print(json.dumps({"validation": {k: OUT["Q2_llm_validation"][k] for k in ("n_hand_ok", "agreement_on_ok", "n_hand_misparse", "misparse_classified_earlier", "pass")}, "counts": OUT["Q2_llm_counts"]}, indent=1, default=str))
