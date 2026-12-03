# From a rough script to an approved screenplay

Choose pipeline `screenplay-writing` for an idea, a rough draft, or inspiration from a story. The three approval points cover the audience and scope, the outline, and the detailed screenplay. A project can stop at the written deliverables. The film pipeline takes the approved episode as its script source.

## Configure the writing run

Use the normal `brief` and its `target_duration_seconds` field. Add this to its metadata as a starting example:

```json
{
  "screenwriting": {
    "source": "inputs/rough-draft.md",
    "genre": "romance-drama",
    "audience": {
      "profile": "us-relationship-drama",
      "market": "US",
      "language": "en-US",
      "viewer_motivation": "An intimate story about rebuilding trust",
      "viewing_context": "One 25-minute viewing session"
    }
  }
}
```

Omitting `mode` and `episode_count` selects a single episode. For a series, set `mode: "series"` and choose an `episode_count` of at least two. The outline covers that writing run. Drafts can be reviewed in episode order. Completion approves the selected set. When the source gives visual references, carry forward the intended effect and record any creative additions with the outline.

Select a profile from the [audience guide](audience-research.md) or use `custom` and fill in the audience for this project. Add `audience_skill` to the writing settings to use a project Markdown file such as `skills/my-audience.md`. The stage agent reads the approved file alongside standard writing guidance. Keep findings tied to their source and on-screen choices tied to their beat.

## Export for video production

From the repository root, after approval of the writing stages:

```sh
python -m lib.screenplay_writing projects/my-film --episode 1 > projects/my-film/artifacts/screenplay-01.md
python -m lib.screenplay_writing projects/my-film --episode 1 --format script > projects/my-film/artifacts/screenplay-01-script.json
```

Create a film project from the Markdown as its screenplay source. Give its Script Director the accompanying JSON for the matching scene IDs, dialogue timings, and line IDs. The film proposal owns model selection and production style. The exported times are estimates based on the screenplay's action, dialogue and pauses. Refine them in the film workflow while preserving the approved lines. Export the specific episode again after approved changes.
