"""Offline market, historical return and notional exposure calculations."""
import hashlib
import json
import statistics
import sys
from datetime import date
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def pct(final, initial):
    return 100 * (final / initial - 1)


def analyze_history(history):
    cutoff = ""
    events = []
    for event in history["events"]:
        if "exit" not in event:
            continue
        qualifies = event["signal"] > cutoff
        if qualifies:
            cutoff = event["exit"]
        returns = {k: pct(v[event["exit"]], v[event["entry"]])
                   for k, v in event["adjusted_closes"].items()}
        events.append(dict(date=event["signal"], retained=qualifies, **returns))
    retained = [e for e in events if e["retained"]]
    long_term = {}
    for symbol, row in history["history"].items():
        v = row["adjusted_closes"]
        years = (date.fromisoformat(row["last"]) - date.fromisoformat(row["first"])).days / 365.2425
        long_term[symbol] = {"cagr_pct": 100*((v[row["last"]]/v[row["first"]])**(1/years)-1),
                             "max_drawdown_pct": pct(v[row["trough"]],v[row["peak"]]),
                             "peak": row["peak"], "trough": row["trough"], "recovered": row["recovery"]}
    return dict(events=events, all_count=len(events), retained_count=len(retained),
                tqqq_outperformed=sum(e["TQQQ"]>e["VTI"] for e in retained),
                tqqq_median_pct=statistics.median(e["TQQQ"] for e in retained), long_term=long_term)


def main(root):
    folder = root/"codex_analysis_20261127"
    data = folder/"data"
    registry = read(data/"sources_web_20261127.json")
    inputs = {x["symbol"]:x["script_inputs"] for x in registry if "symbol" in x}
    periods = {}
    for symbol in ("VTI","TQQQ","QQQ","GSPC","NDX","RSP","RUT","NVDA"):
        prices = inputs[symbol]
        a,b,c = [prices["2026-11-"+k] for k in ("13","20","27")]
        periods[symbol] = {"close":c,"previous_week_pct":pct(b,a),"week_pct":pct(c,b),
                           "both_weeks_pct":pct(c,a),"from_october_high_pct":pct(c,prices["oct_high"])}
    plan_path = root/"current_plan.json"
    plan = read(plan_path)
    budget = plan["budget_usd"]
    w = plan["initial_purchase_2026_11_16"]["weights"]
    stock = 1 - w["SGOV"]
    multiple = inputs["fund"]["daily_multiple"]
    historical = analyze_history(read(data/"history.json"))
    cases = []
    for title, transfer, other in [("保留 VTI",0,stock),("更换整个 VTI",w["VTI"],stock-w["VTI"]),
                                   ("全组合持有 TQQQ",1,0)]:
        etf_exposure = multiple * transfer
        cases.append({"case":title,"tqqq_usd":budget*transfer,"ndx_target_usd_from_tqqq":etf_exposure*budget,
                      "approx_total_equity_notional_pct":100*(etf_exposure+other),
                      "tqqq_only_one_day_loss_usd_if_ndx_down_5pct":etf_exposure*budget*.05,
                      "tqqq_only_loss_usd_at_historical_max_drawdown":-transfer*budget*historical["long_term"]["TQQQ"]["max_drawdown_pct"]/100})
    results = {"inputs_sha256":{str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in [plan_path,*sorted(data.glob("*.json"))]},
               "market":periods,"go_stock":read(data/"technical.json"),"vix":inputs["VIX"],
               "credit_bp":{k:inputs[k] for k in ("BAMLH0A0HYM2","BAMLC0A0CM")},
               "history":historical,"cases":cases}
    out=folder/"out"
    out.mkdir(exist_ok=True)
    (out/"summary.json").write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
