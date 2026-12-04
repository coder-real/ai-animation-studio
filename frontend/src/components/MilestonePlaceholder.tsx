import { Badge } from "./ui";
import { Icon } from "./Icons";

/**
 * Honest placeholder for screens whose engine lands in a later milestone.
 * These pages never fake functionality — they state exactly what is coming,
 * what already works, and where the design is documented.
 */
export function MilestonePlaceholder({
  milestone,
  title,
  description,
  points,
  alreadyWorks,
  doc,
}: {
  milestone: string;
  title: string;
  description: string;
  points: string[];
  alreadyWorks?: string;
  doc: string;
}) {
  return (
    <>
      <div className="milestone-hero">
        <Badge tone="violet">
          <Icon name="spark" size={12} /> Arrives in {milestone}
        </Badge>
        <h2>{title}</h2>
        <p>{description}</p>
        {alreadyWorks && (
          <p>
            <b style={{ color: "var(--green)" }}>Already working today:</b> {alreadyWorks}
          </p>
        )}
        <ul className="milestone-points">
          {points.map((point) => (
            <li key={point}>{point}</li>
          ))}
        </ul>
      </div>
      <p className="faint small mt">
        Design reference: <code>{doc}</code> in the repository. This screen is intentionally not
        simulated — the blueprint requires real functionality, delivered milestone by milestone.
      </p>
    </>
  );
}
