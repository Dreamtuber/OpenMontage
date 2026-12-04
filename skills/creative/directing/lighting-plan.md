# Lighting plans for screenplay-led films

Read the screenplay's consequential light cues, the approved locations and the selected look's scene-planning skill. Name what the light lets the audience see, what it leaves uncertain, and why that serves the scene. Choose the location's visible or implied sources, their world directions, quality and color. Specify the exposure detail or shadow relationship that must survive all coverage. Key, fill and back light describe roles in that relationship. [Uhlin on lighting and mise en scène](https://open.library.okstate.edu/introfilmtv/part/mise-en-scene/)

## Plan and approve

Record the approved style in `scene_plan.style_playbook`. In `scene_plan.metadata.romance_drama.lighting_states` give each condition a stable ID. Record its location-state ID, mood, named sources, exposure anchor and reserved look-reference asset ID. In `lighting_by_scene`, assign a default state to each scene in a planned location block. A brief with the same room at different story times can use a distinct location state for each context. A light changing during the same action can use a new lighting state on the same location geometry.

Put the sources on the annotated overhead or set notes relative to fixed landmarks. Compare the master, reverses and inserts through their named cameras. Screen-left and screen-right may change across reverses. Keep the apparent world source in the expected place. A camera-specific bounce or flag can serve the performance while preserving the source relationship agreed for the scene.

Set a shot's optional `lighting_state_id` for an intentional change at a cut. For a change within the shot, record `lighting_change.state_id`, `at_seconds` from the generation clip start, and the cue. The state carries forward to later shots of that scene in the same location block, including across generation clips. Review the opening condition and any explicit overrides against the intended story action.

## Work an example

Two people talk at a kitchen table. A doorway fixture lights the room at the start. One turns it off after a difficult admission, leaving the cold courtyard window as the main source. Name the initial and resulting lighting states and keep the table, chairs and actors in the same location state. A clip that changes at second 17 can use:

```json
{
  "lighting_state_id": "fixture-on",
  "lighting_change": {
    "state_id": "courtyard-only",
    "at_seconds": 17,
    "cue": "She presses the switch after the last word"
  }
}
```

Before the asset review, register the look image and separate project image files for each camera and lighting-state pair. For a change in one shot, show both conditions through that camera. In `asset_manifest.metadata.lighting_reviews`, key the records by lighting state, enter `camera_refs` as a camera-view-ID to image-asset-ID map, and write `notes` describing what was reviewed. Check readable faces, source direction, retained shadow detail and the exposure or color changes specified by the plan. Inspect the representative video join for the same cues before batching. A different approved look or a revised scene plan returns the relevant downstream stages to review.

The pending asset checkpoint records the approved scene-plan version and a fingerprint of each image. Present the comparison again when the scene plan or the reviewed files change. For typed film resume, call `get_next_stage(pipeline_dir, project_name, "romance-drama")` so a stale lighting review is surfaced.
