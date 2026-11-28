import { readFileSync } from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const [checkout, ndxFile] = process.argv.slice(2);
const { smaValues } = await import(pathToFileURL(path.resolve(checkout, 'frontend/src/components/kline/calc.ts')));
const raw = JSON.parse(readFileSync(ndxFile)).chart.result[0];
const ny = new Intl.DateTimeFormat('en-CA', {year:'numeric', month:'2-digit', day:'2-digit', timeZone:'America/New_York'});
const bars = raw.timestamp.map((t,i) => ({date:ny.format(new Date(t*1000)),close:raw.indicators.quote[0].close[i]}))
  .filter(b=> b.date <= '2026-11-27' && b.close>0);
const closes = bars.map(b=>b.close);
const slow = smaValues(closes,200);
const fast = smaValues(closes,50);
const weekEnds = new Map();
const msDay = 86400000;
for (const [i,bar] of bars.entries()) {
  const day = new Date(bar.date+'T00:00:00Z');
  const monday = day.getTime() - ((day.getUTCDay()+6)%7)*msDay;
  weekEnds.set(monday,i);
}
console.log('date,gap200,weekly_return,ma50_above_ma200');
for (const [monday,i] of weekEnds) {
  const prior = weekEnds.get(monday-7*msDay);
  if (prior === undefined || slow[i] === null || bars[i].date < '2010-02-11') continue;
  console.log([bars[i].date,(closes[i]/slow[i]-1).toFixed(12),
    (closes[i]/closes[prior]-1).toFixed(12),Number(fast[i]>slow[i])].join(','));
}
