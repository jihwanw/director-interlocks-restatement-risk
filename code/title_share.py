"""Share of the post-formation onset gap that was already present before the tie (pre / (pre + change)),
for the full-sample and formed-by-2019 rows of Table 4. Reads only K_rebuild_art.json; writes results/T_title_share.json.
Purpose: decide whether a title word such as "most" is supported (round 20_IREF, 2026-12-22)."""
import json
from pathlib import Path
from scipy.stats import norm
R = Path(__file__).resolve().parent.parent / "results_rebuild"
K1 = json.load(open(R / "K_rebuild_art.json"))["K1_pairs"]
EW, MAT = K1["equal_window_3y"], K1["onset_formed_by_2019"]
z95 = norm.ppf(0.95)
rows = {"full_any_unadj": EW["did_onset"], "full_any_fe": EW["did_onset_cohortFE"], "full_recent_fe": EW["did_onset_cohortFE_recent"],
        "mature_any_unadj": MAT["did_onset"], "mature_any_fe": MAT["did_onset_cohortFE"],
        "mature_recent_unadj": MAT["recent_did_onset"], "mature_recent_fe": MAT["recent_did_onset_cohortFE"]}
out = {}
for k, d in rows.items():
    pre, est, se = d["pre_gap_pp"], d["diff_in_gaps_pp"], d["se_pp"]
    up = est + z95 * se
    out[k] = {"pre_gap_pp": pre, "change_pp": est, "se_pp": se, "upper95_pp": up,
              "share_pre_point": pre / (pre + est) if pre + est > 0 else None,
              "share_pre_at_upper": pre / (pre + up)}
mat = [out[k] for k in out if k.startswith("mature")]
out["summary"] = {"mature_share_point_min": min(r["share_pre_point"] for r in mat), "mature_share_point_max": max(r["share_pre_point"] for r in mat),
                  "mature_share_at_upper_min": min(r["share_pre_at_upper"] for r in mat), "mature_share_at_upper_max": max(r["share_pre_at_upper"] for r in mat),
                  "mature_all_changes_positive": bool(all(r["change_pp"] > 0 for r in mat))}
# claim checks for the title decision
out["summary"]["most_holds_on_point_estimates"] = bool(out["summary"]["mature_share_point_min"] > 0.5)
out["summary"]["most_holds_at_upper_limits"] = bool(out["summary"]["mature_share_at_upper_min"] > 0.5)
json.dump(out, open(R / "T_title_share.json", "w"), indent=2, default=lambda o: bool(o) if hasattr(o, "dtype") else str(o))
print(json.dumps(out["summary"], indent=2))
for k, r in out.items():
    if k != "summary": print(k, round(r["pre_gap_pp"], 2), round(r["change_pp"], 2), round(r["upper95_pp"], 2), r["share_pre_point"] and round(r["share_pre_point"], 3), round(r["share_pre_at_upper"], 3))
