# Asset Director — Romance Drama

Use the approved scene plan and locked tool choices. Create or reuse reference assets before generating picture. Keep originals, approved references, Blender files, media outputs and review records under the project directory. Work in the dependency order base asset, required states, camera views, then takes.

## Preserve identity and state

1. Register each original in `asset_manifest.assets` with a stable ID and its own file. For reusable characters, props and locations set `continuity.entity_id`, `entity_type`, `state`, and `revision`. An original has no parent.
2. For a derived state or revised reference, create a new ID and file, keep the same entity ID, and pin `parent_asset_id` to the exact approved source revision. Set `change` and `preserve`. For an on-screen event, add `trigger_scene_id` and carry its state into later shots until a script action changes it. A new revision of the same state keeps the state key. A story change receives its own state key.
3. A lead's clean costume can parent a stained variant, which can parent a torn-and-stained variant. A phone with an intact screen can parent its cracked version. Keep matching face, garment construction, phone case, scale and invariant details. Retain approved parent files and their provenance. New generations use the pinned version and require a fresh check if it changes.
4. Check lineage IDs and paths before spending. Each parent exists, belongs to the same entity, and traces to a root without cycles. Inspect the expected change and preserved details side by side. Select states based on story order, even when jobs run out of order.

## Build location references

Open the existing Blender file for the location when a new view is needed. Keep the approved geometry and layout, place the planned camera at the exact position, height, bearing and lens, and save the named camera as an approved location revision. Export the matching perspective with `blender_world` operation `render_camera_view`, passing the saved `blend_path`, `camera_name`, and a new project-local PNG `output_path`. Pass `frame` for a timed pose or lighting cue. A clay render can anchor contact, occlusion and geometry for a finished reference image. Compare the finished still to the geometry and approved look. Record the Blender file, camera and exports in the location pack and asset manifest. A 360° panorama is optional for reviewing the set and extracting headings from the same camera position. Render a new perspective from Blender for a displaced or height-changed camera. If no 3D source is available, ground the new view in the approved set references and verify landmarks and contact before using it.

## Generate and inspect

- Obtain review of the chosen reference images and a representative clip before committing to paid batch work, following the approved sample policy. Bind exact revisions to each shot and pin input order per generation. Use the provider's actual reference labels. State what each file controls, where it applies, and what appears on screen. Explain the cut timing, line assignment and any continuous dialogue across angles or B-roll.
- Use a prior accepted frame or motion excerpt for continuation if the selected route supports it and the pose, action and camera logic warrant it. Inspect endpoint support separately for true first/last-frame conditioning and multi-reference mode. Send references only for the planned shots and check their combined limits.
- Review each take for likeness, wardrobe, geography, contact and prop count/state. Listen for correct words, speaker assignment, lip sync, emotional delivery, coherent ambience and dialogue across cuts. Compare adjacent takes at the actual edit points. Preserve rejected takes and reasons when rerunning a job. Publish the selected results and update progress after each completed unit.

Write an asset entry for each take and link it to a canonical scene in `scene_id`. Map each planned clip ID to its selected video asset and the ordered input asset IDs in `asset_manifest.metadata.romance_drama.selected_takes`. Verify that all referenced media are present in the manifest and on disk, then present the assets at the human approval checkpoint.
