export const dynamic = 'force-dynamic';

import AiPanel from '@/components/AiPanel';
import MetricCard from '@/components/MetricCard';
import PriceChart from '@/components/PriceChart';
import { getPrices, getStock } from '@/lib/api';

function fmt(value?: number | null, suffix = '') {
  if (value === null || value === undefined || Number.isNaN(value)) return 'N/A';
  return `${value.toFixed(2)}${suffix}`;
}

export default async function StockPage({ params }: { params: Promise<{ exchange: string; symbol: string }> }) {
  const { exchange, symbol } = await params;
  const [stock, priceData] = await Promise.all([
    getStock(exchange, symbol),
    getPrices(exchange, symbol),
  ]);
  const mainSymbol = stock.exchange === 'NSE' ? stock.nse_symbol || symbol : stock.bse_code || symbol;
  return (
    <div className="page-stack">
      <section className="hero small-hero">
        <p className="eyebrow">{stock.exchange} | {stock.app_sector}</p>
        <h1>{stock.company_name}</h1>
        <p className="hero-text">{stock.yahoo_ticker}, last data {stock.last_trade_date || 'N/A'}</p>
      </section>
      <div className="metrics-grid">
        <MetricCard label="Last Price" value={fmt(stock.last_price)} />
        <MetricCard label="Final Score" value={fmt(stock.final_score)} />
        <MetricCard label="1M Return" value={fmt(stock.return_1m, '%')} />
        <MetricCard label="1Y Return" value={fmt(stock.return_1y, '%')} />
        <MetricCard label="3Y Return" value={fmt(stock.return_3y, '%')} />
        <MetricCard label="Volatility 1Y" value={fmt(stock.volatility_1y, '%')} />
        <MetricCard label="Max Drawdown 1Y" value={fmt(stock.max_drawdown_1y, '%')} />
        <MetricCard label="RSI 14" value={fmt(stock.rsi_14)} />
      </div>
      <PriceChart prices={priceData.prices} />
      <AiPanel exchange={stock.exchange} symbols={mainSymbol ? [mainSymbol] : [stock.yahoo_ticker]} />
    </div>
  );
}
