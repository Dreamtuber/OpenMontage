# Compose Director — Romance Drama

Read the [cinematic compose director](../cinematic/compose-director.md) for the shared grade, audio and render-report checks. Call `video_compose` with `operation: render`, the approved proposal, `scene_plan.scenes` as the `scene_plan` input, edit decisions, asset manifest and an explicit project output path. The edit decisions carry the locked `render_runtime`, `renderer_family`, `composition_mode` and delivery promise. Resolve project-relative media before rendering. Run from the project directory with OpenMontage importable, or pass a transient copy of the asset manifest with verified absolute media paths. Keep the persisted paths project-relative.

- **FFmpeg** trims the native audio with each video cut. Supply `audio_path` only for an approved full mix that includes the timeline dialogue and ambience.
- **Remotion** uses the approved authored workspace for video-only films. Verify that the authored composition includes dialogue or pass a complete `audio_path` mix for muxing.
- **HyperFrames** uses the approved authored workspace with its dialogue and room tone explicitly timed in the composition. The render wrapper does not apply `audio_path` on this route.

Verify both streams, subtitle timing when applicable, intelligibility and the strongest performance beats. Spot-check cross-angle speech and prop state at cut boundaries. Record render and audio review findings in the canonical `render_report` and `final_review`.
