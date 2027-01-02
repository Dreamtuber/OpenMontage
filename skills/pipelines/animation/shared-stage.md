# One location, one stage

For a continuous action, author the location once. Bind shots to cameras
on that scene's timeline. A chapter can visit several locations and a
location can recur across chapters. Keep the same stage ID on a return
visit and record any change in time, wardrobe or props.

## Plan and block

- In scene plan metadata, give the location a stage ID, frame rate, frame
  range and stable object IDs. Record a location map, main axis, entrances,
  obstacles and the supporting cast's positions and facing directions.
- Set the ground plane and scale before blocking contact. Pose the actual
  joints. A seated actor needs hip support, a thigh leading to a bent knee,
  a shin and a foot contact or a deliberate gap. Include a side view.
- Write the action once on the master clock. For each intentional root
  movement, record the objects, inclusive frame window and changing channels.
  Keep stationary objects locked. Breathing, gaze and gestures belong on
  child controls. A camera change alone never moves the cast.
- In Blender use one active scene, one unique root name per actor or prop,
  and bind named cameras to timeline markers. Include a camera at the start.
  A cut changes the view of the same event. Store the editable stage, its
  blocking JSON and the review evidence under the project.

## Render and review

Use [the saved-stage operation](../../../examples/sunbird/README.md#shared-stage-workflow)
through `blender_world`. Pin the original FPS. Audit before a costly run.
Review the generated preview frames at each cut and add contact times in
`review_frames`. Include a plan view or wide reference where all actors
can be identified.

For a rolling carpet, show its source and destination. Anchor the deployed
fabric to the ground. Integrate travel against the decreasing radius. A
low tracking camera can retreat along the aisle while a second camera sees
a child clear the roll. Keep the same neighbors on both sides. Measure the
child's shoe bounds and the moving edge across the overlap, including the
landing and the moment the walker reaches that position.

Use the camera-space tracks for any cel overlays and check occlusion using
the foreground geometry. The audit checks named transforms and explicit
root visibility. It cannot establish contact, acting quality, collisions,
occlusion or the appearance of unregistered geometry. Check those in
rendered frames and [the final action review](performance-review.md).

When reusing a stage, preserve its frame numbers through edit and compose.
Use `report.json` as the cut list. Convert a Blender frame to edit seconds
with `(frame - scene_start) / fps + edit_offset`. The shot end is inclusive.
Avoid trimming away a release, footfall or reaction. Review the last frame
of each outgoing shot and the first frame of the next on the delivered MP4.
If an anchor drifts, fix the master animation first. Reaudit after changes.
