# Reviewing animated action and dialogue

Use this review for character performances, physical interactions and narrated
reactions, including preview clips. Start with the actual script lines, the
approved style frames and the intended viewing size.

## Before building the shot

Record the action in `scene_plan.metadata.performance_beats`. Each entry names
a scene, its cue, what must be visible, the action phases in seconds on the
edit timeline and the expected result. Cover the first frame, each change of
contact or direction, the peak, and the settled pose. When a shot spans cuts,
include the last frame before each edit and the first frame after it.

This example follows a coin toss at 60 fps.

```json
{
  "scene_id": "toss",
  "cue": "A penny flips into his palm",
  "visible": "Thumb and index grip, rim, both distinct faces, receiving hand",
  "phases": [
    {"seconds": 18.983333, "expect": "Pinched rim, wrist and whole coin visible"},
    {"seconds": 19.0, "expect": "Release from the same hand position"},
    {"seconds": 19.77, "expect": "Rim edge-on in the air"},
    {"seconds": 20.1, "expect": "Reverse face in focus"},
    {"seconds": 21.7, "expect": "Single coin rests on the open hand"}
  ]
}
```

- For a crowd reaction, specify a visible count or depth of rows, their gaze
  target, staggered head, mouth and shoulder movement, and where the laugh or
  gasp lands. Include the listener or the object of the reaction in a setup
  or reverse angle. Count readable faces in the shot, even when the scene
  contains hundreds of extras.
- On a shared set, trace the route from above. Mark obstacles, clearances,
  ground contact, screen direction and the final resting point. Check the
  full swept path of wide or articulated objects. A roll must unwind from
  its anchor, shrink, and leave the deployed pattern fixed to the ground.
- Compare a wide environment frame and an actor close-up against the approved
  visual reference. Check foliage silhouettes, shadow separation, wardrobe
  details, skin tones and line contrast after grading.
- Record each speaker's apparent age, part, vocal energy and voice ID.
  Audition an actual line per distinct role with adjacent dialogue. Check
  pace, intelligibility, breath and noise after timing and mixing.
- For a reaction driven by dialogue, [check the vocal contrast](../../meta/voice-performance-director.md#direct-character-dialogue-in-context)
  on the final mix. Listen across the setup, line and reaction. Mark the
  scene `revise` if the delivery contradicts the setup, a tag is spoken,
  a word is unclear or the effect masks the following line.

## Review the opening as a story

For a narrative first minute, identify the question raised by the opening
image. Show evidence for the premise early, let a character do something
unexpected, and make the personal stakes clear. By the end of the preview
the viewer should understand what the character wants and what threatens
it. Use these as story checks. The timing depends on the performance.

Write the new information each shot supplies in the edit notes. Review the
longest uninterrupted views first, including those with continuous camera
motion. Keep a hold when the audience needs time to read a reaction or
anticipate a result. When the narration moves ahead of the picture, cut on
the change in meaning. For example, show the approach wide, the mechanical
contact close, then the observer whose reaction changes what it means.
Preserve travel direction, gaze and the action phase across each cut.

For physical comedy, establish the collision course, show the instant the
character notices, then frame the obstacle and the whole evasive action
together. Hold the landing long enough to see where both feet end up.
Review once muted for clarity and once with sound for timing. Log what
changed in the edit and reserve claims about retention for audience data.

## Review faces in motion

Before the first batch, compare the cast to the approved style images at a
similar face size and angle. For each lead, save a neutral pose, a strong
reaction and a speaking pose. Include a three-quarter view. Identify each
character by the silhouette, facial proportions and expression even with
the costume cropped out. Record the reference, eye shape, brow position,
mouth shape, contour weight and shadow boundaries in the review notes.

- Mark who or what each actor sees. Inspect both eyes before and after a
  glance. The far eye should follow the head turn and foreshorten. Keep
  highlights on the lit side of both eyes. Clip them to the visible iris.
- Sample the opening, halfway point, closure and reopening of a blink.
  Move the lids over the iris. Reject flattened pupils, visible highlights
  through a closed lid, crossing outlines and brows drawn over hats.
- Compare jaw and mouth shapes to stressed syllables, silence and reaction
  holds. Check that facial hair and accessories leave the acting readable.
- Review near and far faces, including defocused faces behind props. Match
  the same character across adjacent angles. Check the layer order at every
  hand, prop and hair overlap. Look for stray outlines along the chin.
- When replacing a whole head, render a clean background with the source
  head and its accessories hidden. Check the projected outline against
  that background on every angle, especially at the extremes of a turn.
  Review the hairline, eyebrows, glasses and moustache in a head-centered
  crop. In the full frame, check the intended headroom, jaw contact with
  the neck and clearance around the collar through the last frame of the shot.
- Record timestamps and evidence from the exported clip. Mark broken
  occlusion, inconsistent identity or ambiguous gaze as `revise`, then
  recheck the corrected shot and both cuts.

The [optional cel face example](../../../examples/sunbird/README.md#optional-facial-animation)
provides a starting point for projects using projected facial features.

## Before the full render

For a held prop, pose the limb from shoulder to wrist and articulate the
fingers around the grip. Anchor the grip and prop to the same hand transform.
Check the thumb on the opposing side, the count and bend of visible fingers
and the separation of skin, clothing and object in motion. Carry the evaluated
world position and orientation through release. During flight inspect the
arc, rotation, impact, support surface and rest. Use an insert if the action
is too small to read. Verify the camera follows the subject through the
entire range, including its outer edges. Project landmark bounds on every
frame for small moving subjects and check for occlusion in the render.

For keyed camera rotations, keep neighboring quaternions in the same
hemisphere. Check interpolated frames between keys for unintended rolls.

## Before delivery

Run `frame_sampler` with `strategy: timestamps` on the assembled MP4 using the
phase times. Keep the frames under the project's assets directory. Match each
returned timestamp to its requested phase and inspect at readable size. A
missing frame requires investigation. Scrub the full interaction at reduced
speed as well as watching it in real time with sound. Check that the edit
contains the intended takes and that no character disappears between cuts.

For a constant-rate Blender export, run the [cut check](../../../examples/sunbird/README.md#check-the-exported-camera-motion) with the planned edit frames. Inspect unexplained
changes and their neighboring frames, including single-frame flashes.

In `final_review.metadata.performance_beats`, record the frame paths, observed
results and any corrections per scene. Mark unresolved clipping, wrong voice,
hidden reactions, impossible traversals or unreadable actions as `revise`.
Recheck affected phases and neighboring cuts on the new export. Duration,
contrast and frame counts alone cannot establish acting or physical contact.
