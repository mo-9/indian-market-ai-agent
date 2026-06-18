import AiPanel from '@/components/AiPanel';

export default function AiPage() {
  return (
    <div className="page-stack narrow">
      <section className="hero small-hero">
        <p className="eyebrow">Qwen3.5 4B through Ollama</p>
        <h1>Talk to your market analyst</h1>
        <p className="hero-text">
          Ask about NSE, BSE, sectors, strongest stocks, lower-risk watchlists, or comparisons. The backend injects current metrics from the database into the model prompt.
        </p>
      </section>
      <AiPanel />
    </div>
  );
}
