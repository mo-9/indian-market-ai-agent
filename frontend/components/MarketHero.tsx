import Link from 'next/link';

type Props = {
  exchange: string;
  sector: string;
  latestDate?: string | number | null;
  companies?: number | null;
  prices?: number | null;
};

export default function MarketHero({ exchange, sector, latestDate, companies, prices }: Props) {
  return (
    <section className="hero pro-hero">
      <div className="hero-copy">
        <p className="eyebrow">NSE and BSE, professional market dashboard</p>
        <h1>Indian equities AI command center</h1>
        <p className="hero-text">
          Top 50 tables per section, 3 year history, sector filters, liquidity and risk metrics, plus Qwen chat grounded in your local market database.
        </p>
        <div className="hero-actions">
          <Link className="primary-action" href="/ai">Open AI analyst</Link>
          <Link className="secondary-action" href="/?exchange=NSE&period=1Y">NSE view</Link>
          <Link className="secondary-action" href="/?exchange=BSE&period=1Y">BSE view</Link>
        </div>
      </div>
      <div className="hero-panel">
        <div className="panel-label">Current filter</div>
        <div className="panel-big">{exchange}{sector !== 'ALL' ? `, ${sector}` : ''}</div>
        <div className="panel-grid">
          <span>Companies <b>{companies ?? 'N/A'}</b></span>
          <span>Price rows <b>{prices ?? 'N/A'}</b></span>
          <span>Latest date <b>{String(latestDate ?? 'N/A')}</b></span>
        </div>
      </div>
    </section>
  );
}
