# Character sheet prompts

Use the approved identity image as the anchor for a single character and a
single visible wardrobe or injury state. Supply an approved costume reference
when one exists. Preserve the lighting, skin texture and apparent age across the
face views. Keep the body views at the same scale, within their half of the sheet.

## Image model prompt

Replace the bracketed fields with approved details and remove instructions for
any attachment you do not supply.

```text
Create one landscape photoreal character reference image for [character]
in [visible state]. Image 1 pins the face and hair. [Image 2 pins the costume.]
Keep the same person, proportions and clothing in every view. Use a neutral
seamless background, soft even lighting and consistent perspective.

Left half. Arrange front, back and true side body views at the same scale
on one floor line. Show the complete wardrobe to the soles. End each crop at
the collar line, below the jaw. Fill the space above each crop with background.
Keep [visible wardrobe, injury or prop details precise to this state].

Right half. Show sharp face crops from the front, three-quarter angle and
profile. Preserve [distinctive face and hair features] from Image 1. Use a
neutral expression and face direction appropriate for each angle. Leave
collars, jewelry and clothing outside the crops.

Output the clean composite with a clear gap between the halves. Keep the
background plain and leave out type, rulers, logos and decorative graphics.
```

Record standing height from floor to crown in the asset's `generation_summary`
and show it as a plain label alongside the image during review. Use one unlabelled image
for the video input. Check for chin or hair on the left, cropped shoes, unequal
body scale across angles, and changes to likeness or wardrobe before approving it.

## Video prompt with a visible change

Use the chosen gateway's actual media labels and attach each required sheet once.
Bind the image to the shots where its state is visible. For a wardrobe change,
use the same approved face panel in both composites.

```text
@Image1 shows the closed coat. Use its left half for the coat and its right half
for the character's face.
@Image2 shows the coat removed. Use its left half for the uncovered hoodie
and preserve the same face from the matching right panel.
00.0–02.0 s. Start in the closed coat from @Image1. Unzip it while both
shoulders and arms are still inside the coat.
02.0–04.0 s. Pull the same coat off the shoulders and slide both arms out.
The empty coat drops below the frame by 04.0 s.
04.0–06.0 s. Cut after the coat clears the frame. The outfit now matches
the uncovered hoodie in @Image2.
```

Public examples informed the angle list and lighting consistency. Validate
likeness and state changes on your own sample.
[Simone Canc’s prompt on X, archived copy](https://www.teapaw.org/simonecanciello/status/2124527658172088468) · [Abdul Shakoor’s prompt on X, archived copy](https://remaja.twstalker.com/abxxai/status/2098061878085972119)
