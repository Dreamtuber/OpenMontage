# Genre and style for screenplay-led films

Start a screenplay-led project with pipeline ID `romance-drama`. In the proposal, select the genre profile and visual playbook independently. The genre profile adds storytelling and review instructions for particular stages. The playbook and approved mood references direct the look and sound. Provider and renderer decisions follow the existing proposal and tool preflight.

## Select and hand off

From the repository root, preview a profile for an initialized project.

```sh
python -m lib.genre_profiles projects/my-film --profile fantasy
```

If the candidate profile adds instructions for research or proposal, include `--stage research` or `--stage proposal` with `--profile` to see that candidate's reading list. Downstream stages resolve from the approved proposal.

Store that JSON object in `proposal_packet.production_plan.genre_profile` and the selected playbook name in `production_plan.playbook`. Review the genre, style and optional pacing targets with the user in the same proposal. Existing proposals without a genre selection resolve to the built-in romance-drama profile. The approved proposal stores the stage skill list and dialogue defaults as a snapshot. Update the proposal and review affected downstream work when an approved genre or look changes.

Before a stage, resolve the selected instructions.

```sh
python -m lib.genre_profiles projects/my-film --stage scene_plan
```

Read each file in the returned `skills` list in order. Give the stage agent the approved proposal and preceding artifacts. Resolve the returned `playbook` through `styles/playbook_loader.py` when selected, and read the tool's declared agent skills before calling the tool. A project style document or approved mood image can supplement the playbook.

| Work | Agent and shared reading | Handoff |
| --- | --- | --- |
| 1. Script | Script Director reads `script-director.md`, the genre's script skill and approved voice and pacing choices. | Scene, dialogue timing, action and state changes. |
| 2. Storyboard | Scene Director reads `scene-director.md`, the directing handbook and the genre's scene-planning skill. | One annotated card per planned shot. |
| 3. References | Asset Director reads `asset-director.md`, the selected playbook and any genre asset skill. Scene Director reserves the IDs and required states in the plan. | Versioned character, prop, place and look references. |
| 4. Blocking | Scene Director uses the occupancy and blocking section of `scene-director.md` and the same genre scene skill. | Marks, routes, visibility and timing. |
| 5. Previs | Asset Director reads `asset-director.md` and the Blender tool's skill when a rough setup is needed. | Camera frames and timed positions for difficult actions. |

The scene-plan checkpoint approves the drafted storyboard, reference needs and blocking. Create or reuse actual references and render previs in the assets stage. Review the references before the representative sample. The remaining stages use the normal take selection, edit, compose and publish checkpoints.

## Add a project profile

Save a file such as `projects/my-film/genre_profiles/folklore.yaml` and add its referenced Markdown files inside that project's `skills/` directory.

```yaml
stage_skills:
  script: [skills/folklore-script.md]
  scene_plan: [skills/folklore-camera.md]
  assets: [skills/folklore-effects.md]
```

Use registered stage names. Add `dialogue_seconds_per_minute` with a `general` band and any named bands when the genre benefits from pacing defaults. OpenMontage takes the profile name from the filename. Built-in names such as `fantasy` and `romance-drama` resolve to the built-in files first. Use a distinct name for a project profile.

For a different look within the same genre, select a different playbook from `styles/` or `styles/custom/` and approve the corresponding style references. For example, one fantasy profile can use either a realistic moonlit look or a watercolor look. Both can use the same spell trigger, rough motion markers and shot handoff.

For screenplay-led production, `us-contemporary-drama` and `fantasy-adventure` add their own Markdown instructions to the scene and asset stages. Other playbooks can declare the same `film_direction.stage_skills` lists using existing skill paths under `skills/`. When `film_direction.require_scene_lighting` is enabled, the scene-plan approval requires a [lighting decision for each planned scene](../../creative/directing/lighting-plan.md), and asset completion requires comparisons using that scene's actual camera views.

## Film references for playbooks

The manifest gives every genre the shared [Film and Television Direction guide](../../creative/directing/film-language.md) at script, scene plan and edit. It applies Graig Uhlin's *Introduction to Film & TV* to viewer knowledge, staging, camera, cuts, sound, documentary evidence and episode structure.
