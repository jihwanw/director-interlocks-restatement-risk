#!/usr/bin/env python3
"""
rebuild_q2_llm.py — Module Q2, Deviation 1 (2026-12-25): second reader of the proxy statements.
PREREG_Q2_formation_date_rebuild_2026-12-25.md, Deviation 1 (sha256 of the memo recorded in the session log).
  --stage contexts : re-download the proxy used by the regex parser for every appointment it classified earlier or confirmed, plus a random 1,000 of
                     the not-parsed appointments with a proxy (seed 20261227; their pass-1 proxy), and store context windows around the director's name.
  --stage classify : one Bedrock Converse call per appointment (us.anthropic.claude-fable-5-2): the year the named director first joined the named
                     company's board according to the text, with a verbatim supporting quote. Resumable.
Outputs: data/q2_llm_contexts.jsonl, data/q2_llm_answers.jsonl
"""
import argparse, json, os, re, sys, time, html, gzip, threading, random
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
import pandas as pd
t0 = time.time()
def log(m): print(f"[{time.time()-t0:7.0f}s] {m}"); sys.stdout.flush()
ap = argparse.ArgumentParser(); ap.add_argument("--data", default="data"); ap.add_argument("--stage", required=True, choices=["contexts", "classify"])
ap.add_argument("--workers", type=int, default=4); ap.add_argument("--model", default="us.anthropic.claude-fable-5-2"); ap.add_argument("--limit", type=int, default=0); ap.add_argument("--all-not-parsed", action="store_true")
A = ap.parse_args(); D = A.data

rows = [json.loads(l) for l in open(f"{D}/q2_proxy_parse.jsonl")]
P = pd.DataFrame([r for r in rows if "status" in r]).drop_duplicates(["director", "dst", "birth"], keep="last")
CTX = f"{D}/q2_llm_contexts.jsonl"; ANS = f"{D}/q2_llm_answers.jsonl"

if A.stage == "contexts":
    UA = {"User-Agent": "Jihwan Woo jihwan.woo@gmail.com", "Accept-Encoding": "gzip"}
    _lock = threading.Lock(); _last = [0.0]
    def get(url, tries=3):
        for k in range(tries):
            with _lock:
                w = 0.125 - (time.time() - _last[0])
                if w > 0: time.sleep(w)
                _last[0] = time.time()
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
                    b = r.read(); return gzip.decompress(b) if r.headers.get("Content-Encoding") == "gzip" else b
            except urllib.error.HTTPError as e:
                if e.code == 404: return None
                time.sleep(2 + 3 * k)
            except Exception: time.sleep(2 + 3 * k)
        return None
    def text_of(b):
        s = b.decode("utf-8", errors="ignore"); s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s)
        t = html.unescape(re.sub(r"<[^>]+>", " ", s)); return re.sub(r"\s+", " ", t)
    sel = P[P.status.isin(["earlier", "confirmed"])].copy(); sel["set"] = sel.status
    np_ = P[(P.status == "unknown") & (P.get("reason") == "not_parsed")]
    random.seed(20261227); pick = random.sample(list(np_.index), min(1000, len(np_)))
    sub = np_.loc[pick].copy(); sub["set"] = "not_parsed_sample"
    if A.all_not_parsed:   # Extension 1 (PREREG_Q2): every remaining not-parsed appointment with a proxy
        rest_ = np_.drop(index=pick).copy(); rest_["set"] = "not_parsed_rest"; sub = pd.concat([sub, rest_])
    # proxies for not-parsed: pass-1 proxy from the cached DEF 14A list
    def first_proxy(cik, birth):
        lst = json.load(open(f"{D}/q2_def14a_lists/{cik}.json")); b = pd.Timestamp(birth)
        c = [x for x in lst if b + pd.Timedelta(days=90) <= pd.Timestamp(x[0]) <= b + pd.Timedelta(days=548)] or [x for x in lst if b + pd.Timedelta(days=90) <= pd.Timestamp(x[0]) <= b + pd.Timedelta(days=1095)]
        return c[0] if c else None
    sub["proxy_date"], sub["accession"], sub["doc"] = None, None, None
    for i, r in sub.iterrows():
        fp = first_proxy(r.dst, r.birth)
        if fp: sub.at[i, "proxy_date"], sub.at[i, "accession"], sub.at[i, "doc"] = fp
    lists = {}
    def doc_for(cik, acc):
        if cik not in lists: lists[cik] = {a: d for _, a, d in json.load(open(f"{D}/q2_def14a_lists/{cik}.json"))}
        return lists[cik].get(acc)
    sel["doc"] = [doc_for(c, a) for c, a in zip(sel.dst, sel.accession)]
    todo = pd.concat([sel, sub[sub.accession.notna()]], ignore_index=True)
    done = set()
    if os.path.exists(CTX):
        for l in open(CTX): r = json.loads(l); done.add(r["key"])
    todo["key"] = todo.director + "#" + todo.dst + "#" + todo.birth
    todo = todo[~todo.key.isin(done)]
    log(f"contexts to build: {len(todo):,} (sets: {todo.set.value_counts().to_dict()})")
    wl = threading.Lock()
    def work(grp):
        (cik, acc), g = grp
        doc = g.doc.iloc[0]; b = get(f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc.replace('-', '')}/{doc}") if doc else None
        t = text_of(b) if b else ""
        out = []
        for r in g.itertuples():
            first, lastn = r.director.split("|")[0], r.director.split("|")[1]
            fl = first.split()[0].lower() if first else ""
            # Deviation 2 (PREREG_Q2): a window around the regex match, plus up to four name windows whose next 600 characters mention since/director/service
            wins = []
            snip = getattr(r, "snippet", None)
            if isinstance(snip, str) and len(snip) > 60:
                pos = t.find(snip[:120])
                if pos >= 0: wins.append((max(0, pos - 1500), min(len(t), pos + 1500)))
            k_ = 0
            for mm in re.finditer(re.escape(lastn), t, flags=re.I):
                if fl and fl not in t[max(0, mm.start() - 300): mm.end() + 300].lower(): continue
                if not re.search(r"since|director|service", t[mm.end(): mm.end() + 600], re.I): continue
                wins.append((max(0, mm.start() - 1200), min(len(t), mm.end() + 2800))); k_ += 1
                if k_ == 4: break
            wins.sort(); merged = []
            for a_, b_ in wins:
                if merged and a_ <= merged[-1][1]: merged[-1] = (merged[-1][0], max(merged[-1][1], b_))
                else: merged.append((a_, b_))
            wins = merged[:5]
            out.append({"key": r.key, "set": r.set, "director": r.director, "dst": r.dst, "birth": r.birth, "formation_year": int(r.formation_year), "proxy_date": r.proxy_date, "accession": acc,
                        "regex_status": r.status, "regex_start_year": None if pd.isna(getattr(r, "start_year", None)) else getattr(r, "start_year", None), "windows": [t[a:b_] for a, b_ in wins], "doc_ok": bool(t)})
        with wl:
            with open(CTX, "a") as f:
                for o in out: f.write(json.dumps(o, default=str) + "\n")
        return len(out)
    groups = list(todo.groupby(["dst", "accession"])); n = 0
    with ThreadPoolExecutor(max_workers=A.workers) as ex:
        for fu in as_completed([ex.submit(work, g) for g in groups]):
            try: fu.result()
            except Exception as e: log(f"failed: {e}")
            n += 1
            if n % 500 == 0: log(f"  docs {n:,}/{len(groups):,}")
    log("contexts finished")

if A.stage == "classify":
    import boto3
    from botocore.config import Config
    CL = {"c": boto3.client("bedrock-runtime", region_name="us-east-1", config=Config(retries={"max_attempts": 6, "mode": "adaptive"}, read_timeout=300))}
    SYS = ("You read excerpts of a US company's proxy statement. Answer only from the excerpts. Return a JSON object and nothing else: "
           "{\"start_year\": <integer or null>, \"quote\": \"<verbatim words from the excerpts, at most 40 words>\"}. "
           "start_year is the year in which the NAMED PERSON's current, continuous service as a director of THE NAMED COMPANY (the company that filed this proxy) began; if the excerpts say the person left the board and later returned, use the year of return. "
           "as the excerpts state it (for example 'Director since 2015', 'has served as a director since May 2015', 'Years of service: 3' in a proxy "
           "filed in 2018 gives 2015). Use null if the excerpts do not state it for this person and this company. Do not use years that belong to another "
           "person, to another company's board, to a committee, chair, lead-director or officer role, or to the person's employment.")
    done = set()
    if os.path.exists(ANS):
        for l in open(ANS): done.add(json.loads(l)["key"])
    C = [json.loads(l) for l in open(CTX)]
    C = [c for c in C if c["key"] not in done and c["windows"]]
    if A.limit: C = C[:A.limit]
    log(f"to classify: {len(C):,}")
    wl = threading.Lock()
    def name_of(d): return " ".join(x.capitalize() for x in d.split("|")[0].split()) + " " + d.split("|")[1].title()
    def work(c):
        user = (f"Named person: {name_of(c['director'])}\nNamed company: the registrant with SEC CIK {c['dst']} that filed this proxy statement on {c['proxy_date']}\n\n"
                + "\n\n---\n\n".join(f"Excerpt {i+1}:\n{w}" for i, w in enumerate(c["windows"])))
        for k in range(4):
            try:
                r = CL["c"].converse(modelId=A.model, system=[{"text": SYS}], messages=[{"role": "user", "content": [{"text": user}]}], inferenceConfig={"maxTokens": 400})
                txt = "".join(b.get("text", "") for b in r["output"]["message"]["content"])
                m = re.search(r"\{.*\}", txt, re.S); j = json.loads(m.group(0)) if m else {}
                break
            except Exception as e:
                txt, j = f"ERROR {e}", {}; time.sleep(5 * (k + 1))
                if "ExpiredToken" in str(e):
                    with wl: CL["c"] = boto3.Session().client("bedrock-runtime", region_name="us-east-1", config=Config(retries={"max_attempts": 6, "mode": "adaptive"}, read_timeout=300))
        if txt.startswith("ERROR"): return   # not recorded: a failed call is retried on the next run instead of being read as unknown
        q = (j.get("quote") or "").strip(); sy = j.get("start_year")
        alltext = " ".join(c["windows"])
        norm = lambda s: re.sub(r"\s+", " ", s).strip().lower()
        parts = [x for x in re.split(r"\.\.\.|…", q) if x.strip()]
        verified = bool(parts) and all(norm(x) in norm(alltext) for x in parts) and (sy is None or str(sy) in q or re.search(r"years\s+of\s+service", q, re.I) is not None)
        rec = {"key": c["key"], "set": c["set"], "formation_year": c["formation_year"], "proxy_date": c["proxy_date"], "llm_start_year": sy, "quote": q, "quote_verified": verified, "raw": txt[:600]}
        with wl:
            with open(ANS, "a") as f: f.write(json.dumps(rec) + "\n")
    n = 0
    with ThreadPoolExecutor(max_workers=A.workers) as ex:
        for fu in as_completed([ex.submit(work, c) for c in C]):
            fu.result(); n += 1
            if n % 250 == 0: log(f"  classified {n:,}/{len(C):,}")
    log("classify finished")
