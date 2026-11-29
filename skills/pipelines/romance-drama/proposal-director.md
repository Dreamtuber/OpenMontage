# Proposal Director — Romance Drama

Propose the source scene range, target runtime and frame format, audience, audience-facing hook, and dramatic ending. Ground the options in the same screenplay and call out any proposed dialogue or story changes for approval. The delivery promise is motion-led and requires motion. Include the intended cast, prop states, reusable locations, and the smallest sample that tests both a performance turn and a continuity join.

Read the pipeline manifest's `metadata.dialogue_seconds_per_minute`. Present its targets with the requested acting style and long-clip approach for project approval. Estimate both initial generation and selective retries. Treat the generation clip as a provider request and the final cut as an editorial decision.

Run the registry preflight described in `AGENT_GUIDE.md`. Confirm the actual provider, model, operation, duration range, reference limits, aspect ratio, native audio and availability. Confirm how project-local references will reach the approved endpoint, and include any file staging in the provider decision. Check the MiniMax H3 skill and the selected tool's other declared skills. Treat an unregistered or unavailable provider requested by the user as a blocker and surface supported options for approval.

Present both Remotion and HyperFrames when available, following `AGENT_GUIDE.md`. Also offer FFmpeg when the deliverable is a sequence of video cuts. Explain the authoring modes and how each viable path carries dialogue.

- Recommend `ffmpeg` for straight cuts that use the source audio. It keeps the corresponding audio segment with each picture cut. A separately approved mix must carry the dialogue.
- For Remotion, propose an authored composition for a video-only film. Stock cinematic clips mute their audio, and the stock route can fall through to FFmpeg if Remotion becomes unavailable. Use authored audio or pass a complete dialogue mix as `audio_path` on the Remotion path.
- For `hyperframes`, author timed dialogue audio in the workspace. Stock clip markup mutes source videos. Include source-clip dialogue or a synchronized full mix explicitly in the authored timeline.

Lock `production_plan.render_runtime`, `renderer_family` (use `cinematic-trailer` for the existing cinematic cut grammar), and `composition_mode`. Resolve music, ambience and captions. Record the shortlist and choice in `render_runtime_selection` and record the authoring mode and generation provider in the standard decision log.

Set `proposal_packet.production_plan.pipeline` to `romance-drama`. Record the agreed model/endpoint and constraints, directing intent, dialogue bands and sample scope in `proposal_packet.metadata.romance_drama`. Save the canonical proposal and decision log. Use the standard `awaiting_human` checkpoint until the treatment and runtime are approved.
