import json, sys
tag = sys.argv[1] if len(sys.argv) > 1 else ""
S = json.load(open(f"../../results/critique/summary{tag}.json"))
print("H0", S["H0_pct"])
for sec in ("inter", "user"):
    for k, v in S[sec].items():
        a = v["at"]
        print(sec, k.ljust(24), v["n_splits"], "over", v["levels_over"], "sig", v["levels_sig_over"], "max%a", v["max_excess_pct_alpha"],
              "| act", a["actual_reduction"], "±", a["actual_ci"], "size", a["size"], "nd", a["ndcg_authors"], a["ndcg_aligned"], a["ndcg_fixed"])
for m, v in S["models"].items():
    for me in ("remove", "hybrid"):
        g, ga = v[me]["guarantee"], v[me]["guarantee_authors_pipeline"]
        print(m.ljust(10), me.ljust(7), "over", g["levels_over"], g["levels_sig_over"], "auth-pipe", ga["levels_over"], ga["levels_sig_over"], ga["max_excess_pct_alpha"])
        for r, x in v[me].items():
            if r.isdigit():
                print("     ", r, "act", x["actual_reduction"], "nd_fix", x["ndcg_fixed"], "±", x["ndcg_fixed_ci"], "S", x["size"], "touched/list", x["touched_per_list"],
                      "per avoided", x["touched_per_avoided"], "hard", x["risk_hard_pct"], "easy", x["risk_easy_pct"], "alpha", x["alpha_pct"])
        a = v[me]["authors_at50"]; print("      authors pipeline @50:", a)
print(json.dumps(S["calib_size"], indent=0))
