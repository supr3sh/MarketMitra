export default function PrivacyPage() {
  return (
    <article className="prose prose-sm dark:prose-invert mx-auto max-w-3xl">
      <h1>Privacy Policy</h1>
      <p>
        MarketMitra is designed for self-hosting. The operator of the deployment you are using is the data controller.
        This policy describes the data the software handles by default.
      </p>

      <h2>What we store</h2>
      <ul>
        <li>Account: email, hashed password, full name, verification status.</li>
        <li>Holdings: ticker, quantity, average price, source (CSV/manual/broker).</li>
        <li>Notification preferences: enabled channels, recipient emails, phone (E.164), Telegram chat ID.</li>
        <li>Encrypted secrets: broker access tokens, Telegram bot token, LLM API keys (Fernet, AES-128).</li>
        <li>Generated alerts and read/unread status.</li>
      </ul>

      <h2>What we don't store</h2>
      <ul>
        <li>Raw passwords (only bcrypt hashes).</li>
        <li>Plaintext broker tokens or LLM keys.</li>
        <li>Your trading orders — MarketMitra never places orders.</li>
      </ul>

      <h2>Third parties</h2>
      <ul>
        <li>Yahoo Finance — for quotes and historical OHLCV.</li>
        <li>Public RSS feeds (Moneycontrol, ET, LiveMint, Business Standard) for news.</li>
        <li>Brokers you explicitly connect (Upstox, Angel One, INDmoney, Groww).</li>
        <li>Telegram (only if you set up the Telegram channel).</li>
        <li>Your chosen LLM provider (Gemini, Groq, Ollama, or none).</li>
      </ul>

      <h2>Your rights (DPDP Act 2023 / GDPR)</h2>
      <p>
        From <strong>Profile → Your data</strong> you can:
      </p>
      <ul>
        <li><strong>Export</strong> all data we hold about you as JSON.</li>
        <li><strong>Delete</strong> your account and all associated data (irreversible).</li>
      </ul>

      <h2>Security</h2>
      <p>
        Sessions are HTTP-only cookies with JWT. Sensitive secrets are encrypted with Fernet using a server-only key.
        Rate limiting is enforced on auth endpoints to mitigate brute force.
      </p>
    </article>
  );
}
