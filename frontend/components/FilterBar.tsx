'use client';

import { useRouter, useSearchParams } from 'next/navigation';

const sectors = [
  'ALL', 'Banks', 'Financial Services', 'IT & Technology', 'Pharma & Healthcare',
  'Metals & Mining', 'Real Estate', 'Auto & Auto Ancillary', 'FMCG & Consumer',
  'Oil, Gas & Energy', 'Power & Utilities', 'Chemicals', 'Cement & Building Materials',
  'Infrastructure & Construction', 'Telecom', 'Logistics & Transportation', 'Retail',
  'Capital Goods & Engineering', 'Consumer Durables', 'Hospitality & Tourism', 'Miscellaneous'
];

export default function FilterBar() {
  const router = useRouter();
  const params = useSearchParams();
  const exchange = params.get('exchange') || 'ALL';
  const sector = params.get('sector') || 'ALL';
  const period = params.get('period') || '1Y';

  function update(key: string, value: string) {
    const next = new URLSearchParams(params.toString());
    next.set(key, value);
    router.push(`/?${next.toString()}`);
  }

  return (
    <div className="card filters pro-filters">
      <div className="filter-group">
        <div className="filter-label">Exchange</div>
        <div className="segmented">
          {['ALL', 'NSE', 'BSE'].map((value) => (
            <button key={value} type="button" className={exchange === value ? 'active' : ''} onClick={() => update('exchange', value)}>
              {value === 'ALL' ? 'All' : value}
            </button>
          ))}
        </div>
      </div>
      <label>
        Sector
        <select value={sector} onChange={(e) => update('sector', e.target.value)}>
          {sectors.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
      </label>
      <label>
        Top gainers period
        <select value={period} onChange={(e) => update('period', e.target.value)}>
          <option value="1M">1M</option>
          <option value="3M">3M</option>
          <option value="6M">6M</option>
          <option value="1Y">1Y</option>
          <option value="3Y">3Y</option>
        </select>
      </label>
    </div>
  );
}
