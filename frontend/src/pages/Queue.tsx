import { MilestonePlaceholder } from "../components/MilestonePlaceholder";
import { Badge } from "../components/ui";

const STATUSES = [
  "Draft", "Approved", "Queued", "Submitted", "Generating", "Completed",
  "Downloading", "Verified", "Failed", "Needs review", "Paused",
];

export function Queue() {
  return (
    <>
      <MilestonePlaceholder
        milestone="Milestones 6 + 8"
        title="Persistent, provider-aware generation queue"
        description="Every clip becomes an independent job record that survives restarts. The scheduler submits within provider capacity, enforces clip dependencies (previous-frame references), retries with bounded policies, and pauses safely when credits run out."
        alreadyWorks="The mock video connector already implements the full submit → poll → download contract, quota exhaustion, generation failure and download-retry semantics — proven by the backend test suite (49 tests)."
        points={[
          "Download failures retry the download — never silently regenerate.",
          "Quota exhaustion pauses the queue and resumes on verified capacity.",
          "Configurable concurrency with provider rate-limit awareness.",
          "Crash recovery: unfinished jobs resume from the SQLite ledger.",
        ]}
        doc="docs/ARCHITECTURE.md §Production engine"
      />
      <div className="card mt">
        <h3>Job lifecycle (contract already tested)</h3>
        <div className="row wrap" style={{ gap: 6 }}>
          {STATUSES.map((status) => (
            <Badge key={status}>{status}</Badge>
          ))}
        </div>
      </div>
    </>
  );
}
