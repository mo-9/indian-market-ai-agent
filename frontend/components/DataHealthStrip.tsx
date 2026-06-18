export default function DataHealthStrip({ companies, prices, metrics, latest }: { companies?: number; prices?: number; metrics?: number; latest?: string | null }) {
  const healthy = Boolean(companies && prices && metrics);
  return (
    <div className={`health-strip ${healthy ? 'healthy' : 'warning'}`}>
      <span className="status-dot" />
      <span>{healthy ? 'Data pipeline ready' : 'Data missing'}</span>
      <span className="muted tiny">companies={companies ?? 0}</span>
      <span className="muted tiny">prices={prices ?? 0}</span>
      <span className="muted tiny">metrics={metrics ?? 0}</span>
      <span className="muted tiny">latest={latest ?? 'N/A'}</span>
    </div>
  );
}
