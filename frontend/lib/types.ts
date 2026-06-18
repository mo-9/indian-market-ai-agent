export type Stock = {
  id: number;
  company_name: string;
  exchange: 'NSE' | 'BSE';
  nse_symbol?: string | null;
  bse_code?: string | null;
  yahoo_ticker: string;
  app_sector: string;
  app_subsector?: string | null;
  last_price?: number | null;
  last_trade_date?: string | null;
  return_1m?: number | null;
  return_3m?: number | null;
  return_6m?: number | null;
  return_1y?: number | null;
  return_3y?: number | null;
  volatility_1y?: number | null;
  max_drawdown_1y?: number | null;
  rsi_14?: number | null;
  final_score?: number | null;
  risk_score?: number | null;
  liquidity_score?: number | null;
};

export type PriceRow = {
  trade_date: string;
  open?: number | null;
  high?: number | null;
  low?: number | null;
  close?: number | null;
  adj_close?: number | null;
  volume?: number | null;
};

export type SectorRow = {
  sector: string;
  companies: number;
  avg_score?: number | null;
  avg_return_1m?: number | null;
  avg_return_3m?: number | null;
  avg_return_1y?: number | null;
  avg_volatility_1y?: number | null;
  latest_trade_date?: string | null;
};
