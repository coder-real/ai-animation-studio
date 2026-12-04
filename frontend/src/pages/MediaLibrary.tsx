import { MilestonePlaceholder } from "../components/MilestonePlaceholder";

const LAYOUT = `AI_ANIMATION_STUDIO/
  PROJECTS/
    <project>/
      CHARACTERS/          character bible references
      ENVIRONMENTS/        environment bible references
      EPISODE_001/
        SCRIPT/  STORYBOARD/  PROMPTS/  CONTINUITY/
        CLIPS/SCENE_001/     EP001_SC001_CL001_V001.mp4
        AUDIO/  FINAL_RENDER/  PRODUCTION_REPORT/
  SYSTEM_DATA/
    DATABASE/  ACCOUNTS/  USAGE_HISTORY/
    PRODUCTION_QUEUE/  LOGS/`;

export function MediaLibrary() {
  return (
    <>
      <MilestonePlaceholder
        milestone="Milestone 4 (assets) + 6 (clips)"
        title="Every asset local, named and traceable"
        description="Browse characters, reference images, generated clips, audio and finished episodes. Every video maps back to its prompt, generation record, provider and scene. Originals are never overwritten by edits."
        alreadyWorks="The directory contract below is created on first launch, and the database schema for generation-to-file mapping is designed in docs/DATABASE.md."
        points={[
          "Deterministic naming: EP001_SC003_CL002_V001.mp4.",
          "SHA-256 integrity verification and duplicate detection.",
          "Download resumption and interruption recovery.",
          "Separate folders for originals, intermediate renders and final exports.",
        ]}
        doc="docs/DATABASE.md §Media assets"
      />
      <div className="card mt">
        <h3>Local storage contract</h3>
        <div className="codeblock">{LAYOUT}</div>
      </div>
    </>
  );
}
