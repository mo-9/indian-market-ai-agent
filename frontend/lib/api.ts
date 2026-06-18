import { PriceRow, SectorRow, Stock } from './types';

export const API_BASE = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8000';

async function getJson<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, { cache: 'no-store' });
  if (!res.ok) {
    throw new Error(`API error ${res.status}: ${path}. API_BASE=${API_BASE}`);
  }
  return res.json() as Promise<T>;
}

export async function getOverview(exchange = 'ALL') {
  return getJson<{ exchange: string; counts: Record<string, number>; metrics: Record<string, number | string | null>; top_stocks: Stock[] }>(`/api/market/overview?exchange=${encodeURIComponent(exchange)}`);
}

export async function getStrongest(exchange = 'ALL', sector = 'ALL', limit = 50) {
  const params = new URLSearchParams({ exchange, limit: String(limit), liquid_only: 'false' });
  if (sector !== 'ALL') params.set('sector', sector);
  return getJson<{ items: Stock[] }>(`/api/rankings/strongest?${params.toString()}`);
}

export async function getTopGainers(exchange = 'ALL', period = '1Y', sector = 'ALL', limit = 50) {
  const params = new URLSearchParams({ exchange, period, limit: String(limit), liquid_only: 'false' });
  if (sector !== 'ALL') params.set('sector', sector);
  return getJson<{ period: string; items: Stock[] }>(`/api/rankings/top-gainers?${params.toString()}`);
}

export async function getLowRisk(exchange = 'ALL', sector = 'ALL', limit = 50) {
  const params = new URLSearchParams({ exchange, limit: String(limit), liquid_only: 'false' });
  if (sector !== 'ALL') params.set('sector', sector);
  return getJson<{ items: Stock[] }>(`/api/rankings/low-risk?${params.toString()}`);
}

export async function getStocks(exchange = 'ALL', sector = 'ALL', limit = 50) {
  const params = new URLSearchParams({ exchange, limit: String(limit), offset: '0', liquid_only: 'false' });
  if (sector !== 'ALL') params.set('sector', sector);
  return getJson<{ items: Stock[]; limit: number; offset: number }>(`/api/stocks?${params.toString()}`);
}

export async function getSectors(exchange = 'ALL') {
  return getJson<{ exchange: string; items: SectorRow[] }>(`/api/sectors?exchange=${encodeURIComponent(exchange)}`);
}

export async function getStock(exchange: string, symbol: string) {
  return getJson<Stock>(`/api/stocks/${encodeURIComponent(exchange)}/${encodeURIComponent(symbol)}`);
}

export async function getPrices(exchange: string, symbol: string) {
  return getJson<{ company: Stock; prices: PriceRow[] }>(`/api/stocks/${encodeURIComponent(exchange)}/${encodeURIComponent(symbol)}/prices?limit=900`);
}

export async function getDataStatus() {
  return getJson<Record<string, unknown>>('/api/data/status');
}

export async function getApiStatus() {
  return getJson<Record<string, unknown>>('/status');
}

export async function chat(message: string, exchange = 'ALL', sector?: string, symbols?: string[]) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 120000);
  try {
    const res = await fetch(`${API_BASE}/api/ai/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, exchange, sector, symbols }),
      signal: controller.signal,
    });
    const text = await res.text();
    if (!res.ok) throw new Error(`AI API error ${res.status}: ${text.slice(0, 500)}. API_BASE=${API_BASE}`);
    return JSON.parse(text) as Promise<{ answer: string; used_ollama: boolean; model: string; context_stocks: unknown[]; warning: string; ollama_error?: string }>;
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new Error(`AI request timed out after 120 seconds. Check Ollama, OLLAMA_TIMEOUT_SECONDS, or backend logs. API_BASE=${API_BASE}`);
    }
    throw err;
  } finally {
    clearTimeout(timer);
  }
}
