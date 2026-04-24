export default function TermsPage() {
  return (
    <article className="prose prose-sm dark:prose-invert mx-auto max-w-3xl">
      <h1>Terms of Service</h1>
      <p>
        MarketMitra is a free, open-source tool for personal use. By using it you agree to the terms below.
      </p>
      <h2>1. Not investment advice</h2>
      <p>
        MarketMitra provides educational analysis based on public market data, news and rule-based heuristics. It is
        <strong> not registered with SEBI as an investment advisor</strong>. Nothing in this product constitutes financial
        advice. Always do your own research and consult a SEBI-registered advisor before investing.
      </p>
      <h2>2. No warranty</h2>
      <p>
        The software is provided "as is", without warranty of any kind. The maintainers are not liable for any losses
        arising from use of the product or its outputs.
      </p>
      <h2>3. Data sources</h2>
      <p>
        Quote data is fetched from public sources (e.g. Yahoo Finance) which may be delayed or inaccurate. News is
        aggregated from publicly available RSS feeds. Each article remains the property of its publisher.
      </p>
      <h2>4. Acceptable use</h2>
      <p>
        Don't use MarketMitra to spam, scrape, or violate any third-party terms (including broker terms). You are
        responsible for compliance with your broker's API terms.
      </p>
      <h2>5. Open source</h2>
      <p>
        MarketMitra is licensed under MIT. See the project repository for the full license.
      </p>
    </article>
  );
}
