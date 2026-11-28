"""Select historical index states and freeze the subsequent closing outcomes."""
import csv
import json
import math
import statistics
import sys
from datetime import date, timedelta
from pathlib import Path


def select(source):
    with source.open() as f:
        observations = [(date.fromisoformat(r["observation_date"]), float(r["NASDAQ100"]))
                        for r in csv.DictReader(f) if r["NASDAQ100"] not in ("", ".")
                        and r["observation_date"] <= "2026-11-27"]
    dates, prices = zip(*observations)
    target_ratio = 28099 / prices[-1]
    ma = [None]*199 + [statistics.mean(prices[i-199:i+1]) for i in range(199,len(prices))]
    last_in_week = {day - timedelta(days=day.weekday()): i for i,day in enumerate(dates)}
    candidates = []
    for i in last_in_week.values():
        if i < 199 or i+21 >= len(dates):
            continue
        gap = prices[i]/ma[i]-1
        if not -.075 <= gap <= -.025:
            continue
        returns = [math.log(prices[j]/prices[j-1]) for j in range(i-19,i+1)]
        row = {"day":str(dates[i]), "gap":gap, "ma50_above_ma200":statistics.mean(prices[i-49:i+1])>ma[i],
               "volatility20":statistics.stdev(returns)*math.sqrt(252), "horizons":{}}
        for h in (21,63):
            if i+h >= len(prices):
                continue
            end = i+h
            target = prices[i]*target_ratio
            row["horizons"][str(h)] = {"end_day":str(dates[end]), "fixed_hit": max(prices[i+1:end+1]) >= target,
                                       "fixed_end":prices[end] >= target,
                                       "moving_hit":any(prices[j]>ma[j] for j in range(i+1,end+1)),
                                       "moving_end":prices[end]>ma[end]}
        candidates.append(row)
    return {"first":str(dates[0]), "as_of":str(dates[-1]), "relative_goal":target_ratio,
            "fixed_target":28099, "candidates":candidates}


if __name__ == "__main__":
    print(json.dumps(select(Path(sys.argv[1])), separators=(",",":")))
