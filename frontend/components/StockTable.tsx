import Link from 'next/link';
import { Stock } from '@/lib/types';

function fmt(value?: number | null, suffix = '') {
  if (value === null || value === undefined || Number.isNaN(value)) return 'N/A';
  return `${value.toFixed(2)}${suffix}`;
}

function tone(value?: number | null) {
  if (value === null || value === undefined || Number.isNaN(value)) return 'neutral';
  if (value > 0) return 'positive';
  if (value < 0) return 'negative';
  return 'neutral';
}

function scoreWidth(value?: number | null) {
  if (value === null || value === undefined || Number.isNaN(value)) return '0%';
  return `${Math.max(0, Math.min(100, value)).toFixed(0)}%`;
}

function symbol(stock: Stock) {
  return stock.exchange === 'NSE'
    ? stock.nse_symbol || stock.yahoo_ticker.replace('.NS', '')
    : stock.bse_code || stock.yahoo_ticker.replace('.BO', '');
}

type Props = {
  title: string;
  subtitle?: string;
  items: Stock[];
  maxRows?: number;
  compact?: boolean;
};

export default function StockTable({ title, subtitle, items, maxRows = 50, compact = false }: Props) {
  const visible = items.slice(0, maxRows);
  return (
    <section className={`card table-card ${compact ? 'compact-table-card' : ''}`}>
      <div className="section-heading">
        <div>
          <div className="section-title">{title}</div>
          {subtitle ? <div className="muted tiny">{subtitle}</div> : null}
        </div>
        <div className="count-pill">{visible.length}/{maxRows}</div>
      </div>
      <div className="table-wrap professional-table-wrap">
        <table>
          <thead>
            <tr>
              <th className="rank-col">#</th>
              <th>Stock</th>
              <th>Exchange</th>
              <th>Sector</th>
              <th>Score</th>
              <th>1M</th>
              <th>6M</th>
              <th>1Y</th>
              <th>3Y</th>
              <th>Risk</th>
              <th>RSI</th>
              <th>Last data</th>
            </tr>
          </thead>
          <tbody>
            {visible.map((s, index) => (
              <tr key={`${s.exchange}-${s.yahoo_ticker}`}>
                <td className="rank-col muted">{index + 1}</td>
                <td className="stock-cell">
                  <Link href={`/stocks/${s.exchange}/${encodeURIComponent(symbol(s))}`} className="stock-link">
                    {s.company_name}
                  </Link>
                  <div className="ticker-line">{s.yahoo_ticker}</div>
                </td>
                <td><span className={`exchange-badge ${s.exchange.toLowerCase()}`}>{s.exchange}</span></td>
                <td>{s.app_sector}</td>
                <td>
                  <div className="score-cell">
                    <span>{fmt(s.final_score)}</span>
                    <span className="score-bar"><span style={{ width: scoreWidth(s.final_score) }} /></span>
                  </div>
                </td>
                <td className={tone(s.return_1m)}>{fmt(s.return_1m, '%')}</td>
                <td className={tone(s.return_6m)}>{fmt(s.return_6m, '%')}</td>
                <td className={tone(s.return_1y)}>{fmt(s.return_1y, '%')}</td>
                <td className={tone(s.return_3y)}>{fmt(s.return_3y, '%')}</td>
                <td>{fmt(s.risk_score)}</td>
                <td>{fmt(s.rsi_14)}</td>
                <td>{s.last_trade_date || 'N/A'}</td>
              </tr>
            ))}
            {!visible.length ? (
              <tr>
                <td colSpan={12} className="empty-cell">No stocks found for this filter. Import a larger master CSV or change filters.</td>
              </tr>
            ) : null}
          </tbody>
        </table>
      </div>
    </section>
  );
}
