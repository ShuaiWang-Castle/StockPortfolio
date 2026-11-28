import { readFileSync } from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const [checkout, quoteFolder] = process.argv.slice(2);
const modulePath = path.resolve(checkout, 'frontend/src/components/kline/calc.ts');
const { smaValues, rsiBundle } = await import(pathToFileURL(modulePath));
const results = {};
for (const symbol of ['NDX', 'TQQQ', 'VTI']) {
  const response = JSON.parse(readFileSync(path.join(quoteFolder, symbol + '.json')));
  const series = response.chart.result[0];
  const date = new Intl.DateTimeFormat('en-CA', {timeZone:'America/New_York', year:'numeric', month:'2-digit', day:'2-digit'});
  const days = series.timestamp.map(t => date.format(new Date(t * 1000)));
  const quotes = series.indicators.quote[0].close;
  const rows = days.flatMap((day, i) => day <= '2026-11-27' && Number.isFinite(quotes[i])
    ? [{ day, close: Math.round(quotes[i] * 100) / 100 }] : []);
  const closes = rows.map(r => r.close);
  const averages = [20, 50, 200].map(n => smaValues(closes, n));
  const rsi = rsiBundle(closes, 14);
  results[symbol] = {};
  rows.forEach(({ day, close }, i) => {
    if (['2026-11-20', '2026-11-27'].includes(day)) {
      results[symbol][day] = {close, sma20: averages[0][i], sma50: averages[1][i],
                             sma200: averages[2][i], rsi14: rsi[i]};
    }
  });
}
console.log(JSON.stringify(results, null, 2));
