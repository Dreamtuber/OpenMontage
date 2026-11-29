# Scene Director — Romance Drama

Keep the canonical `scene_plan.scenes` ordered in final timeline time. In `scene_plan.metadata.romance_drama`, map those scenes to reusable location states, contiguous blocks and generation clips.

## Location continuity

- Define each physical place with a stable `location_id`. Use distinct location-state keys for meaningful changes such as night lighting or a room rearrangement. Describe stable doors, furniture, practical lights, movement paths and the action axis in `anchors`.
- Group consecutive scenes sharing one continuous place and setup into a block. Blocks may span several minutes. Start a new block for a jump in story time, a changed layout, or a move to a different place. A later return can reuse a previously approved location state and its camera views.
- Give major setups persistent IDs in `camera_views`. Reserve asset IDs for the matching location still and, as needed, the geometry reference, Blender file and panorama. List camera name and focal length when known. Each shot selects a view belonging to its block's location state.
- Track who enters or leaves, where people look or stand, and which wardrobe and prop states apply at each cut. At a physical transition, describe entry and exit states and tie the change to the story action. Plan a cutaway only where it carries information or an active reaction, such as a hand loosening around a phone after a threat.

## Generation clips

- Prefer the long end of the approved endpoint for a coherent dramatic unit. For H3, start by evaluating **12–15 seconds** when the beat warrants it and the endpoint supports it. Put a speaking angle, reverse or reaction, and a story-relevant B-roll insert in the same clip when the speaking flow, location and action fit. A long uninterrupted performance can also use one shot. Use a shorter job if a single beat needs less time, reference limits are tight, an action is complex, or the tested model drops dialogue or continuity.
- Verify durations and media limits with the exact route. MiniMax direct, fal and other gateways can differ. Consult the chosen tool and the [MiniMax reference guide](https://github.com/MiniMax-AI/MiniMax-H3/blob/main/.agents/skills/h3-prompt-writing/references/ref-en.txt). Keep one clip in one block. Plan clip-local start and end seconds for every ordered shot, while canonical scene start/end fields describe intended final timeline positions. Include performance, pause and trim space in the requested duration.
- For each shot, record its canonical scene ID, type, camera view, and explicit media roles in `references`. The view supplies the matching location image. Give other references narrow responsibilities such as face, wardrobe or current prop state. If both the intact and broken states appear in one generation, label the exact shot/time at which each applies and name the triggering action. Keep clips within the selected route's usable reference count.

Before the scene-plan checkpoint, resolve scene, block and camera IDs. Check that each clip's shot times increase, have positive spans and stay within the requested duration. Check that shots map to scenes from their own block, the coverage fits the approved dialogue, and each major asset state has a planned reference. Present the plan and estimated job durations for approval.
