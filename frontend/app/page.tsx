export const dynamic = 'force-dynamic';

import AiPanel from '@/components/AiPanel';
import DataHealthStrip from '@/components/DataHealthStrip';
import FilterBar from '@/components/FilterBar';
import MarketHero from '@/components/MarketHero';
import MetricCard from '@/components/MetricCard';
import SectionTabs from '@/components/SectionTabs';
import SectorGrid from '@/components/SectorGrid';
import StockTable from '@/components/StockTable';
import { getApiStatus, getLowRisk, getOverview, getSectors, getStocks, getStrongest, getTopGainers } from '@/lib/api';

function fmt(value: unknown, suffix = '') {
  if (typeof value !== 'number' || Number.isNaN(value)) return 'N/A';
  return `${value.toFixed(2)}${suffix}`;
}

function asNumber(value: unknown): number | undefined {
  return typeof value === 'number' ? value : undefined;
}

function asString(value: unknown): string | null | undefined {
  return typeof value === 'string' ? value : value === null ? null : undefined;
}

export default async function Home({ searchParams }: { searchParams: Promise<Record<string, string | string[] | undefined>> }) {
  const params = await searchParams;
  const exchange = typeof params.exchange === 'string' ? params.exchange : 'ALL';
  const sector = typeof params.sector === 'string' ? params.sector : 'ALL';
  const period = typeof params.period === 'string' ? params.period : '1Y';

  const [status, overview, sectors, strongest, gainers, lowRisk, allStocks] = await Promise.all([
    getApiStatus(),
    getOverview(exchange),
    getSectors(exchange),
    getStrongest(exchange, sector, 50),
    getTopGainers(exchange, period, sector, 50),
    getLowRisk(exchange, sector, 50),
    getStocks(exchange, sector, 50),
  ]);

  const latestDate = typeof overview.metrics?.latest_trade_date === 'string'
    ? overview.metrics.latest_trade_date
    : asString(status.latest_trade_date);

  return (
    <div className="page-stack">
      <MarketHero
        exchange={exchange}
        sector={sector}
        latestDate={latestDate}
        companies={overview.counts?.total_companies ?? asNumber(status.companies)}
        prices={asNumber(status.prices)}
      />
      <DataHealthStrip
        companies={asNumber(status.companies)}
        prices={asNumber(status.prices)}
        metrics={asNumber(status.metrics)}
        latest={asString(status.latest_trade_date)}
      />
      <FilterBar />
      <SectionTabs />
      <div className="metrics-grid pro-metrics-grid">
        <MetricCard label="Total companies" value={overview.counts?.total_companies ?? 0} note="Current filter" />
        <MetricCard label="NSE rows" value={overview.counts?.nse_companies ?? 0} />
        <MetricCard label="BSE rows" value={overview.counts?.bse_companies ?? 0} />
        <MetricCard label="Average 1Y return" value={fmt(overview.metrics?.avg_return_1y, '%')} />
        <MetricCard label="Average score" value={fmt(overview.metrics?.avg_score)} />
        <MetricCard label="Latest trade date" value={String(overview.metrics?.latest_trade_date ?? 'N/A')} />
      </div>
      <SectorGrid items={sectors.items} exchange={exchange} />
      <div className="dashboard-sections">
        <div id="strongest">
          <StockTable title="Strongest stocks, Top 50" subtitle="Ranked by final score, combines momentum, trend, risk, liquidity, and consistency." items={strongest.items} maxRows={50} />
        </div>
        <div id="gainers">
          <StockTable title={`Top gainers ${period}, Top 50`} subtitle="Highest return for the selected period. High return is not automatically low risk." items={gainers.items} maxRows={50} />
        </div>
        <div id="low-risk">
          <StockTable title="Lower risk leaders, Top 50" subtitle="Ranked by risk score first, then final score. Useful for watchlists, not guarantees." items={lowRisk.items} maxRows={50} />
        </div>
        <div id="all-stocks">
          <StockTable title="All stocks in current filter, Top 50" subtitle="Sorted by score. Import a larger master CSV to fill 50 rows in every sector." items={allStocks.items} maxRows={50} />
        </div>
      </div>
      <div id="ai">
        <AiPanel exchange={exchange} sector={sector === 'ALL' ? undefined : sector} />
      </div>
    </div>
  );
}
