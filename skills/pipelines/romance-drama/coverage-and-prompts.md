# Screenplay-led film coverage and prompts

Read this in scene planning and asset generation alongside the corresponding stage director. Use the approved script as the handoff from writing, and use the shot plan and reference revisions as the source for each clip. See [framing and coverage](../../creative/directing/framing-and-coverage.md) for size, framing and shot purpose, [camera angles](../../creative/directing/camera-angles.md) for reproducible setups, and the [video prompting guide](../../creative/video-gen-prompting.md) for vocabulary.

## Direct the scene

1. Mark the shift in the relationship and the visible moment that earns it. Who is trying to get what from whom? Which look, action or line changes the answer? Plan the listener's response alongside the speaker's delivery. Place the strongest vocal emphasis or physical change at that turn.
2. Start with the minimum coverage that makes the shift legible. A two-shot can establish distance and power. An over-the-shoulder angle or clean single can isolate an answer. Hold on the listener when a reaction changes the meaning of the line. Use an insert for a visible cause or consequence, such as the key landing beyond the listener's reach.
3. Fix the geography from the approved location state. On a top-down or Blender reference, identify the active pair, axis, camera side, screen directions, main landmarks, and practical light direction. Repeat the visible anchors in the corresponding keyframes. A third person taking over the exchange may need a new axis. Show the change with blocking, a continuous camera move or a wide that re-establishes the room.
4. Describe a camera instruction in terms an operator could reproduce. Use an opening frame size, position or height, subject and focus target, and one motivated move with its end framing. Put recurring camera setups in the approved location views. Record the actual camera choices for each take in `scene_plan.metadata.camera_by_clip` before writing the provider prompt. Carry the approved light direction and color relationship across cameras, even as the practical moves within the frame.

See [ToonFlow's storyboard and previs workflow](https://github.com/HBAI-Ltd/Toonflow-app/blob/master/docs/readme/readmeEn.md) and [DirectorSKILL's continuity geometry](https://github.com/wuwangzhang1216/DirectorSKILL/blob/main/references/cinematic-language.md).

For a banquet scene, mark the head chair, the child's chair next to it, guest seats on both sides of the table, and the aisle mark where the child stops. The opening wide uses the occupied reference with the child seated. The next action starts from that exact chair. Draw the route on the Blender overhead from the chair, around the table corner and into the aisle, with a direction arrow and the stopping mark beside the other character. Describe the same route with visible landmarks in the prompt. Keep the distinctive plate with the child. Later wides and reverses use the reference with the child's chair empty and the original guests still at their marks. With a usable Blender set, export the overhead and matching camera perspectives from these states and link the renders to the submitted stills.

For example, a shot can open on the occupied chair in a medium-wide view. The chair scrape cues a slow pan toward the aisle. The camera settles with the child and the empty chair in frame while the off-screen adult finishes speaking. Keep the pan in one timed shot and reserve a hard cut for a later reaction beat.

## Translate the approved shots

- **Storyboard still.** Freeze the instant the shot opens. Show the correct hand, prop state, gaze and camera framing at that instant. Add a short caption for action, camera, speech or sound, and end state. Carry that caption into the timed video prompt. Compare the still with the exact Blender view when geometry or contact matters.
- **Video.** Choose from the approved route's actual modes. With a first frame, describe how the next action grows out of that pose. With two frames, describe the action between them and the state it reaches. In multi-reference mode, label each attachment by its submitted order and say which identity, costume, location, prop state or voice it controls. Use the storyboard as an external picture input only where the selected route supports that role.
- **Timeline.** Turn the clip's ordered shot ranges into the provider's prompt syntax. In each shot carry the approved visible action, speaker and exact words, gaze, camera, and relevant sound. For voice heard across a cut, identify the speaker and whether their mouth is visible. A silent listener or B-roll insert can carry the previous voice and room tone. Preserve the original spoken language. State the approved accent per speaker, such as General American English (en-US), alongside the approved voice reference.
- **Picture and sound.** Use the camera visibility notes to name the elements the audience should see and the sounds it should hear, including off-screen dialogue or effects. Reference the approved look for color and lighting, and put the hard constraints on movement, visibility and timing into the prompt.
- **Handoff.** Compare the outgoing and incoming states for gaze, posture, hand, prop position, light and ambience. For a new clip that continues action, choose a frame from the accepted take with clean identity and the right story state. Use it only in the reference role supported by the next route. For a reverse angle, anchor geography with that camera's approved view. Verify the join with the actual takes after trimming.

The accepted-frame practice adapts a concept from [StoryMem](https://github.com/Kevin-thu/StoryMem), which conditions new shots on selected frames from earlier shots.

## One-take, tracking and coverage with cuts

Choose whether the sequence is one unbroken shot, then choose how the camera moves inside it.

| Case | Use it when | Plan and prompt |
| --- | --- | --- |
| Locked one-take | The audience needs to see a transformation unfold in frame, or read a sustained reaction in real time. | Keep one readable composition. For a transformation, describe the starting state, visible stages of the change, and final hold. Keep identity, framing and surroundings stable to the extent called for by the beat. |
| Tracking one-take | A walk, pursuit, entrance or reveal depends on following the same moving subject along a readable route. | Describe the starting camera side and distance, subject and route, camera pace, and final framing. Say which movement should stay continuous. Use a pan when the camera stays in one place and pivots to follow. |
| Coverage with cuts | A new angle reveals information, the listener's reaction changes the beat, or a change in place, time or scale needs a cut. | Mark each shot and the motivated cut. For a transformation shown through a reveal, plan the before and after states and the insert, occlusion or reaction that bridges them. |

For Wan, put `One continuous shot` first for an uninterrupted take. Describe the action as a single shot, with movement cues inside that span. For the official H3 format use one `[Shot 1]` and describe the camera in natural language. If the approved route supports first and last frames, attach matching opening and ending references and describe the action between them. Confirm the route before combining reference modes. These phrases guide generation. Review the take for unintended edits, jumps or changes of identity. [Alibaba Wan 3.0 prompt guide](https://www.alibabacloud.com/help/en/model-studio/wan3-video-generation-prompt-guide) · [MiniMax H3 camera and keyframe guide](https://github.com/MiniMax-AI/MiniMax-H3/blob/main/.agents/skills/h3-prompt-writing/references/base-en.txt)

**Tracking prompt example**

```text
One continuous shot. A tracking shot follows her from three-quarter rear at
walking pace from the open café door to the blue rail. Keep her waist-up
and the café to her left. The camera stops with her when she reaches the rail.
```

**Visible transformation prompt example**

```text
One continuous shot. Locked medium shot. Blue thread appears at her coat
cuffs and spreads up the sleeves, then across the shoulders until the coat
is fully blue. She holds still for the last beat. Keep her face and the
window behind her in the same framing.
```

## Entering a new scene

Choose the cut based on what the audience needs at the boundary. An **establishing shot** introduces the new place, time or relevant geography. Use a short wide when those facts need a moment to register. A motivated pan can reveal the path or destination. Enter on the character or action when the new context is already legible. Use a re-establishing wide when returning to a location whose space or occupancy has changed. [Adobe on establishing shots](https://www.adobe.com/creativecloud/video/production/cinematography/camera-shots-and-angles/establishing-shot.html)

Use the [scene transitions handbook](../../creative/directing/transitions.md) to choose the picture transition and any J-cut or L-cut that serves the same beat. For a transformation revealed through a wipe or hidden cut at a location or time boundary, prepare the two story states and the join frames as separate coverage.

**Office to lakeside, later that afternoon.** End the office on the last meaningful action. Cut to a landscape wide for about two to four seconds. Let the afternoon light and a gentle pan along the shore reveal the walking path. Start the walkers' footsteps or the first words of their conversation under the last part of that wide, then cut to a medium two-shot of them walking and continue the same sound. The wide establishes the lake. The early sound under the wide is a J-cut into the two-shot. If lake ambience enters while the office is still visible, that is a separate audio lead into the lakeside scene. Time the lead so the dialogue is easy to follow and lands in sync when the speaker comes into view.

## Joining generated clips

Choose the new clip's opening picture before choosing its references. For continuous story action across jobs, open the incoming clip with a different, story-motivated B-roll setup. Change the subject, angle or shot size enough to read as a deliberate cut. Carry the same blocking, screen direction, prop states and action phase through it. Use an establishing shot at a location or time change when the audience needs orientation. For an intended uninterrupted shot, keep it within one generated take where practical. A deliberate same-angle continuation requires a planned and tested seamless join.

Reuse the approved location, cast, wardrobe and prop references that apply to the incoming shot. If they and the blocking plan establish the handoff, skip a new image. If the precise position at the cut still matters and an approved outgoing frame shows it correctly, use an image-edit model to turn that frame into a simple blocking sketch. Use silhouettes or simple shapes, fixed landmarks, prop contacts and a few direction arrows where needed. Strip the photographic look, facial detail and outgoing camera framing. Verify the sketch against the planned state. In a supported multi-reference route, bind it as geometry for positions only and describe the new opening camera separately. Keep the source frame or crop in the review record only. Submit the derived sketch as an image reference with that limited role. First-frame conditioning would lock the outgoing composition. If the outgoing take is wrong, ground the next clip in approved blocking or previs.

Use motion previs for path-dependent action such as a vehicle stopping at a curb. Check the route and clearance from above, then use a clean view from the intended camera as an ordered motion reference when the approved endpoint accepts video. The stills and sketch show states. The moving previs shows the path and timing. Verify that the submitted inputs and timed prompt agree, then review an adjacent pair at the intended cut before approving a batch.

## Long dialogue in one location

Plan the whole exchange on one editorial timeline. Keep continuous action in one location block and one versioned set. Use named cameras for a master or two-shot, singles or over-the-shoulders from both sides of the exchange, and a few specific reactions or inserts. Choose why each cut happens, such as a power shift, an interruption, a visible detail or a listener's decision. Hold the performance where watching it unfold serves the beat. Preserve screen direction and matched eyelines across the action axis. If crossing the axis, re-establish positions through visible blocking, camera movement or a wide. [Oklahoma State University on continuity editing](https://open.library.okstate.edu/introfilmtv/part/editing/)

Treat the whole exchange as an audio sequence. Time the exact lines, overlapping words, pauses and room tone first. Choose generation boundaries at usable performance breaks, leaving trim space. Each submitted clip retains the same location anchors, applicable identity, wardrobe and prop revisions, and the approved voice direction. Plan a new B-roll setup at the clip boundary using the [clip join workflow](#joining-generated-clips). Keep listener reactions and motivated B-roll under the continuous off-screen voice when appropriate. For an insert, match the correct hand, object state and action phase.

For a three-minute scene, a planning example is nine retained beats averaging 20 seconds. Test clip lengths and reference roles against the selected provider and keep enough extra footage for the planned joins. A beat can contain multiple shots or a continuous held performance. The scene can use shorter jobs where dialogue, motion or reference conditioning needs tighter control. Save the actual shot timing as described in the [shot handoff](cafe-shot-handoff.md).

When the reviewed route reliably supports longer multishot takes, seven retained beats averaging about 26 seconds can cover the same scene with fewer generation joins. Leave trim space inside each request. For a 26-second beat, one possible picture plan is 0–4 seconds for the two-shot, 4–12 for the speaker, 12–18 for the listener, 18–21 for a meaningful insert, and 21–26 for the response. Use timed cut cues and a continuous audio plan, and adjust the example to the actual performance. A 30-second provider request can contain several short shots.

Before committing to the full scene, review two adjacent representative dialogue takes and at least one reaction or insert. Check the transition at the real cut for identity, voice and accent, mouth sync when visible, room tone, eyelines, screen direction and props. Check the final rhythm and intelligibility across the entire scene. For broadcast delivery, select the receiving outlet's current technical and audio QC profile in the proposal.

## Wan 3.0 and MiniMax H3 examples

Both templates use an original café exchange. Bind real, approved refs in the order shown. The H3 excerpt covers the first exchange in 14 seconds. The Wan example includes the following response in a 22-second clip. These are prompt-writing examples for clip-local timing, with dialogue runtime reviewed over the designated script spans. See the [café shot handoff](cafe-shot-handoff.md) for how to record the planned insert, its actual timing and the final cut.

### Wan 3.0 multi-reference · 22 seconds

Choose reference-to-video and request 22 seconds. On CinAI, send the three images in that order. Use per-shot time ranges and assign each line to a named speaker. [Alibaba Wan 3.0 prompt guide](https://www.alibabacloud.com/help/en/model-studio/wan3-video-generation-prompt-guide)

```text
Image 1 is Linh's identity and charcoal coat. Image 2 is Quân's identity and blue shirt.
Image 3 anchors the café booth, the gap in the table's edge and the amber pendant.
The door is behind Quân. Linh stays screen-left looking right; Quân looks left.

[00:00–00:05] Eye-level two-shot. Linh slides the brass key halfway across the
table, keeps one finger on it and says firmly: "Em trả chìa khóa. Mình dừng ở đây đi."
[00:05–00:08] Cut to a close-up of Linh's hand and the key from the same side of the line. She nudges the key to the gap in the table's edge, then lifts her finger. Café room tone.
[00:08–00:14] Cut to a close shot of Quân. He starts to reach, stops with
his palm open, and says quietly: "Nếu anh giữ lại, anh sẽ cứ nghĩ em còn muốn quay về."
[00:14–00:22] Reverse to Linh from the same camera side. She holds his gaze
and says: "Anh cứ để đó. Em muốn lần này cả hai hiểu giống nhau." She pulls her
hand back. The brass key remains on the table. Café room tone continues.
```

### MiniMax H3 full-reference · 14 seconds

The excerpt shows the subject definitions and timed description from the official full-reference format. Use the complete provider format for submission. The first shot opens at zero and subsequent shots carry cut times. Adapt labels to the exact adapter; for example, a gateway that expects `Image N` needs labels that match its submitted media list. [MiniMax H3 full-reference guide](https://github.com/MiniMax-AI/MiniMax-H3/blob/main/.agents/skills/h3-prompt-writing/references/ref-en.txt) · [MiniMax H3 keyframe and dialogue guide](https://github.com/MiniMax-AI/MiniMax-H3/blob/main/.agents/skills/h3-prompt-writing/references/base-en.txt)

```text
subject_definitions:
<Subject 1> follows <Picture 1> for Linh's face and charcoal coat.
<Subject 2> follows <Picture 2> for Quân's face and blue shirt.
<Subject 3> follows <Picture 3> for the booth, table edge and warm pendant.

detailed_description:
[Shot 1] Eye-level two-shot. Linh (<Subject 1>, S1) sits screen-left looking
right. She pushes a brass key forward and says firmly:
<d>[Vietnamese] Em trả chìa khóa. Mình dừng ở đây đi.</d>
[Shot 2] At 00:05.000, cut to a close-up of her hand and the brass key from the same side of the axis.
Her index finger nudges the key to the gap in the table edge and lifts.
[Shot 3] At 00:08.000, cut to Quân (<Subject 2>, S2) looking left. He starts
to reach, stops with his palm open, then says quietly:
<d>[Vietnamese] Nếu anh giữ lại, anh sẽ cứ nghĩ em còn muốn quay về.</d>
Café room tone continues through both cuts. The pendant direction follows <Subject 3>.
```

Before the paid sample check every label against the upload list, ensure the time ranges fit, and read each spoken line aloud against its allotted time. After the sample, compare the intended cut, action and speaker with the take. Fix the shot plan when geography or timing is unclear, or adjust the prompt when the plan is clear and the take missed it.
