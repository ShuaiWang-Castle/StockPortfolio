"""Rebuild the SMA200 rotation, benchmarks and historical closing-target frequencies."""
import csv
import hashlib
import json
import statistics
import sys
from datetime import date
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def simulate(tape, fixed=None, fill="open", bp=0):
    days = [row["date"] for row in tape]
    held = fixed or tape[0]["prior_signal"]
    values = [1.]
    switches = []
    intervals = []
    previous = None
    fee = bp/10000
    for i,row in enumerate(tape[1:], 1):
        wanted = fixed or row["prior_signal"]
        factor = float(row[held+"_overnight"])
        intraday_asset = wanted if fill == "open" else held
        factor *= float(row[intraday_asset+"_intraday"])
        if wanted != held:
            factor *= (1-fee)/(1+fee)
            switches.append({"date":row["date"], "to":wanted})
            if previous is not None:
                intervals.append(i-previous)
            previous = i
        values.append(values[-1]*factor)
        held = wanted
    high = 0
    peak, trough = 0, 0
    drawdown = 0.
    for i,value in enumerate(values):
        if value > values[high]:
            high = i
        dd = value/values[high]-1
        if dd < drawdown:
            drawdown,peak,trough = dd,high,i
    recovery = next((d for d,v in zip(days[trough+1:],values[trough+1:]) if v >= values[peak]),None)
    years = (date.fromisoformat(days[-1])-date.fromisoformat(days[0])).days/365.2425
    metrics = {"cagr_pct":100*(values[-1]**(1/years)-1),"max_drawdown_pct":100*drawdown,
               "peak_day":days[peak],"trough_day":days[trough],"first_recovery":recovery,"ending_multiple":values[-1],
               "switch_count":len(switches), "intervals_five_days_or_less":sum(n<=5 for n in intervals),
               "median_sessions_between_switches":statistics.median(intervals) if intervals else None,
               "last_switch":switches[-1] if switches else None}
    return metrics,values,switches


def frequencies(rows,horizon,predicate):
    outcomes = []
    previous_end = ""
    for row in rows:
        event = row["horizons"].get(str(horizon))
        if not event or not predicate(row) or row["day"]<=previous_end:
            continue
        outcomes.append(event)
        previous_end = event["end_day"]
    return {"n":len(outcomes), **{key:sum(e[key] for e in outcomes)
            for key in ("fixed_hit","fixed_end","moving_hit","moving_end")}}


def main(root):
    folder = root/"codex_analysis_20261127_b"
    data = folder/"data"
    out = folder/"out"
    out.mkdir(exist_ok=True)
    with (data/"daily_factors.csv").open() as f:
        tape = list(csv.DictReader(f))
    if any(a["date"]>=b["date"] for a,b in zip(tape,tape[1:])):
        raise ValueError("Trading dates must increase")
    plan = root/"current_plan.json"
    results = {"inputs_sha256":{str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in [plan,*sorted(data.iterdir())] if p.is_file()},
               "start":tape[0]["date"],"end":tape[-1]["date"],"trading_days":len(tape),
               "execution_cases":{}}
    paths = {}
    for name,asset in [("VTI","VTI"),("TQQQ","TQQQ"),("switch",None)]:
        metrics,values,trades = simulate(tape, fixed=asset)
        paths[name] = values
        results["execution_cases"][name] = metrics
        if name=="switch":
            results["open_switch_dates"] = trades
    for name,fill,bp in [("open_5bp","open",5),("open_10bp","open",10),("next_close","close",0)]:
        results["execution_cases"][name] = simulate(tape,fill=fill,bp=bp)[0]
    signal = read(data/"current_signal.json")
    history = read(data/"analogue_events.json")
    results["levels"] = {**signal,"fixed_goal":history["fixed_target"],
                         "pct_to_fixed_goal":100*(history["relative_goal"]-1),
                         "pct_to_next_cross":100*(signal["nextThreshold"]/signal["close"]-1)}
    groups = {"base":lambda r: True,"ma50_above_200":lambda r:r["ma50_above_ma200"],
              "vol_above_25pct":lambda r:r["volatility20"]>.25}
    results["historical_frequency"] = {label:{h:frequencies(history["candidates"],h,rule) for h in (21,63)}
                                       for label,rule in groups.items()}
    p=read(plan)
    sleeve=p["budget_usd"]*p["initial_purchase_2026_11_16"]["weights"]["VTI"]
    results["example_loss_on_initial_sleeve_at_sample_drawdown"] = -sleeve*results["execution_cases"]["switch"]["max_drawdown_pct"]/100
    with (out/"wealth.csv").open("w") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow(["date",*paths])
        for i,row in enumerate(tape):
            writer.writerow([row["date"],*[f"{v[i]:.9f}" for v in paths.values()]])
    (out/"summary.json").write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n')


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
