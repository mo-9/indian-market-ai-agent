import './globals.css';
import Link from 'next/link';

export const metadata = {
  title: 'Indian Market AI Dashboard',
  description: 'NSE and BSE stock analytics with Qwen via Ollama',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header className="topbar">
          <Link href="/" className="brand"><span className="brand-mark">₹</span><span>Indian Market AI</span></Link>
          <nav>
            <Link href="/">Dashboard</Link>
            <Link href="/?exchange=NSE&period=1Y">NSE</Link>
            <Link href="/?exchange=BSE&period=1Y">BSE</Link>
            <Link href="/ai">AI Chat</Link>
          </nav>
        </header>
        <main className="container">{children}</main>
      </body>
    </html>
  );
}
