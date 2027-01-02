# Drawn characters in a 3D set

Use this workflow when the production chooses full-body 2D animation on a
saved Blender location. Preserve any other approved treatment. Keep an
untouched copy of the master stage. Store each production's artwork, clean
plates, edit, calibration and renders under its project.

## Before building the shot

- Choose a visual reference for a full body, a hand holding a prop and a
  reaction. Compare a short sample against the prior cut with matching
  dialogue, timing and camera when possible. Record any framing changes.
- Use [one stage per location](shared-stage.md). Give each person a root
  with stable identity and facing. Record a shot's viewpoint and which
  bystanders are in front of, behind or outside the action. Into a reverse
  view carry the same neighbors, clothing, prop hand and gaze target.
- Sketch the action in contact poses. For sitting, mark seat, hips, knees,
  heels and the near thigh in the same coordinate space. For a reach,
  record shoulder, elbow, wrist and grip. For a jump mark preparation,
  takeoff, peak, clearance, landing and recovery. Decide where the audience
  should look on each cut.

## Layers and tracking

1. Save a separate render copy. Retain the empty roots and the tracking
   targets. Disable the character meshes and collection instances that
   the drawings replace. Inspect a frame without artwork for stray knees,
   shoes, faces or orphaned shadows. Retain a shadow only when the final
   foot meets it. Capture an alpha pass for foreground furniture or props.
2. Run `blender_world` with `render_stage`. Include the relevant roots,
   shoe markers and grip targets in `stage_spec.tracks`. Review the cut
   previews before committing to a long render. Use the projection in
   each record of `poses.jsonl` on the same frame as its PNG. Apply final
   cropping to the entire composite. A single flat plate can support a
   crop. Camera translation with parallax needs the moving set pass.
3. Draw back to front, with separate layers for hair, facial features,
   clothes, limbs and props. Use drawn front, three-quarter, side and
   rear poses as needed. Place a held coin between the fingers behind it
   and the thumb in front. Give the coin exactly one owner at release.
   Cut to its motion, track its arc and show the receiving palm before
   impact. A bench can cover background legs while its seat supports
   the foreground actor.
4. Project moving contact points with the [motion helpers](../../../examples/sunbird/README.md#full-body-cel-motion).
   Keep depth for sorting. A single depth per actor cannot resolve
   intersecting arms or a carpet passing underneath a jump. Use separate
   masks, layer splits or explicit draw order at those frames.

## Motion and delivery

- Initiate a look with the eyes, then turn the head and shoulders with
  delays chosen for the performance. Animate a purposeful hold, gesture
  and recovery. Do not apply continuous oscillation to every joint.
- Advance walk phase with distance, including a retreat. During foot
  contact preserve the projected floor point. At a stop, finish the last
  step before settling the body. Test the shoe against a fixed floor mark.
- Keep a bend direction for each elbow. Use the projected contact
  point in the arm's local coordinates. If it is unreachable, change
  the pose. Verify the actual hand on the moving handle at the start,
  middle and release. Change hand artwork as the grip opens.
- Preview a crowd at normal speed. Stagger eye lines and reaction onsets.
  Check that speaker and listener remain legible within the group.
- Recheck both sides of every cut in the encoded video. Compare frame
  count, voice timing and captions against the approved edit. Follow the
  [performance review](performance-review.md). Transform checks alone
  cannot judge anatomy, silhouettes, shadow contact or acting.
