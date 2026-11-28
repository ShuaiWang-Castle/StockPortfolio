"""Extract event windows and extrema from the three archived daily chart responses."""
import json
import statistics
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo


def load_series(folder, symbol, adjusted):
    chart = json.loads((folder / (symbol + ".json")).read_bytes())["chart"]["result"][0]
    field = "adjclose" if adjusted else "close"
    values = chart["indicators"]["adjclose" if adjusted else "quote"][0][field]
    return {datetime.fromtimestamp(t, ZoneInfo("America/New_York")).date(): p
            for t, p in zip(chart["timestamp"], values, strict=True) if p is not None}


def observations(values, dates):
    return {str(day): values[day] for day in dates}


def extrema(values, days):
    peak = high = low = days[0]
    worst = 0
    for day in days:
        if values[day] > values[peak]:
            peak = day
        drawdown = values[day] / values[peak] - 1
        if drawdown < worst:
            high, low, worst = peak, day, drawdown
    recovery = next((day for day in days if day > low and values[day] >= values[high]), None)
    return {"first": str(days[0]), "last": str(days[-1]), "peak": str(high), "trough": str(low),
            "recovery": str(recovery) if recovery else None,
            "adjusted_closes": observations(values, [days[0], days[-1], high, low])}


def extract(folder):
    index = load_series(folder, "NDX", False)
    etfs = {s: load_series(folder, s, True) for s in ("VTI", "TQQQ")}
    days = sorted(d for d in index if d <= date(2026, 11, 27))
    shared = [d for d in days if all(d in series for series in etfs.values())]
    last_of_week = {d - timedelta(days=d.weekday()): i for i, d in enumerate(days)}
    events = []
    for monday, i in last_of_week.items():
        previous = last_of_week.get(monday - timedelta(weeks=1))
        if i < 199 or previous is None or days[i] < shared[0]:
            continue
        sma = statistics.mean(index[d] for d in days[i-199:i+1])
        if index[days[i]] >= sma or index[days[i]] / index[days[previous]] < 1.05:
            continue
        event = {"signal": str(days[i]), "ndx": index[days[i]], "sma200": sma,
                 "prior_week_close": index[days[previous]]}
        if i + 64 < len(days):
            entry, exit_day = days[i+1], days[i+64]
            event.update(entry=str(entry), exit=str(exit_day),
                         adjusted_closes={s: observations(v, [entry, exit_day]) for s, v in etfs.items()})
        events.append(event)
    return {"events": events,"history": {s: extrema(v, shared) for s,v in etfs.items()}}


if __name__ == "__main__":
    print(json.dumps(extract(Path(sys.argv[1])), indent=2))
