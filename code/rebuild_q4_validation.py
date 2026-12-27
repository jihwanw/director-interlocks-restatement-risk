#!/usr/bin/env python3
"""
rebuild_q4_validation.py — Module Q4 (2026-12-26): automated validation of the 1,803 proxy-year discrepancy flags of module Q2, pre-specified in
20_IREF_2026-12-20/reviews/ten_round/PREREG_Q4_flag_validation_2026-12-26.md (sha256 c3d0df7f…) before the first run.
  --stage sample : draw the 500 control appointments (status confirmed; numpy seed 20261227) and write data/q4_units.csv
  --stage a      : name of the director in a DEF 14A filed before the feed date (deterministic string rule; SEC EDGAR)
  --stage b      : the feed's own record (title of the appointment event; earlier events for the same name at the same firm)
  --stage c      : second reading of the stored Q2 context windows by a model of another provider (us.openai.gpt-6.2-astra; Bedrock Converse, Deviation 1 of PREREG_Q4, after Mantle did not accept the id)
  --stage report : results_rebuild/Q4_flag_validation{suffix}.json
EDGAR client and text conversion copied verbatim from rebuild_q2_proxy_dates.py (lines 30-71); prompt and quote check from rebuild_q2_llm.py.
Run from the repository root.
"""
import argparse, gzip, html, json, os, re, sys, threading, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
t0 = time.time()
def log(m): print(f"[{time.time()-t0:7.0f}s] {m}"); sys.stdout.flush()
ap = argparse.ArgumentParser(); ap.add_argument("--suffix", default="_art"); ap.add_argument("--data", default="data"); ap.add_argument("--out", default="results_rebuild")
ap.add_argument("--stage", required=True, choices=["sample", "a", "b", "c", "report"]); ap.add_argument("--workers", type=int, default=4)
A = ap.parse_args(); D = A.data
UNITS = f"{D}/q4_units.csv"

def split_key(k):
    d, dst, birth = k.split("#"); p = d.split("|"); return p[0], p[1], dst, birth

# ------------------------------------------------------------------------------------------------ sample
if A.stage == "sample":
    st = pd.read_csv(f"{D}/q2_status_llm.csv", dtype=str)
    ans = {}
    for l in open(f"{D}/q2_llm_answers.jsonl"):
        j = json.loads(l); ans[j["key"]] = j
    fl = st[st.status == "earlier"].copy(); fl["group"] = "flagged"
    rng = np.random.default_rng(20261227)
    conf = st[st.status == "confirmed"].reset_index(drop=True)
    ctl = conf.iloc[np.sort(rng.choice(len(conf), size=500, replace=False))].copy(); ctl["group"] = "control"
    U = pd.concat([fl, ctl], ignore_index=True)
    U["start_year"] = [ans.get(k, {}).get("llm_start_year") for k in U.key]
    U["proxy_date"] = [ans.get(k, {}).get("proxy_date") for k in U.key]
    assert (U.group == "flagged").sum() == 1803 and U.loc[U.group == "flagged", "start_year"].notna().all()
    U.to_csv(UNITS, index=False); log(f"wrote {UNITS}: {U.group.value_counts().to_dict()}"); sys.exit(0)
U = pd.read_csv(UNITS, dtype={"key": str})

# ------------------------------------------------------------------------------------------------ A: name in an earlier proxy statement
UA = {"User-Agent": "Jihwan Woo jihwan.woo@gmail.com", "Accept-Encoding": "gzip"}
_lock = threading.Lock(); _last = [0.0]; RATE = 0.125
def get(url, tries=3):
    for k in range(tries):
        with _lock:
            w = RATE - (time.time() - _last[0])
            if w > 0: time.sleep(w)
            _last[0] = time.time()
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=90) as r:
                b = r.read(); return gzip.decompress(b) if r.headers.get("Content-Encoding") == "gzip" else b
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(2 + 3 * k)
        except Exception:
            time.sleep(2 + 3 * k)
    return None
def text_of(b):
    s = b.decode("utf-8", errors="ignore"); s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s)
    t = html.unescape(re.sub(r"<[^>]+>", " ", s)); return re.sub(r"\s+", " ", t)
def present(t, first, last):
    """pre-specified rule: last name present and the first name (or initial + period/space) within 40 characters before it, case-insensitive"""
    fpat = re.compile((rf"\b{re.escape(first)}[.\s]" if len(first) == 1 else rf"\b{re.escape(first)}\b"), re.I)
    for m in re.finditer(rf"\b{re.escape(last)}\b", t, re.I):
        pre = t[max(0, m.start() - 40): m.start()]
        if fpat.search(pre): return t[max(0, m.start() - 120): m.end() + 120]
    return None
if A.stage == "a":
    OUTA = f"{D}/q4_a_rows.jsonl"; done = set()
    if os.path.exists(OUTA):
        for l in open(OUTA): done.add(json.loads(l)["key"])
    wl = threading.Lock()
    def work(r):
        first, last, dst, birth = split_key(r.key); bd = pd.Timestamp(birth)
        lo = pd.Timestamp(f"{int(r.start_year)}-01-01") if r.group == "flagged" else pd.Timestamp(f"{bd.year - 1}-01-01")
        lst = json.load(open(f"{D}/q2_def14a_lists/{dst}.json")) if os.path.exists(f"{D}/q2_def14a_lists/{dst}.json") else []
        win = [(dt, acc, doc) for dt, acc, doc in lst if lo <= pd.Timestamp(dt) <= bd - pd.Timedelta(days=1)]
        docs = []; hit = None
        for dt, acc, doc in win:
            if not doc: docs.append({"date": dt, "text": False}); continue
            b = get(f"https://www.sec.gov/Archives/edgar/data/{int(dst)}/{acc.replace('-', '')}/{doc}")
            t = text_of(b) if b else ""
            docs.append({"date": dt, "text": bool(t.strip())})
            if t.strip():
                h = present(t, first, last)
                if h and hit is None: hit = {"date": dt, "context": h[:300]}
        if hit: cls = "supported"
        elif any(d["text"] for d in docs): cls = "contradicted"
        else: cls = "undetermined"
        row = {"key": r.key, "group": r.group, "window": [str(lo.date()), str((bd - pd.Timedelta(days=1)).date())], "n_window_docs": len(win), "docs": docs, "class": cls, "hit": hit}
        with wl:
            with open(OUTA, "a") as fh: fh.write(json.dumps(row) + "\n")
    todo = [r for r in U.itertuples() if r.key not in done]
    log(f"stage a: {len(todo):,} units to check")
    with ThreadPoolExecutor(A.workers) as ex:
        for i, _ in enumerate(ex.map(work, todo), 1):
            if i % 200 == 0: log(f"  {i:,}/{len(todo):,}")
    log("stage a done"); sys.exit(0)

# ------------------------------------------------------------------------------------------------ B: the feed's own record
if A.stage == "b":
    f = pd.read_csv(f"{D}/directors_officers_wrds_2026-10-13.csv.gz", usecols=["company_fkey", "first_name", "last_name", "eff_date", "action", "is_chair", "title_standard"], dtype=str, low_memory=False)
    f["cik"] = f.company_fkey.astype(str).str.replace(r"\.0$", "", regex=True).str.lstrip("0")
    f["fn"] = f.first_name.fillna("").str.lower().str.strip(); f["ln"] = f.last_name.fillna("").str.lower().str.strip()
    f["d"] = pd.to_datetime(f.eff_date, errors="coerce")
    G = {k: g for k, g in f.groupby(["cik", "ln"])}
    rows = []
    for r in U.itertuples():
        first, last, dst, birth = split_key(r.key); bd = pd.Timestamp(birth)
        g = G.get((dst, last.lower()))
        if g is None: rows.append({"key": r.key, "group": r.group, "found_event": 0, "role_title": 0, "earlier_event": 0}); continue
        g = g[g.fn.str.startswith(first.lower())] if len(first) == 1 else g[g.fn == first.lower()]
        ev = g[(g.d - bd).abs() <= pd.Timedelta(days=0)]
        title = " ".join(ev.title_standard.fillna("").str.lower()); chair = (ev.is_chair.fillna("0").astype(str).isin(["1", "1.0", "True", "Y"])).any()
        role = int(bool(chair) or "chair" in title or "lead" in title)
        earlier = int((g.d <= bd - pd.Timedelta(days=30)).any())
        rows.append({"key": r.key, "group": r.group, "found_event": int(len(ev) > 0), "role_title": role, "earlier_event": earlier})
    pd.DataFrame(rows).to_csv(f"{D}/q4_b_rows.csv", index=False); log(f"stage b: wrote {len(rows):,} rows"); sys.exit(0)

# ------------------------------------------------------------------------------------------------ C: second reader of another provider
if A.stage == "c":
    import boto3
    from botocore.config import Config
    MODEL = "us.openai.gpt-6.2-astra"   # Deviation 1 of PREREG_Q4: Converse route (Mantle did not accept the id)
    SYS = ("You read excerpts of a US company's proxy statement. Answer only from the excerpts. Return a JSON object and nothing else: "
           "{\"start_year\": <integer or null>, \"quote\": \"<verbatim words from the excerpts, at most 40 words>\"}. "
           "start_year is the year in which the NAMED PERSON's current, continuous service as a director of THE NAMED COMPANY (the company that filed this proxy) began; if the excerpts say the person left the board and later returned, use the year of return. "
           "as the excerpts state it (for example 'Director since 2015', 'has served as a director since May 2015', 'Years of service: 3' in a proxy "
           "filed in 2018 gives 2015). Use null if the excerpts do not state it for this person and this company. Do not use years that belong to another "
           "person, to another company's board, to a committee, chair, lead-director or officer role, or to the person's employment.")   # verbatim from rebuild_q2_llm.py
    CTX = {}
    for l in open(f"{D}/q2_llm_contexts.jsonl"):
        c = json.loads(l); CTX[c["key"]] = c
    CL = {"c": boto3.client("bedrock-runtime", region_name="us-east-1", config=Config(read_timeout=600, retries={"max_attempts": 2})), "ts": time.time()}
    cl_lock = threading.Lock()
    def client():
        with cl_lock:
            if time.time() - CL["ts"] > 900: CL["c"] = boto3.client("bedrock-runtime", region_name="us-east-1", config=Config(read_timeout=600, retries={"max_attempts": 2})); CL["ts"] = time.time()
            return CL["c"]
    region = "us-east-1"
    def name_of(d): return " ".join(x.capitalize() for x in d.split("|")[0].split()) + " " + d.split("|")[1].title()
    OUTC = f"{D}/q4_c_answers.jsonl"; done = set()
    if os.path.exists(OUTC):
        for l in open(OUTC): done.add(json.loads(l)["key"])
    wl = threading.Lock()
    def work(r):
        c = CTX.get(r.key)
        if not c or not c["windows"]: row = {"key": r.key, "group": r.group, "start_year": None, "quote": None, "quote_verified": False, "note": "no context"}
        else:
            user = (f"Named person: {name_of(c['director'])}\nNamed company: the registrant with SEC CIK {c['dst']} that filed this proxy statement on {c['proxy_date']}\n\n"
                    + "\n\n---\n\n".join(f"Excerpt {i+1}:\n{w}" for i, w in enumerate(c["windows"])))
            txt, j = "", {}
            for k in range(4):
                try:
                    rr = client().converse(modelId=MODEL, system=[{"text": SYS}], messages=[{"role": "user", "content": [{"text": user}]}], inferenceConfig={"maxTokens": 2000})
                    txt = "".join(b.get("text", "") for b in rr["output"]["message"]["content"] if "text" in b)
                    m = re.search(r"\{.*\}", txt, re.S); j = json.loads(m.group(0)) if m else {}; break
                except Exception as e:
                    txt = f"ERROR {e}"; time.sleep(5 * (k + 1))
            if txt.startswith("ERROR"): return   # not recorded; a rerun picks it up
            sy, q = j.get("start_year"), j.get("quote") or ""
            full = " ".join(c["windows"]); parts = [p_.strip() for p_ in re.split(r"\.\.\.|…", q) if p_.strip()]
            ok = bool(sy) and bool(parts) and all(p_ in full for p_ in parts) and str(sy) in q
            row = {"key": r.key, "group": r.group, "start_year": sy if ok else None, "quote": q, "quote_verified": ok}
        with wl:
            with open(OUTC, "a") as fh: fh.write(json.dumps(row) + "\n")
    todo = [r for r in U.itertuples() if r.key not in done]
    log(f"stage c: {len(todo):,} units; model {MODEL} in {region}")
    with ThreadPoolExecutor(A.workers) as ex:
        for i, _ in enumerate(ex.map(work, todo), 1):
            if i % 200 == 0: log(f"  {i:,}/{len(todo):,}")
    log("stage c done"); sys.exit(0)

# ------------------------------------------------------------------------------------------------ report
def wilson(k, n, z=1.96):
    if n == 0: return [None, None]
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return [round(c - h, 4), round(c + h, 4)]
OUT = {"generated": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), "prereg": "reviews/ten_round/PREREG_Q4_flag_validation_2026-12-26.md (sha256 c3d0df7f…)", "units": U.group.value_counts().to_dict()}
if os.path.exists(f"{D}/q4_a_rows.jsonl"):
    Ar = pd.DataFrame([json.loads(l) for l in open(f"{D}/q4_a_rows.jsonl")]).drop_duplicates("key")
    res = {}
    for g in ("flagged", "control"):
        s = Ar[Ar.group == g]; n_s, n_c, n_u = int((s["class"] == "supported").sum()), int((s["class"] == "contradicted").sum()), int((s["class"] == "undetermined").sum())
        res[g] = {"n": int(len(s)), "supported": n_s, "contradicted": n_c, "undetermined": n_u, "determined_share": round((n_s + n_c) / len(s), 4) if len(s) else None,
                  "supported_share_of_determined": round(n_s / (n_s + n_c), 4) if n_s + n_c else None, "wilson95": wilson(n_s, n_s + n_c)}
    OUT["A_earlier_proxy"] = res
if os.path.exists(f"{D}/q4_b_rows.csv"):
    Br = pd.read_csv(f"{D}/q4_b_rows.csv"); res = {}
    for v in ("found_event", "role_title", "earlier_event"):
        a_, c_ = Br[Br.group == "flagged"][v], Br[Br.group == "control"][v]
        se = float(np.sqrt(a_.mean() * (1 - a_.mean()) / len(a_) + c_.mean() * (1 - c_.mean()) / len(c_)))
        res[v] = {"flagged": round(float(a_.mean()), 4), "control": round(float(c_.mean()), 4), "difference": round(float(a_.mean() - c_.mean()), 4), "se": round(se, 4)}
    OUT["B_feed_record"] = res
if os.path.exists(f"{D}/q4_c_answers.jsonl"):
    Cr = pd.DataFrame([json.loads(l) for l in open(f"{D}/q4_c_answers.jsonl")]).drop_duplicates("key").merge(U[["key"]], on="key")
    Cr["feed_year"] = [int(k.split("#")[2][:4]) for k in Cr.key]
    Cr["c_earlier"] = [int(sy is not None and not pd.isna(sy) and int(sy) <= fy - 1) for sy, fy in zip(Cr.start_year, Cr.feed_year)]
    Cr["q2_earlier"] = (Cr.group == "flagged").astype(int)
    a1 = Cr[Cr.group == "flagged"]; c1 = Cr[Cr.group == "control"]
    po = float((Cr.c_earlier == Cr.q2_earlier).mean()); pe = float(Cr.c_earlier.mean() * Cr.q2_earlier.mean() + (1 - Cr.c_earlier.mean()) * (1 - Cr.q2_earlier.mean()))
    OUT["C_second_reader"] = {"model": "us.openai.gpt-6.2-astra", "n_flagged": int(len(a1)), "n_control": int(len(c1)), "flagged_also_earlier": round(float(a1.c_earlier.mean()), 4), "flagged_wilson95": wilson(int(a1.c_earlier.sum()), len(a1)),
                              "flagged_no_verified_year": round(float(a1.start_year.isna().mean()), 4), "control_earlier": round(float(c1.c_earlier.mean()), 4), "kappa": round((po - pe) / (1 - pe), 4) if pe < 1 else None}
if "A_earlier_proxy" in OUT:
    a = OUT["A_earlier_proxy"]
    OUT["preregistration_check"] = {"items": {"A_flagged_determined_share_in_[0.40,0.85]": a["flagged"]["determined_share"] is not None and 0.40 <= a["flagged"]["determined_share"] <= 0.85,
                                              "A_precision_in_[0.75,0.97]": a["flagged"]["supported_share_of_determined"] is not None and 0.75 <= a["flagged"]["supported_share_of_determined"] <= 0.97,
                                              "A_control_fp_in_[0.01,0.10]": a["control"]["supported_share_of_determined"] is not None and 0.01 <= a["control"]["supported_share_of_determined"] <= 0.10,
                                              "BUG_A_precision_ge_0.30_and_control_fp_le_0.40": (a["flagged"]["supported_share_of_determined"] or 0) >= 0.30 and (a["control"]["supported_share_of_determined"] or 0) <= 0.40}}
    if "B_feed_record" in OUT:
        b = OUT["B_feed_record"]; OUT["preregistration_check"]["items"].update({"B_role_title_flagged_minus_control_ge_0.03": b["role_title"]["difference"] >= 0.03, "B_earlier_event_higher_for_flagged": b["earlier_event"]["difference"] > 0})
    if "C_second_reader" in OUT:
        c = OUT["C_second_reader"]; OUT["preregistration_check"]["items"].update({"C_agreement_in_[0.75,0.97]": 0.75 <= c["flagged_also_earlier"] <= 0.97, "C_control_earlier_lt_0.08": c["control_earlier"] < 0.08, "C_kappa_in_[0.6,0.95]": c["kappa"] is not None and 0.6 <= c["kappa"] <= 0.95})
    it = OUT["preregistration_check"]["items"]; OUT["preregistration_check"].update({"passed": int(sum(it.values())), "total": len(it)})
json.dump(OUT, open(f"{A.out}/Q4_flag_validation{A.suffix}.json", "w"), indent=1, default=float)
log(json.dumps(OUT, default=float)[:3000])
