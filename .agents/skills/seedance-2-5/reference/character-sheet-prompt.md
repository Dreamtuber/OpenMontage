# Character sheet prompts

Use the approved identity image as the anchor for a single character and a
single visible wardrobe or injury state. Supply an approved costume reference
when one exists. Preserve the lighting, skin texture and apparent age across the
face views. Keep the body views at the same scale, within their half of the sheet.

## Image model prompt

**HARD RULE:** Always write the final prompt submitted to the image or video model
strictly in **English** — never mix Vietnamese or other non-English review notes,
state cues, or acting directions into the model prompt.

Replace the bracketed fields with approved details and remove instructions for
any attachment you do not supply. Lock every sheet to a **3:2 landscape** canvas
with a **52% left / 48% right** split and a fixed **1-over-2 head triangle** on
the right so character sheets stay visually uniform across the entire film.

```text
Use case: identity-preserve, photorealistic-natural production character reference sheet.
Canvas & Backdrop: Strict 3:2 landscape aspect ratio. Uniform flat light neutral gray
seamless studio background (#DCDCDC), soft even diffused studio lighting, consistent
perspective. No borders, no grid lines, no vertical ruler lines, no logos, no watermarks.

TEXT LABEL (top-left corner only):
- Place ONLY the small, clean, crisp dark-charcoal sans-serif text "Height: [standing height] cm"
  in the top-left corner with generous padding from the edges.
- NO vertical measurement ruler line (avoid implying height stops at the neck), NO arrows,
  NO other text anywhere on the canvas.

STRICT TWO-ZONE LAYOUT (evenly balanced):
1. LEFT ZONE (left 52% of the canvas): Three evenly spaced, same-scale headless full-body
   wardrobe views arranged in one horizontal row from left to right: [Front], [Back], [Profile].
   All three figures stand on the exact same subtle horizontal floor line near the bottom
   and share identical body height and natural proportions.
   - CRITICAL NECK CROP: Flat-crop cleanly at the collar/base of the neck — absolutely no
     chin, jaw, mouth or head above the collar, leaving empty gray background above the neckline.
   - Wardrobe (identical across all 3 views): [visible wardrobe, injury or prop details precise
     to this state], complete down to fully visible shoes.

2. RIGHT ZONE (right 48% of the canvas): Three evenly sized, sharp head-only portrait views
   of [character] from Image 1, arranged in a fixed 1-over-2 triangle layout with generous
   even spacing:
   - TOP ROW (centered in the right zone): One large neutral front-facing head portrait.
   - BOTTOM ROW (two heads side-by-side beneath the top head, evenly aligned): Left =
     three-quarter view, Right = clean profile view.
   - All three heads share the exact same crown-to-chin scale and soft neutral lighting.
   - Preserve [distinctive face and hair features] from Image 1.
   - Crop cleanly at the upper neck — no collar, scarf, jewelry or clothing in any head view.
```

### Real-world scale label convention (Character vs Prop / Asset)

- **Characters:** print `"Height: <N> cm"` (full floor-to-crown standing height) in the top-left corner, without any vertical ruler line. Also record `height_cm` in the asset manifest / `generation_summary`.
- **Props / reusable assets:** use the same flat `#DCDCDC` studio sheet and top-left corner label with `"Size: <W × H × D cm>"` (or the relevant real-world dimension) so scale is immediately legible to both human reviewers and video models.

Before approving a sheet, check for:
- strict 3:2 framing matching other approved sheets in the project,
- zero chin, jaw or hair peeking above the collar on the left body views,
- consistent 1-over-2 head scale and alignment on the right,
- accurate top-left `Height:` / `Size:` label with no misleading ruler line,
- preserved likeness and wardrobe details down to the soles.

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
