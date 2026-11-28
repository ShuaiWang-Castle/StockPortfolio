"""Compare paired terminal values using investable, non-overlapping ETF return windows."""
import csv
import hashlib
import json
import math
import statistics
import sys
from collections import Counter
from pathlib import Path


ASSETS = ("TQQQ", "switch", "VTI")


def read_csv(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def trial(tape, start, horizon, principal, side_bps):
    values = dict.fromkeys(ASSETS, principal)
    switch_asset = "VTI"
    factor = (1-side_bps/10000)/(1+side_bps/10000)
    switches = 0
    for offset in range(1,horizon+1):
        row = tape[start+offset]
        target = row["prior_signal"]
        if offset == 1:
            values["TQQQ"] *= factor
        else:
            for asset in ("VTI","TQQQ"):
                values[asset] *= float(row[asset+"_overnight"])
            values["switch"] *= float(row[switch_asset+"_overnight"])
        if switch_asset != target:
            values["switch"] *= factor
            switches += 1
        switch_asset = target
        for asset in ("VTI","TQQQ"):
            values[asset] *= float(row[asset+"_intraday"])
        values["switch"] *= float(row[switch_asset+"_intraday"])
    best = max(values.values())
    winners = [asset for asset in ASSETS if math.isclose(values[asset],best,rel_tol=1e-10)]
    return {"signal":tape[start]["date"],"entry":tape[start+1]["date"],"end":tape[start+horizon]["date"],
            "switch_count":switches,"terminal_usd":values,"winners":winners}


def describe(trials):
    groups = Counter("+".join(t["winners"]) for t in trials)
    return {"n":len(trials),"winner_groups":dict(sorted(groups.items())),
            "first_including_ties":{a:sum(a in t["winners"] for t in trials) for a in ASSETS},
            "fractional_win_count":{a:sum(1/len(t["winners"]) for t in trials if a in t["winners"]) for a in ASSETS},
            "median_terminal_usd":{a:statistics.median(t["terminal_usd"][a] for t in trials) for a in ASSETS}}


def main(root):
    folder = root/"codex_analysis_20261127_c"
    plan = root/"current_plan.json"
    dates_file = folder/"data/week_ends.csv"
    factors_file = root/"codex_analysis_20261127_b/data/daily_factors.csv"
    registry = folder/"data/sources_web_20261127.json"
    inputs = [plan,dates_file,factors_file,registry]
    baseline = json.loads(plan.read_bytes())
    principal = baseline["budget_usd"]*baseline["initial_purchase_2026_11_16"]["weights"]["VTI"]
    tape = read_csv(factors_file)
    index = {r["date"]:i for i,r in enumerate(tape)}
    weeks = read_csv(dates_file)
    samples = {k:[] for k in ("base","base_plus_rebound","base_plus_ma50","previous_rebound_screen")}
    for w in weeks:
        i = index[w["date"]]
        gap = float(w["gap200"])
        rebound = float(w["weekly_return"])>=.05
        if -.075 <= gap <= -.025:
            samples["base"].append(i)
            if rebound:
                samples["base_plus_rebound"].append(i)
            if w["ma50_above_ma200"]=="1":
                samples["base_plus_ma50"].append(i)
        if gap<0 and rebound:
            samples["previous_rebound_screen"].append(i)
    results = {"inputs_sha256":{str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},
               "sample_start":tape[0]["date"],"last_observation":weeks[-1],"initial_usd":principal,"groups":{}}
    details = []
    for h in (21,63):
        results["groups"][h] = {}
        for name,positions in samples.items():
            complete = [i for i in positions if i+h<len(tape)]
            chosen = []
            for i in complete:
                if not chosen or i>chosen[-1]+h:
                    chosen.append(i)
            paired = [trial(tape,i,h,principal,0) for i in chosen]
            results["groups"][h][name] = describe(paired)
            details.extend({"group":name,"sessions":h,**t} for t in paired)
            if name=="base":
                results["groups"][h]["all_overlapping"] = describe([trial(tape,i,h,principal,0) for i in complete])
                results["groups"][h]["base_cost_5bp_per_side"] = describe([trial(tape,i,h,principal,5) for i in chosen])
    out = folder/"out"
    out.mkdir(exist_ok=True)
    (out/"summary.json").write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n')
    with (out/"events.csv").open("w") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow(["group","sessions","signal","entry","end","switch_count",*ASSETS,"winners"])
        for t in details:
            writer.writerow([*[t[k] for k in ("group","sessions","signal","entry","end","switch_count")],
                             *[f'{t["terminal_usd"][a]:.6f}' for a in ASSETS],"+".join(t["winners"])])


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
