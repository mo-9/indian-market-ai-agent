type Props = { label: string; value: string | number | null | undefined; note?: string };

export default function MetricCard({ label, value, note }: Props) {
  return (
    <div className="card metric-card">
      <div className="muted small">{label}</div>
      <div className="metric-value">{value ?? 'N/A'}</div>
      {note ? <div className="muted tiny">{note}</div> : null}
    </div>
  );
}
