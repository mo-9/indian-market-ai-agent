import { PriceRow } from '@/lib/types';

function buildPath(prices: PriceRow[], width: number, height: number) {
  const points = prices
    .filter((p) => typeof p.adj_close === 'number' || typeof p.close === 'number')
    .map((p) => Number(p.adj_close ?? p.close));
  if (points.length < 2) return '';
  const min = Math.min(...points);
  const max = Math.max(...points);
  const range = max - min || 1;
  return points.map((v, i) => {
    const x = (i / (points.length - 1)) * width;
    const y = height - ((v - min) / range) * height;
    return `${i === 0 ? 'M' : 'L'} ${x.toFixed(2)} ${y.toFixed(2)}`;
  }).join(' ');
}

export default function PriceChart({ prices }: { prices: PriceRow[] }) {
  const width = 900;
  const height = 260;
  const path = buildPath(prices, width, height);
  const first = prices[0]?.trade_date;
  const last = prices[prices.length - 1]?.trade_date;
  return (
    <section className="card">
      <div className="section-title">3 Year Price Chart</div>
      {path ? (
        <svg viewBox={`0 0 ${width} ${height}`} className="price-chart" role="img">
          <path d={path} fill="none" stroke="currentColor" strokeWidth="3" />
        </svg>
      ) : (
        <p className="muted">No price data yet. Run ingestion first.</p>
      )}
      <div className="chart-dates"><span>{first}</span><span>{last}</span></div>
    </section>
  );
}
