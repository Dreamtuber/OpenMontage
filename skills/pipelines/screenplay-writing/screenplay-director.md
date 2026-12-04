# Screenplay Writer

Read the approved writing brief and outline, the rough source, the relevant [audience profile](audience-research.md), and applicable genre craft instructions. Use the project's approved writing pace. Read previous approved episode content and continuity before writing a later episode. Work in scene groups. Revise only the scenes affected by new decisions and review their neighbours.

For each scene, give the viewer a place and time, record a stable scene ID and its outline beat IDs, then write playable action, dialogue and any story-significant sound. Make a character's choice, hesitation or response visible. Give speakers distinct vocabulary, rhythm and evasions. Use motivated silence or necessary voice-over where it suits the brief. Communicate crucial visual or sound information while leaving angles, shot lengths and generation settings to later production.

Use the optional scene `lighting_cue` for a change or condition the story needs the audience to see, such as a corridor becoming dark when a character lowers a lantern. The exported scene text carries that cue into the director's lighting plan.

Write a `screenplay` artifact with the approved episode titles, entry and exit states, and a numbered sequence of scenes. Keep scene, action, sound and line IDs stable. Use `seconds` for additional elapsed screen time per block. Time audible dialogue at performance pace and include actions, pauses, looks and silence. For an overlapping sound, set its additional time to zero and say in the sound text what it plays under. Give every scene positive duration.

After drafting, read the full episode in order. Review causal links, speaker identity, audience knowledge, continuity, tone and the estimated runtime. Report the difference from target and which material could be compressed or held. Use a ten-percent runtime tolerance for this workflow's approval check and record an explicitly approved exception in `runtime_deviation_reason`. In series mode, compare the end of one episode and the start of the next. A draft with a partial episode set can be presented as awaiting human review. Complete the stage after the requested episode set is written and approved.

Use the [screenplay guide](guide.md) to export the approved episode for the film pipeline. Markdown is the readable screenplay. The timed production export carries the same scene, line and speaker IDs to the existing script handoff.
