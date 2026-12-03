# Proposal Director — Screenplay-Led Film

Propose the source scene range, target runtime and frame format, audience, audience-facing hook, and dramatic ending. Ground the options in the same screenplay and call out any proposed dialogue or story changes for approval. The delivery promise is motion-led and requires motion. Include the intended cast, prop states, reusable locations, and the smallest sample that tests both a performance turn and a continuity join.

Select the [genre profile and visual playbook](genre-and-style.md) separately. Read the script brief and [taste direction](../../meta/taste-direction.md) before proposing the look. Show a representative mood reference for each major look when it matters to continuity. Load the selected genre profile into `production_plan.genre_profile` and set the approved playbook name in `production_plan.playbook` when using one. Log the genre with category `pipeline_selection` and subject `Genre profile`, and log the playbook separately.

Present any genre dialogue targets with the requested acting style and long-clip approach. Record project-specific bands in `proposal_packet.metadata.romance_drama.dialogue_seconds_per_minute` when they are approved. Estimate both initial generation and selective retries. Treat the generation clip as a provider request and the final cut as an editorial decision.

Confirm spoken language and accent as separate choices. Record the approved project accent and any speaker-specific overrides in `proposal_packet.metadata.romance_drama.voice_direction` alongside the voice-reference plan. For US English use `en-US` and explicitly direct an American English accent. Carry this choice into provider prompts and the listening review. Keep the screenplay's wording and subtitle locale as independent decisions.

Run the registry preflight described in `AGENT_GUIDE.md`. Confirm the actual provider, model, operation, duration range, reference limits, aspect ratio, native audio and availability. Confirm how project-local references will reach the approved endpoint, and include any file staging in the provider decision. Check the MiniMax H3 skill and the selected tool's other declared skills. Treat an unregistered or unavailable provider requested by the user as a blocker and surface supported options for approval.

For video generation, propose a project default and any specific routes needed for longer clips or different reference modes. Use the registry and the [provider model refresh skill](../../../.agents/skills/provider-model-refresh/SKILL.md) to compare existing MiniMax H3 and Wan 3.0 adapters. Prefer one route for adjacent clips unless the longer take or an operation requirement justifies an exception. Review a representative join whenever the approved plan mixes models. Keep provider recommendations and clips that need them visible in the proposal, including their cost and audio plan.

Present both Remotion and HyperFrames when available, following `AGENT_GUIDE.md`. Also offer FFmpeg when the deliverable is a sequence of video cuts. Explain the authoring modes and how each viable path carries dialogue.

- Recommend `ffmpeg` with `composition_mode: templated` for straight cuts that use the source audio. It keeps the corresponding audio segment with each picture cut. A separately approved mix must carry the dialogue.
- For Remotion, propose `composition_mode: atelier` with an authored composition for a video-only film. Use authored audio or pass a complete dialogue mix as `audio_path`.
- For `hyperframes`, propose `composition_mode: atelier` with an authored workspace. Include source-clip dialogue or a synchronized full mix explicitly in the authored timeline.

Lock `production_plan.render_runtime`, `renderer_family` (use `cinematic-trailer` for the existing cinematic cut grammar), and `composition_mode`. Resolve music, ambience and captions. Record the shortlist and choice in `render_runtime_selection` and record the authoring mode and generation provider in the standard decision log.

Set `proposal_packet.production_plan.pipeline` to `romance-drama`. Record the approved routes in `proposal_packet.metadata.romance_drama.video_routes`, keyed by stable IDs. For each route record `tool_name`, `model`, `operation`, endpoint constraints and how inputs are staged. Set `default_video_route_id` to one of those IDs. Keep the directing intent, dialogue bands and sample scope in the same proposal metadata. Save the canonical proposal and decision log. Use the standard `awaiting_human` checkpoint until the treatment and runtime are approved.
