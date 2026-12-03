# Compose Director — Screenplay-Led Film

Read the [cinematic compose director](../cinematic/compose-director.md) for the shared grade, audio and render-report checks. Call `video_compose` with `operation: render`, the approved proposal, `scene_plan.scenes` as the `scene_plan` input, edit decisions, asset manifest and an explicit project output path. The edit decisions carry the locked `render_runtime`, `renderer_family`, `composition_mode` and delivery promise. Resolve project-relative media before rendering. Run from the project directory with OpenMontage importable, or pass a transient copy of the asset manifest with verified absolute media paths. Keep the persisted paths project-relative.

- **FFmpeg** trims the native audio with each video cut. Supply `audio_path` only for an approved full mix that includes the timeline dialogue and ambience.
- **Remotion** renders the approved authored composition in `atelier` mode. In `edit_decisions.bespoke`, set `entry`, `composition_id` and the approved `art_direction`. Verify that the composition includes dialogue or pass a complete `audio_path` mix for muxing.
- **HyperFrames** renders the existing composition in `atelier` mode. Pass `workspace_path` pointing to the authored HTML workspace and time its dialogue and room tone in the composition.

Verify both streams, subtitle timing when applicable, intelligibility and the strongest performance beats. Spot-check cross-angle speech and prop state at cut boundaries. Record render and audio review findings in the canonical `render_report` and `final_review`.
