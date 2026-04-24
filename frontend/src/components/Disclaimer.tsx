/** SEBI/financial disclaimer — present in every authenticated layout per
 * the plan. Keep wording cautious; do not imply registered investment advice. */
export function Disclaimer() {
  return (
    <p className="mx-auto max-w-3xl text-center text-[11px] leading-relaxed text-muted-foreground">
      MarketMitra is <strong>not</strong> a SEBI-registered investment advisor.
      All information presented is for educational and informational purposes only.
      Stock-market investments are subject to market risks; please read all
      scheme-related documents carefully and consult a SEBI-registered advisor
      before investing.
    </p>
  );
}
