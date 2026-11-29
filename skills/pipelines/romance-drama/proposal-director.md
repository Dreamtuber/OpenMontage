# Proposal Director — Romance Drama

Propose the source scene range, target runtime and frame format, audience, audience-facing hook, and dramatic ending. Ground the options in the same screenplay and call out any proposed dialogue or story changes for approval. The delivery promise is motion-led and requires motion. Include the intended cast, prop states, reusable locations, and the smallest sample that tests both a performance turn and a continuity join.

Read the pipeline manifest's `metadata.dialogue_seconds_per_minute`. Present its targets with the requested acting style and long-clip approach for project approval. Estimate both initial generation and selective retries. Treat the generation clip as a provider request and the final cut as an editorial decision.

Run the registry preflight described in `AGENT_GUIDE.md`. Confirm the actual provider, model, operation, duration range, reference limits, aspect ratio, native audio and availability. Check the MiniMax H3 skill and the selected tool's other declared skills. Treat an unregistered or unavailable provider requested by the user as a blocker and surface supported options for approval.

Present the available render engines and authoring mode per `AGENT_GUIDE.md`. Explain how each proposed path carries the takes' dialogue through cuts and mix. Resolve music, ambience and captions and record provider, model, composition mode and runtime in the standard decision log.

Set `proposal_packet.production_plan.pipeline` to `romance-drama`. Record the agreed model/endpoint and constraints, directing intent, dialogue bands and sample scope in `proposal_packet.metadata.romance_drama`. Save the canonical proposal and decision log. Use the standard `awaiting_human` checkpoint until the treatment and runtime are approved.
