import Link from 'next/link';
import { SectorRow } from '@/lib/types';

function fmt(value?: number | null, suffix = '') {
  if (value === null || value === undefined || Number.isNaN(value)) return 'N/A';
  return `${value.toFixed(2)}${suffix}`;
}

function encodeSector(sector: string) {
  return encodeURIComponent(sector);
}

export default function SectorGrid({ items, exchange = 'ALL' }: { items: SectorRow[]; exchange?: string }) {
  return (
    <section className="card">
      <div className="section-heading">
        <div>
          <div className="section-title">Sector performance</div>
          <div className="muted tiny">Open any sector to see its Top 50 strongest, gainers, and low-risk stocks.</div>
        </div>
        <div className="count-pill">{items.length} sectors</div>
      </div>
      <div className="sector-grid">
        {items.map((s) => (
          <Link className="sector-card" key={s.sector} href={`/?exchange=${exchange}&sector=${encodeSector(s.sector)}&period=1Y`}>
            <div className="sector-card-top">
              <div className="sector-name">{s.sector}</div>
              <span className="sector-count">{s.companies}</span>
            </div>
            <div className="muted tiny">companies in current universe</div>
            <div className="sector-metrics">
              <span>Score {fmt(s.avg_score)}</span>
              <span>1Y {fmt(s.avg_return_1y, '%')}</span>
              <span>Vol {fmt(s.avg_volatility_1y, '%')}</span>
            </div>
          </Link>
        ))}
      </div>
    </section>
  );
}
