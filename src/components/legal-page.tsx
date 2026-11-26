import Link from "next/link";
import type { ReactNode } from "react";

export function LegalPage({ eyebrow, title, intro, children }: { eyebrow: string; title: string; intro: string; children: ReactNode }) {
  return (
    <main className="legal-shell">
      <header className="legal-topbar">
        <Link className="brand" href="/"><span className="brand-mark" aria-hidden="true"><svg viewBox="0 0 20 20"><path d="M5 3.5 16 10 5 16.5V3.5Z" fill="currentColor" /></svg></span><span>awrlod</span></Link>
        <Link className="legal-back" href="/">← Back to Awrlod</Link>
      </header>
      <article className="legal-document">
        <span className="section-kicker">{eyebrow}</span>
        <h1>{title}</h1>
        <p className="legal-intro">{intro}</p>
        <p className="legal-updated">Last updated: November 26, 2026</p>
        <div className="legal-body">{children}</div>
      </article>
      <footer className="legal-footer">
        <span>© {new Date().getFullYear()} Awrlod</span>
        <nav aria-label="Legal navigation"><Link href="/privacy">Privacy</Link><Link href="/terms">Terms</Link><Link href="/support">Support</Link></nav>
      </footer>
    </main>
  );
}
