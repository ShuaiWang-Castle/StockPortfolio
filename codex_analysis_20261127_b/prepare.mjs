import { readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const [checkout, quoteDirectory, destination] = process.argv.slice(2);
const { smaValues } = await import(pathToFileURL(path.resolve(checkout, 'frontend/src/components/kline/calc.ts')));
const nyDate = new Intl.DateTimeFormat('en-CA', {year:'numeric',month:'2-digit',day:'2-digit',timeZone:'America/New_York'});
function quotes(symbol) {
  const raw = JSON.parse(readFileSync(path.join(quoteDirectory, symbol+'.json')));
  const chart = raw.chart.result[0];
  const quote = chart.indicators.quote[0];
  const adj = chart.indicators.adjclose[0].adjclose;
  return chart.timestamp.map((t,i) => ({
    date:nyDate.format(new Date(t*1000)), close:quote.close[i],
    open:quote.open[i], adjClose:adj[i],
  })).filter(q => q.date <= '2026-11-27' && q.close > 0 && q.open > 0 && q.adjClose > 0);
}

const ndx = quotes('NDX');
const ma = smaValues(ndx.map(q=>q.close), 200);
const tickers = ['VTI','TQQQ'];
const etfs = tickers.map(s=>new Map(quotes(s).map(q=>[q.date,q])));
const start = etfs[1].keys().next().value;
const series = ndx.filter(q => q.date >= start);
const offset = ndx.length-series.length;
if (ma[offset-1] === null) throw Error('Missing index warmup');
let signal = 'VTI';
for (let i=199; i<offset; i++) {
  if (ndx[i].close !== ma[i]) signal = ndx[i].close > ma[i] ? 'TQQQ' : 'VTI';
}
const tape = ['date,prior_signal,VTI_overnight,VTI_intraday,TQQQ_overnight,TQQQ_intraday'];
for (const [k,bar] of series.entries()) {
  const values = [];
  for (const map of etfs) {
    const q = map.get(bar.date);
    if (!q) throw Error('ETF calendar gap at '+bar.date);
    const prev = k > 0 ? map.get(series[k-1].date) : null;
    const adjOpen = q.open * q.adjClose / q.close;
    values.push(prev ? (adjOpen/prev.adjClose).toFixed(12) : '1',
                prev ? (q.adjClose/adjOpen).toFixed(12) : '1');
  }
  tape.push([bar.date,signal,...values].join(','));
  if (bar.close !== ma[offset+k]) signal = bar.close > ma[offset+k] ? 'TQQQ' : 'VTI';
}
writeFileSync(path.join(destination,'daily_factors.csv'),tape.join('\n')+'\n');
const recent = ndx.slice(-199);
const levels = {day:ndx.at(-1).date,close:ndx.at(-1).close,sma200:ma.at(-1),nextSignal:signal,
                nextThreshold:recent.reduce((s,r)=>s+r.close,0)/199};
writeFileSync(path.join(destination,'current_signal.json'),JSON.stringify(levels,null,2)+'\n');
