'use client';

import { useState } from 'react';
import { API_BASE, chat, getApiStatus } from '@/lib/api';

export default function AiPanel({ exchange = 'ALL', sector, symbols }: { exchange?: string; sector?: string; symbols?: string[] }) {
  const [message, setMessage] = useState('حلل أقوى الأسهم بناء على الداتا الحالية، ووضح المخاطر');
  const [answer, setAnswer] = useState('');
  const [loading, setLoading] = useState(false);
  const [checking, setChecking] = useState(false);
  const [meta, setMeta] = useState('');
  const [error, setError] = useState('');

  async function checkConnection() {
    setChecking(true);
    setError('');
    setMeta('');
    try {
      const status = await getApiStatus();
      setMeta(`API connected: companies=${status.companies ?? 'N/A'}, prices=${status.prices ?? 'N/A'}, metrics=${status.metrics ?? 'N/A'}, latest=${status.latest_trade_date ?? 'N/A'}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown connection error');
    } finally {
      setChecking(false);
    }
  }

  async function send() {
    setLoading(true);
    setAnswer('');
    setMeta('');
    setError('');
    try {
      const res = await chat(message, exchange, sector, symbols);
      setAnswer(res.answer);
      setMeta(`Model: ${res.model}, Ollama: ${res.used_ollama ? 'connected' : 'fallback'}${res.ollama_error ? `, error: ${res.ollama_error}` : ''}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="card ai-panel">
      <div className="section-title">AI Analyst, Qwen via Ollama</div>
      <p className="muted tiny">API base: {API_BASE}</p>
      <textarea value={message} onChange={(e) => setMessage(e.target.value)} rows={4} />
      <div className="button-row">
        <button onClick={send} disabled={loading || checking}>{loading ? 'Analyzing...' : 'Ask AI'}</button>
        <button type="button" onClick={checkConnection} disabled={loading || checking}>{checking ? 'Checking...' : 'Check API'}</button>
      </div>
      {meta ? <div className="muted tiny">{meta}</div> : null}
      {error ? <pre className="answer error-box">{error}</pre> : null}
      {answer ? <pre className="answer">{answer}</pre> : null}
      <p className="muted tiny">التحليل مبني على الداتا المتاحة، وليس ضمان ربح أو أمر شراء وبيع.</p>
    </section>
  );
}
