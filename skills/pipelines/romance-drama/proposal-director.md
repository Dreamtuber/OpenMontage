# Proposal Director — Screenplay-Led Film

Propose the source scene range, target runtime and frame format, audience, audience-facing hook, and dramatic ending. Ground the options in the same screenplay and call out any proposed dialogue or story changes for approval. The delivery promise is motion-led and requires motion. Include the intended cast, prop states, reusable locations, and the smallest sample that tests both a performance turn and a continuity join.

When proposing the US Contemporary Drama playbook (`us-contemporary-drama`), record the intended opening response, the specific sight or sound that prompts it, and the question or choice that carries the viewer into the next beat in `proposal_packet.metadata.opening_review`. Use the [opening review guide](../../../docs/us-contemporary-drama-production-review.md#opening) to keep the decision tied to the screenplay.

For this playbook, include CinAI HappyWan as an optional route when a sustained
dramatic beat would benefit from a single generation up to 45 seconds. Confirm
`happywan_cinai_video`, model `dm-happywan`, the required operation, and the
approved duration within 4–45 seconds. Read the [long scene guidance](../../film-looks/us-contemporary-drama/scene-plan.md#long-scenes-with-happywan)
before proposing it and include the long take in the approved sample scope.

Select the [genre profile and visual playbook](genre-and-style.md) separately. Read the script brief and [taste direction](../../meta/taste-direction.md) before proposing the look. Show a representative mood reference for each major look when it matters to continuity. Load the selected genre profile into `production_plan.genre_profile` and set the approved playbook name in `production_plan.playbook` when using one. Log the genre with category `pipeline_selection` and subject `Genre profile`, and log the playbook separately.

Present any genre dialogue targets with the requested acting style and long-clip approach. Record project-specific bands in `proposal_packet.metadata.romance_drama.dialogue_seconds_per_minute` when they are approved. Estimate both initial generation and selective retries. Treat the generation clip as a provider request and the final cut as an editorial decision.

Confirm spoken language and accent as separate choices. Record the approved project accent and any speaker-specific overrides in `proposal_packet.metadata.romance_drama.voice_direction` alongside the voice-reference plan. For US English use `en-US` and explicitly direct an American English accent. Carry this choice into provider prompts and the listening review. Keep the screenplay's wording and subtitle locale as independent decisions.

Run the registry preflight described in `AGENT_GUIDE.md`. Confirm the actual provider, model, operation, duration range, reference limits, aspect ratio, native audio and availability. Confirm how project-local references will reach the approved endpoint, and include any file staging in the provider decision. Check the MiniMax H3 skill and the selected tool's other declared skills. Treat an unregistered or unavailable provider requested by the user as a blocker and surface supported options for approval.

For new projects, start preflight with the manifest's `metadata.preferred_video_route`, CinAI BytePlus Seedance 2.5 Flash. Propose it as the default when available and appropriate to the approved delivery. Keep existing approved routes for resumed projects. Offer MiniMax H3 or Wan 3.0 for beats that benefit from another operation, reference contract or tested clip length, with user approval. Prefer one route for adjacent clips and review a representative join whenever the plan mixes models. See [Seedance 2.5](../../../.agents/skills/seedance-2-5/SKILL.md) and [provider routing](../../../.agents/skills/provider-model-refresh/SKILL.md).

Present both Remotion and HyperFrames when available, following `AGENT_GUIDE.md`. Also offer FFmpeg when the deliverable is a sequence of video cuts. Explain the authoring modes and how each viable path carries dialogue.

- Recommend `ffmpeg` with `composition_mode: templated` for straight cuts that use the source audio. It keeps the corresponding audio segment with each picture cut. A separately approved mix must carry the dialogue.
- For Remotion, propose `composition_mode: atelier` with an authored composition for a video-only film. Use authored audio or pass a complete dialogue mix as `audio_path`.
- For `hyperframes`, propose `composition_mode: atelier` with an authored workspace. Include source-clip dialogue or a synchronized full mix explicitly in the authored timeline.

Lock `production_plan.render_runtime`, `renderer_family` (use `cinematic-trailer` for the existing cinematic cut grammar), and `composition_mode`. Resolve music, ambience and captions. Record the shortlist and choice in `render_runtime_selection` and record the authoring mode and generation provider in the standard decision log.

Set `proposal_packet.production_plan.pipeline` to `romance-drama`. Record the approved routes in `proposal_packet.metadata.romance_drama.video_routes`, keyed by stable IDs. For each route record `tool_name`, `model`, `operation`, `duration_range_seconds` as the approved minimum and maximum, endpoint constraints and how inputs are staged. Set `default_video_route_id` to one of those IDs. Keep the directing intent, dialogue bands and sample scope in the same proposal metadata. Save the canonical proposal and decision log. Use the standard `awaiting_human` checkpoint until the treatment and runtime are approved.
