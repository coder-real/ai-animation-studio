import { MilestonePlaceholder } from "../components/MilestonePlaceholder";
import { ConfidenceBadge } from "../components/ui";

export function Credits() {
  return (
    <>
      <MilestonePlaceholder
        milestone="Milestone 8"
        title="Credit & usage ledger — no invented balances"
        description="A central ledger records usage per provider and account, always distinguishing verified provider data from local estimates. Different providers use different billing systems; the studio never merges them into a fictional universal currency."
        alreadyWorks="Mock connections already return usage snapshots labelled ESTIMATED (see Accounts → Usage). The confidence contract below is enforced by the API schema today."
        points={[
          "Confirmed: retrieved directly from the provider (e.g. Cloud quotas).",
          "Estimated: computed from known starting balances and recorded consumption.",
          "Unknown: the provider does not expose it — shown honestly as unknown.",
          "Renewal monitoring and automatic resume when capacity returns.",
          "No account rotation or limit evasion — provider terms are respected.",
        ]}
        doc="docs/INTEGRATIONS.md §Usage visibility"
      />
      <div className="card mt">
        <h3>Confidence labels used everywhere</h3>
        <div className="row" style={{ gap: 8 }}>
          <ConfidenceBadge confidence="confirmed" />
          <ConfidenceBadge confidence="estimated" />
          <ConfidenceBadge confidence="unknown" />
        </div>
      </div>
    </>
  );
}
