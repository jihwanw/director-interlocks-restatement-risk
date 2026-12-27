#!/usr/bin/env python3
"""
rebuild_q2_proxy_dates.py — Module Q2 (2026-12-25): proxy-statement board start years for every destination appointment that dates a tie.
Pre-specified in 20_IREF_2026-12-20/reviews/ten_round/PREREG_Q2_formation_date_rebuild_2026-12-25.md (sha256 b8b1610f...) before the first run.
  --stage fetch    : for each destination firm, list its DEF 14A filings (SEC EDGAR submissions JSON), read the first proxy filed 90-548 days after
                     each appointment (pass 1) and, if the director is not parsed, the next proxy up to 1,095 days after (pass 2); parse with the
                     Q1 Deviation 1 rule. Resumable; writes data/q2_proxy_parse.jsonl (one line per appointment, one 'done' line per firm).
                     Documents are not stored; only the parse and a 400-character snippet.
Run from the repository root: python code/rebuild_q2_proxy_dates.py --stage fetch
"""
import argparse, json, os, re, sys, time, html, gzip, threading
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np, pandas as pd

t0 = time.time()
def log(m): print(f"[{time.time()-t0:7.0f}s] {m}"); sys.stdout.flush()
ap = argparse.ArgumentParser(); ap.add_argument("--suffix", default="_art"); ap.add_argument("--data", default="data"); ap.add_argument("--out", default="results_rebuild")
ap.add_argument("--stage", required=True, choices=["fetch"]); ap.add_argument("--workers", type=int, default=4); ap.add_argument("--limit-firms", type=int, default=0)
A = ap.parse_args(); D = A.data; SFX = A.suffix
def norm_cik(s): return pd.Series(s).astype(str).str.replace(r"\.0$", "", regex=True).str.lstrip("0")

pb = pd.read_csv(f"{D}/pair_base_k{SFX}.csv", parse_dates=["birth"], dtype={"src": str, "dst": str}, usecols=["director", "src", "dst", "birth", "by", "src_is_origin"])
pb["dst"] = norm_cik(pb["dst"])
eq = pb[(pb.src_is_origin.astype(str) == "True") & (pb.by <= 2022)]
apps = eq[["director", "dst", "birth"]].drop_duplicates().reset_index(drop=True)
assert len(apps) == 22041, len(apps)
log(f"appointments {len(apps):,}; destination firms {apps.dst.nunique():,}")

UA = {"User-Agent": "Jihwan Woo jihwan.woo@gmail.com", "Accept-Encoding": "gzip"}
_lock = threading.Lock(); _last = [0.0]; RATE = 0.125            # at most 8 requests per second in total (SEC fair-access limit is 10)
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

SUBC = f"{D}/q2_def14a_lists"; os.makedirs(SUBC, exist_ok=True)
def def14a_list(cik):
    p = f"{SUBC}/{cik}.json"
    if os.path.exists(p): return json.load(open(p))
    out = []
    b = get(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json")
    if b is None: json.dump(out, open(p, "w")); return out
    j = json.loads(b)
    def add(r):
        for f, dt, acc, doc in zip(r["form"], r["filingDate"], r["accessionNumber"], r["primaryDocument"]):
            if f == "DEF 14A": out.append([dt, acc, doc])
    add(j["filings"]["recent"])
    for fx in j["filings"].get("files", []):
        b2 = get(f"https://data.sec.gov/submissions/{fx['name']}")
        if b2: add(json.loads(b2))
    out.sort(); json.dump(out, open(p, "w")); return out

def text_of(b):
    s = b.decode("utf-8", errors="ignore"); s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s)
    t = html.unescape(re.sub(r"<[^>]+>", " ", s)); return re.sub(r"\s+", " ", t)
# ---- parser: copied verbatim from rebuild_q_feed_dating.py (Q1 Deviation 1)
PAT = [(re.compile(r"director\s+since\s*:?\s*(?:[A-Za-z]+\s+)?((?:19|20)\d\d)", re.I), "since"),
       (re.compile(r"(?:has\s+)?(?:served|been)\s+(?:as\s+)?a\s+(?:member\s+of\s+(?:the|our)\s+board|director)(?:\s+of\s+(?:the\s+)?(?:company|corporation|[A-Z][\w&.,]*))?\s+since\s+(?:[A-Za-z]+\s+(?:\d{1,2},\s+)?)?((?:19|20)\d\d)", re.I), "since"),
       (re.compile(r"years\s+of\s+service\s*:?\s*(\d{1,2})\b", re.I), "service")]
ROLE = re.compile(r"(lead|chair|chairman|presiding|lead independent)\W*\s*$", re.I)
def parse(t, first, lastn, proxy_year):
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
        return {"kind": kind, "value": val, "start_year": start, "snippet": t[mm.start(): mm.end() + min(len(win), en_ + 60)][:400]}
    return None
def classify(p, fy):
    if p is None: return "unknown"
    tol = 1 if p["kind"] == "since" else 2
    sy = p["start_year"]
    return "earlier" if sy <= fy - tol else ("later" if sy >= fy + 2 else "confirmed")

OUTJ = f"{D}/q2_proxy_parse.jsonl"
done = set()
if os.path.exists(OUTJ):
    for line in open(OUTJ):
        r = json.loads(line)
        if r.get("firm_done"): done.add(r["firm_done"])
log(f"firms already done: {len(done):,}")
wlock = threading.Lock()
def emit(rows):
    with wlock:
        with open(OUTJ, "a") as f:
            for r in rows: f.write(json.dumps(r, default=str) + "\n")

def do_firm(cik, g):
    lst = def14a_list(cik)
    docs = {}
    def doc_text(acc, doc):
        k = (acc, doc)
        if k not in docs:
            b = get(f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc.replace('-', '')}/{doc}") if doc else None
            docs[k] = text_of(b) if b else None
        return docs[k]
    rows = []
    for director, birth in zip(g.director, g.birth):
        parts = director.split("|"); first, lastn = parts[0], parts[1]
        r = {"director": director, "dst": cik, "birth": str(birth.date()), "formation_year": int(birth.year), "status": "unknown", "pass": None}
        cand = [x for x in lst if birth + pd.Timedelta(days=90) <= pd.Timestamp(x[0]) <= birth + pd.Timedelta(days=1095)]
        if not cand: r["reason"] = "no_proxy"; rows.append(r); continue
        tried = 0
        p1 = [x for x in cand if pd.Timestamp(x[0]) <= birth + pd.Timedelta(days=548)][:1]
        rest_ = [x for x in cand if x not in p1][:1]
        seq = [(1, x) for x in p1] + [(2, x) for x in rest_]
        for pas, (dt, acc, doc) in seq:
            t = doc_text(acc, doc); tried += 1
            if t is None: continue
            p = parse(t, first, lastn, int(dt[:4]))
            if p is not None:
                r.update(p); r.update({"proxy_date": dt, "accession": acc, "pass": pas, "status": classify(p, birth.year)}); break
        if r["status"] == "unknown": r["reason"] = "not_parsed" if tried else "fetch_failed"
        rows.append(r)
    rows.append({"firm_done": cik})
    emit(rows); docs.clear()
    return cik

firms = [(c, g) for c, g in apps.groupby("dst") if c not in done]
if A.limit_firms: firms = firms[:A.limit_firms]
log(f"firms to process: {len(firms):,}")
n = 0
with ThreadPoolExecutor(max_workers=A.workers) as ex:
    futs = [ex.submit(do_firm, c, g) for c, g in firms]
    for fu in as_completed(futs):
        try: fu.result()
        except Exception as e: log(f"firm failed: {e}")
        n += 1
        if n % 200 == 0: log(f"  firms done {n:,}/{len(firms):,}")
log("fetch finished")
