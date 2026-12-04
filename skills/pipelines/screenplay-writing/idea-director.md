# Screenplay Writing Brief Director

Start with the user's rough screenplay, outline, premise, or reference material. Save or identify the exact source draft. Separate what the user has established, what they want to preserve, proposed additions, and deliberate unknowns. For reference works, identify the desired effect and develop an original scene or conflict that achieves it. Select a writing scope and state any assumptions with the brief.

Use one episode by default. Choose series mode only when requested, and agree on the number of episodes in this writing run. Use the requested runtime per film or episode. For a 20–60 minute project, define the promised dramatic experience and overall shape before estimating scene counts.

Read [audience research](audience-research.md). Define the intended market, dialogue language, viewer motivation, viewing context, and any content boundaries. Validate uncertain claims with dated evidence or label them as hypotheses. Select an audience profile as guidance and state how it changes this brief. Keep genre, audience and visual playbook as independent choices.

Save the existing `brief` with the rough input or its project reference in `metadata.screenwriting.source`. Record the genre, audience, any locked elements, and the requested scope. Use the top-level `target_duration_seconds` as the per-episode target. The [screenplay guide](guide.md) shows the fields. Present the brief at its approval checkpoint.

The downstream video proposal owns `render_runtime` and provider choices. When preparing that proposal later, present both `remotion` and `hyperframes` when available, as required by the normal video workflow.
