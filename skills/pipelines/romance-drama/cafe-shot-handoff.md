# Café shot handoff

This example follows the key insert from the [café prompt](coverage-and-prompts.md#wan-30-multi-reference--22-seconds) through an illustrative selected take and edit. Use 1-based shot numbers from the approved clip's ordered `shots` array. When a revised plan reorders shots, regenerate its mappings before using them with the revised plan.

| Stage | What the key shot records |
| --- | --- |
| Scene plan | `cafe-01`, shot 2, planned at **5–8 s**. Close-up insert of Linh's hand and the brass key, on the established side of the axis. The key stays on the table. |
| Submitted prompt and refs | Store the full prompt on the take asset, including the timed instruction for the key. In submit order the refs are `linh-coat-v1` for identity and wardrobe, `quan-shirt-v1` for identity and wardrobe, and `cafe-table-v2` for the location and table edge. The insert uses the table reference. |
| Selected take | In `cafe-take-v2`, playback shows the insert at **6–9 s**. The café room tone continues. If carrying speech across the image cut, listen for the full line and check which speaker is on screen when the picture returns. |
| Edit | Drop half a second from the start of the insert once the preceding line and action have room. Keep **6.5–9 s** of the take, appearing at **6–8.5 s** on the final timeline. The approved cut can keep several internal shots in one contiguous clip. |

```mermaid
flowchart LR
    Shot["cafe-01 · shot 2 · plan 5–8 s"] --> Prompt["Timed prompt · close-up of hand and key"]
    Refs["Submitted image refs · 1 Linh · 2 Quân · 3 café"] --> Prompt
    Prompt --> Take["cafe-take-v2 · observed 6–9 s"]
    Take --> Cut["cafe-tail · source 6.5–9 s · final 6–8.5 s"]
```

The snippet below is the value of `asset_manifest.metadata.romance_drama.selected_takes["cafe-01"]`. The full manifest also contains the asset and its exact submitted `prompt`. This excerpt shows shot 2. On a new production record, include each planned shot.

```json
{
  "asset_id": "cafe-take-v2",
  "reference_asset_ids": ["linh-coat-v1", "quan-shirt-v1", "cafe-table-v2"],
  "shot_ranges": {
    "2": [{"in_seconds": 6, "out_seconds": 9}]
  }
}
```

The editor links the kept part to a stable cut ID. The first six seconds of the timeline retain the opening exchange. The cut `cafe-tail` uses `cafe-take-v2` from source **6.5 s** onward. The example below is the shot value in `edit_decisions.metadata.romance_drama.shot_map["cafe-01"]["2"]`.

```json
{
  "retained_ranges": [{
    "cut_id": "cafe-tail",
    "source_in_seconds": 6.5,
    "source_out_seconds": 9,
    "timeline_in_seconds": 6,
    "timeline_out_seconds": 8.5
  }]
}
```

A missing planned shot gets an empty observed list. For a shot left out of the edit, record an empty `retained_ranges` list and its reason in `note`. If a replacement uses a separate generation clip, register and map that clip to its own take and record the replacement in the omitted shot's note.
