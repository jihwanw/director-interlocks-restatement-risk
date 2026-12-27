#!/usr/bin/env python3
"""
rebuild_q_feed_dating.py — Module Q1 (2026-12-25): how often does the director feed misdate the formation of a tie?
Pre-specified in 20_IREF_2026-12-20/reviews/ten_round/PREREG_Q1_feed_dating_2026-12-25.md (sha256 b1142b8e...) before the first run.
  --stage local : Q1a (feed-internal flag on all 34,211 appointment-direction pairs) and Q1c (headline change without flagged pairs).
  --stage edgar : Q1b (random sample of 200 pairs formed 2008-2022 against the destination's next DEF 14A on SEC EDGAR); cached downloads.
Run from the repository root: python code/rebuild_q_feed_dating.py --stage local|edgar. Output: results_rebuild/Q_feed_dating{suffix}.json (merged by stage).
"""
import argparse, json, os, re, sys, time, html, gzip
import urllib.request
import numpy as np, pandas as pd

t0 = time.time()
def log(m): print(f"[{time.time()-t0:6.0f}s] {m}"); sys.stdout.flush()
ap = argparse.ArgumentParser(); ap.add_argument("--suffix", default="_art"); ap.add_argument("--data", default="data"); ap.add_argument("--out", default="results_rebuild")
ap.add_argument("--stage", required=True, choices=["local", "edgar"]); ap.add_argument("--n-sample", type=int, default=200); ap.add_argument("--dev1", action="store_true")
A = ap.parse_args(); D = A.data; SFX = A.suffix
OUTF = f"{A.out}/Q_feed_dating{SFX}.json"
OUT = json.load(open(OUTF)) if os.path.exists(OUTF) else {}
OUT["prereg"] = "reviews/ten_round/PREREG_Q1_feed_dating_2026-12-25.md (sha256 b1142b8e...)"
def norm_cik(s): return pd.Series(s).astype(str).str.replace(r"\.0$", "", regex=True).str.lstrip("0")

pb = pd.read_csv(f"{D}/pair_base_k{SFX}.csv", parse_dates=["birth", "death"], dtype={"src": str, "dst": str})
pb["src"] = norm_cik(pb["src"]); pb["dst"] = norm_cik(pb["dst"])
eq = pb[(pb.src_is_origin.astype(str) == "True") & (pb.by <= 2022)].copy().reset_index(drop=True)
assert len(eq) == 34211, len(eq)
eq["name"] = eq["director"].str.split("|").str[:2].str.join("|")      # first|last; the conflict-aware key may append a middle-initial block tag

ev = pd.read_csv(f"{D}/directors_officers_wrds_2026-10-13.csv.gz", usecols=["company_fkey", "first_name", "last_name", "middle_name", "eff_date", "action", "is_bdmem_pers"], low_memory=False)
ev["eff_date"] = pd.to_datetime(ev["eff_date"], errors="coerce"); ev = ev.dropna(subset=["eff_date"])
ev = ev[ev.is_bdmem_pers == 1].copy()
ev["cik"] = norm_cik(ev.company_fkey); ev["name"] = ev.first_name.fillna("").str.strip().str.lower() + "|" + ev.last_name.fillna("").str.strip().str.lower()
PRESENCE = {"Re-elected", "Nominated"}
END = {"Resigned", "Retired", "Employment Ceased", "Dismissed", "Declined Re-election", "Not Re-elected", "Deceased", "Appointment Revoked/Not Accepted"}

if A.stage == "local":
    from scipy.stats import norm as _norm
    Z95 = _norm.ppf(0.95)
    log("Q1a feed-internal flag")
    evs = ev[ev.action.isin(PRESENCE | END)][["cik", "name", "eff_date", "action"]]
    m = eq[["dst", "name", "birth"]].reset_index().merge(evs, left_on=["dst", "name"], right_on=["cik", "name"], how="left")
    m = m[m.eff_date.notna() & (m.eff_date < m.birth)]
    flag = {}
    for i, g in m.groupby("index"):
        g = g.sort_values("eff_date"); last_presence = None
        for d_, a_ in zip(g.eff_date, g.action):
            if a_ in PRESENCE: last_presence = d_
            elif a_ in END and last_presence is not None and d_ >= last_presence: last_presence = None
        flag[i] = int(last_presence is not None)
    eq["q1a_flag"] = eq.index.map(flag).fillna(0).astype(int)
    share = float(eq.q1a_flag.mean())
    OUT["Q1a"] = {"n_pairs": int(len(eq)), "n_flagged": int(eq.q1a_flag.sum()), "share_flagged": round(share, 4),
                  "rule": "destination has a Re-elected or Nominated board-member event of the same first|last name before the recorded appointment, with no departure event in between",
                  "check_expected_[0.005,0.08]": bool(0.005 <= share <= 0.08), "BUG_share_le_0.30": bool(share <= 0.30)}
    log(f"Q1a flagged {eq.q1a_flag.sum():,} of {len(eq):,} ({share:.2%})")

    # ------------------------------------------------------------------ Q1c (estimators copied from rebuild_n_iref.py lines 23-55)
    def twoway_ols(y, X, g1, g2):
        X = np.asarray(X, float); y = np.asarray(y, float)
        XtX_inv = np.linalg.inv(X.T @ X); b = XtX_inv @ X.T @ y; e = y - X @ b
        def meat(groups):
            codes = pd.factorize(groups)[0]; sums = np.zeros((codes.max() + 1, X.shape[1])); np.add.at(sums, codes, X * e[:, None]); return sums.T @ sums
        g12 = pd.factorize(pd.Series(g1).astype(str) + "#" + pd.Series(g2).astype(str))[0]
        V = XtX_inv @ (meat(g1) + meat(g2) - meat(g12)) @ XtX_inv
        return b, np.sqrt(np.diag(V))
    def did(df, pre, post, exp="exposed", fe=False):
        st = pd.concat([df.assign(y=df[pre], post=0), df.assign(y=df[post], post=1)], ignore_index=True)
        cols = [np.ones(len(st)), st[exp].values, st["post"].values, (st[exp] * st["post"]).values]
        if fe:
            coh = pd.get_dummies(st["by"].astype(int), prefix="c", drop_first=True).astype(float).values
            X = np.column_stack([*cols, coh, coh * st["post"].values[:, None]])
        else:
            X = np.column_stack(cols)
        b, se = twoway_ols(st["y"].values, X, st["src"].values, st["dst"].values)
        return {"diff_in_gaps_pp": round(100 * b[3], 3), "se_pp": round(100 * se[3], 3), "upper95_one_sided_pp": round(100 * (b[3] + Z95 * se[3]), 3), "pre_gap_pp": round(100 * b[1], 3)}
    KJ = json.load(open(f"{A.out}/K_rebuild{SFX}.json"))["K1_pairs"]
    ka = did(eq, "pre_onset_3y", "out_onset_3y")["diff_in_gaps_pp"]; pub = KJ["equal_window_3y"]["did_onset"]["diff_in_gaps_pp"]
    OUT["Q1c_known_answer"] = {"recomputed": ka, "published": pub, "pass": bool(abs(ka - pub) <= 0.0015)}
    if not OUT["Q1c_known_answer"]["pass"]: sys.exit(f"known-answer control failed: {ka} vs {pub}")
    keep = eq[eq.q1a_flag == 0]
    Q1c = {}
    for samp, base in (("full", eq), ("formed_by_2019", eq[eq.by <= 2019])):
        kept = base[base.q1a_flag == 0]
        for ex in ("exposed", "exposed5y"):
            for fe in (False, True):
                k = f"{samp}__{ex}__{'fe' if fe else 'unadjusted'}"
                a_ = did(base, "pre_onset_3y", "out_onset_3y", ex, fe); b_ = did(kept, "pre_onset_3y", "out_onset_3y", ex, fe)
                Q1c[k] = {"all_pairs": a_, "without_flagged": b_, "n_all": int(len(base)), "n_kept": int(len(kept)),
                          "shift_change_pp": round(b_["diff_in_gaps_pp"] - a_["diff_in_gaps_pp"], 3), "shift_upper_pp": round(b_["upper95_one_sided_pp"] - a_["upper95_one_sided_pp"], 3)}
                log(f"Q1c {k}: {a_['diff_in_gaps_pp']:+.3f} -> {b_['diff_in_gaps_pp']:+.3f} (SE {b_['se_pp']:.3f})")
    OUT["Q1c"] = Q1c
    OUT["Q1c_checks"] = {"all_changes_within_0.5": bool(all(abs(v["shift_change_pp"]) <= 0.5 for v in Q1c.values())),
                         "all_upper_within_0.6": bool(all(abs(v["shift_upper_pp"]) <= 0.6 for v in Q1c.values())),
                         "BUG_no_change_moves_more_than_2": bool(all(abs(v["shift_change_pp"]) <= 2 for v in Q1c.values()))}
    eq[["pid", "dst", "name", "birth", "by", "q1a_flag"]].to_csv(f"{A.out}/Q_feed_dating_flags{SFX}.csv", index=False)

if A.stage == "edgar":
    UA = {"User-Agent": "Jihwan Woo jihwan.woo@gmail.com", "Accept-Encoding": "gzip"}
    CACHE = f"{D}/edgar_proxy_cache"; os.makedirs(CACHE, exist_ok=True)
    last = [0.0]
    def get(url, fn):
        p = f"{CACHE}/{fn}"
        if os.path.exists(p): return open(p, "rb").read()
        wait = 0.15 - (time.time() - last[0])
        if wait > 0: time.sleep(wait)
        req = urllib.request.Request(url, headers=UA)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                b = r.read(); b = gzip.decompress(b) if r.headers.get("Content-Encoding") == "gzip" else b
        except Exception as e:
            last[0] = time.time(); return None
        last[0] = time.time(); open(p, "wb").write(b); return b
    def filings(cik):
        out = []
        b = get(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json", f"sub_{cik}.json")
        if b is None: return out
        j = json.loads(b)
        def add(r):
            for f, dt, acc, doc in zip(r["form"], r["filingDate"], r["accessionNumber"], r["primaryDocument"]): out.append((f, dt, acc, doc))
        add(j["filings"]["recent"])
        for fx in j["filings"].get("files", []):
            b2 = get(f"https://data.sec.gov/submissions/{fx['name']}", f"sub_{fx['name']}")
            if b2: add(json.loads(b2))
        return out
    def text_of(b):
        s = b.decode("utf-8", errors="ignore"); s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s)
        t = html.unescape(re.sub(r"<[^>]+>", " ", s)); return re.sub(r"\s+", " ", t)
    PAT = [(re.compile(r"director\s+since\s*:?\s*(?:[A-Za-z]+\s+)?((?:19|20)\d\d)", re.I), "since"),
           (re.compile(r"(?:has\s+)?(?:served|been)\s+(?:as\s+)?a\s+(?:member\s+of\s+(?:the|our)\s+board|director)(?:\s+of\s+(?:the\s+)?(?:company|corporation|[A-Z][\w&.,]*))?\s+since\s+(?:[A-Za-z]+\s+(?:\d{1,2},\s+)?)?((?:19|20)\d\d)", re.I), "since"),
           (re.compile(r"years\s+of\s+service\s*:?\s*(\d{1,2})\b", re.I), "service")]
    ROLE = re.compile(r"(lead|chair|chairman|presiding|lead independent)\W*\s*$", re.I)
    def parse(t, first, lastn, proxy_year):
        # Deviation 1 (PREREG_Q1, 2026-12-25): match within 600 chars after the last name, last name within 250 chars before the match,
        # no other match in between, and role phrases ("lead independent director since") skipped
        fl = first.split()[0].lower() if first else ""
        for mm in re.finditer(re.escape(lastn), t, flags=re.I):
            ctx_name = t[max(0, mm.start() - 300): mm.end() + 300].lower()
            if fl and fl not in ctx_name: continue
            win = t[mm.end(): mm.end() + 600]
            hits = []
            for pat, kind in PAT:
                for g in pat.finditer(win):
                    pre = win[max(0, g.start() - 40): g.start()]
                    if ROLE.search(pre): continue
                    hits.append((g.start(), g.end(), kind, int(g.group(1))))
            if not hits: continue
            hits.sort()
            st_, en_, kind, val = hits[0]
            before = win[max(0, st_ - 250): st_]
            if st_ > 250 and lastn.lower() not in before.lower(): continue
            start = val if kind == "since" else proxy_year - val
            return {"kind": kind, "value": val, "start_year": start, "snippet": t[mm.start(): mm.end() + min(len(win), en_ + 60)]}
        return None
    rng = np.random.default_rng(20261225)
    pool = eq[(eq.by >= 2008) & (eq.by <= 2022)].drop_duplicates(["name", "dst", "birth"]).reset_index(drop=True)
    idx = rng.choice(len(pool), size=A.n_sample, replace=False)
    samp = pool.iloc[idx].copy()
    # known-answer control first: Ettinger at Ecolab
    cases = [("KNOWN", "jeffrey|ettinger", "31462", pd.Timestamp("2017-05-04"))] + [(r.pid, r.name, r.dst, r.birth) for r in samp.itertuples()]
    rows = []
    for k, (pid, name, dst, birth) in enumerate(cases):
        first, lastn = name.split("|")[0], name.split("|")[1]
        fl = [x for x in filings(dst) if x[0] == "DEF 14A" and birth + pd.Timedelta(days=90) <= pd.Timestamp(x[1]) <= birth + pd.Timedelta(days=548)]
        res = {"pid": pid, "name": name, "dst": dst, "birth": str(birth.date()), "formation_year": int(birth.year)}
        if not fl: res["status"] = "no_proxy"; rows.append(res); continue
        f, dt, acc, doc = sorted(fl, key=lambda x: x[1])[0]
        b = get(f"https://www.sec.gov/Archives/edgar/data/{int(dst)}/{acc.replace('-', '')}/{doc}", f"doc_{acc}_{doc.replace('/', '_')}")
        res.update({"proxy_date": dt, "accession": acc})
        if b is None: res["status"] = "fetch_failed"; rows.append(res); continue
        p = parse(text_of(b), first, lastn, int(dt[:4]))
        if p is None: res["status"] = "not_parsed"; rows.append(res); continue
        res.update(p); sy, fy = p["start_year"], birth.year
        tol = 1 if p["kind"] == "since" else 2
        res["status"] = "earlier" if sy <= fy - tol else ("later" if sy >= fy + 2 else "confirmed")
        rows.append(res)
        if k % 20 == 0: log(f"  {k}/{len(cases)} done")
    known = rows[0]; body = [r for r in rows[1:]]
    st = pd.Series([r["status"] for r in body]).value_counts().to_dict()
    parsed = [r for r in body if r["status"] in ("earlier", "later", "confirmed")]
    n_p = len(parsed); n_e = sum(r["status"] == "earlier" for r in parsed); n_l = sum(r["status"] == "later" for r in parsed)
    from statsmodels.stats.proportion import proportion_confint
    ci = proportion_confint(n_e, n_p, method="wilson") if n_p else (None, None)
    OUT["Q1b" + ("_dev1" if A.dev1 else "")] = {"n_sample": len(body), "status_counts": st, "n_parsed": n_p, "parse_rate": round(n_p / len(body), 4),
                  "n_earlier": n_e, "share_earlier": round(n_e / n_p, 4) if n_p else None, "share_earlier_wilson95": [round(ci[0], 4), round(ci[1], 4)] if n_p else None,
                  "n_later": n_l, "share_later": round(n_l / n_p, 4) if n_p else None,
                  "known_answer_ettinger_ecolab": known, "known_answer_pass": known.get("status") == "earlier",
                  "checks": {"parse_rate_in_[0.35,0.75]": bool(0.35 <= n_p / len(body) <= 0.75), "share_earlier_in_[0.02,0.15]": bool(n_p and 0.02 <= n_e / n_p <= 0.15),
                             "share_later_lt_0.05": bool(n_p and n_l / n_p < 0.05), "BUG_share_earlier_le_0.5": bool(n_p and n_e / n_p <= 0.5), "BUG_parse_rate_ge_0.15": bool(n_p / len(body) >= 0.15)},
                  "rows": rows}
    log(f"Q1b status {st}; parsed {n_p}; earlier {n_e}; later {n_l}; known {known.get('status')}")

OUT["generated_" + A.stage] = pd.Timestamp.now().strftime("%Y-%m-%d %H:%M")
json.dump(OUT, open(OUTF, "w"), indent=1, default=str)
log(f"wrote {OUTF}")
