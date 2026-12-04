import { MilestonePlaceholder } from "../components/MilestonePlaceholder";

export function AIStudio() {
  return (
    <MilestonePlaceholder
      milestone="Milestone 3"
      title="One conversational director for your whole studio"
      description="The AI Studio is the single chat interface where you delegate entire productions — “Produce Episode 1, about 10 minutes, using the established characters and style.” The orchestrator interprets the instruction, plans the episode and delegates to specialised agents."
      alreadyWorks="The reasoning-connector interface and a mock reasoning provider are live — register one under Accounts and run its connection test. Real Arena and Claude connectors land in Milestone 2, the orchestrator in Milestone 3."
      points={[
        "Persistent conversations with project context (SQLite, not chat history alone).",
        "Agent registry: Story, Director, Continuity, Generation, Credit & Scheduling, Production Manager.",
        "Structured task delegation with schema-validated results — never free-text-only state.",
        "Provider-independent orchestrator: swap Arena ↔ Claude without touching production logic.",
        "Human control: pause, approve, reject or regenerate at every stage.",
      ]}
      doc="docs/ARCHITECTURE.md §Orchestration"
    />
  );
}
