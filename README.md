# DnD_Chars

This repo holds 3D character models for a Dungeons & Dragons cast. The models were generated with Rodin from multi-view reference images. Later stages fit them to MetaHuman rigs and build their costumes piece by piece. The repo stores the images and text around that work: reference views, texture sets, review renders, assessment sheets, manifests and scripts. The mesh and scene files themselves stay on the local working copy (see [What is not in the repo](#what-is-not-in-the-repo)).

## Current hero blueprints

These are the latest dressed builds for Rose, Nyxen and Astaroth. The images are in `_HERO_BLUEPRINTS/`.

| Hero | Front | Three-quarter |
|---|---|---|
| Rose | <img src="_HERO_BLUEPRINTS/Rose_front.png" height="360"> | <img src="_HERO_BLUEPRINTS/Rose_three_quarter.png" height="360"> |
| Nyxen | <img src="_HERO_BLUEPRINTS/Nyxen_front.png" height="360"> | <img src="_HERO_BLUEPRINTS/Nyxen_three_quarter.png" height="360"> |
| Astaroth | <img src="_HERO_BLUEPRINTS/Astaroth_front.png" height="360"> | <img src="_HERO_BLUEPRINTS/Astaroth_three_quarter.png" height="360"> |

## Video

**TSTW battle full v1**, a rough first cut. Click the image to watch it on YouTube: https://youtu.be/wqukeulCxCg

[![TSTW battle full v1](https://img.youtube.com/vi/wqukeulCxCg/maxresdefault.jpg)](https://youtu.be/wqukeulCxCg)

## Characters

| Character | Folder | Current-gen exports | Costume |
|---|---|---|---|
| Agmundr | `Agmundr/` | 2M, 200K quad (each also has an `_updated` version) | fit approved (art1), 16-article breakout |
| Astaroth | `Astaroth/` | 2M, 200K quad, 10K n-gon, BANG 200K quad | rigged candidate |
| Lilith (adult) | `Lilith/` | 2M, 200K quad, BANG 200K quad | none yet |
| Lilith (kid) | `lilith-kid/` | none yet | none yet |
| Nyxen | `Nyxen/` | 2M, 200K quad | fit approved (art3), 21 articles |
| Rose | `Rose/` | 2M, 200K quad | rigged candidate, 17 articles |
| Sylas (adult) | `Sylas/` | 2M, 200K quad | none yet |
| Sylas (kid) | `Sylas-kid/` | 2M, 200K quad | none yet |
| Sylas (teen) | `Sylas-teen/` | 2M, 200K quad | none yet |
| Umbral serpent | `Umbral_serpent/` | 2M, 200K quad | none yet |

The number in an export name is its polygon budget. "Quad" and "n-gon" give the face type of the remeshed version. A BANG export is a parts breakdown of the model.

Every character except Sylas (teen) also has an older generation folder (see below).

## Character folder layout

```
<Character>/
  references/                 turnaround views and other reference images
  <Character>_OBJ_<budget>/   one folder per current-gen export
  assesments/                 review and comparison sheets for the current-gen exports
  _Costume/                   costume articles and the rigged costume candidate (Agmundr: _costume/)
  _OLD_GEN_2026-11-22_to_24/  earlier generations, kept for comparison
```

**references/** holds the reference images for the character, including the turnaround screenshots sorted out of `need_sort`. Sylas has a full turnaround sheet here, and Astaroth has `Astaroth_Character_Dossier.md`, his character write-up.

**\<Character\>_OBJ_\<budget\>/** holds the texture set for one export: `texture_diffuse`, `texture_metallic`, `texture_normal`, `texture_roughness` and `texture_pbr`, plus a `shaded.png` preview. The matching `base.obj` is local only.

**assesments/** holds the sheets used to judge each export. These include export reviews, single-view reviews of the 2M meshes, comparison sheets between passes, ID-prep sheets, MetaHuman fitting screenshots, and for Nyxen a series of DAZ review renders.

Agmundr also has `Metahuman_process/` (screenshots from his MetaHuman conversion) and two voice recordings, `Agmundr_Voice_Samples.wav` and `agmundr_lines.wav`.

## Costumes

Agmundr, Astaroth, Nyxen and Rose each have a costume folder. Every costume is weighted to a 341-bone MetaHuman armature and is at the same stage: a rigged candidate with pose and collision acceptance still pending. The open issues recorded in each `MANIFEST.json` are:

| Character | Weighted meshes | Open issue |
|---|---|---|
| Agmundr | 11 | Gap between forearm and upper arm. The fur mantle and axe are fused. |
| Astaroth | 1 | Sleeves hang down and do not track the A-pose arms. All outfit parts are fused, and the staff is missing. |
| Nyxen | 13 | Shoulder and arm break through the fused cuirass, sleeve and cloak. |
| Rose | 10 | The pose pilot follows the left arm. Cape and surcoat need broader motion and collision tests. |

The table reflects the manifests as written. Since then, the Agmundr fit tagged art1 and the Nyxen fit tagged art3 were approved on 2026-11-29 (see [Final candidates](#final-candidates)).

A costume folder can hold:

- **Article folders**, one per costume piece, named with the character's code, a number and the piece name. Each holds reference views of the piece, plus a `2M_OBJ/` export once the piece has been generated (textures in the repo, mesh local).
  - Rose: `RO-02_Cream_Underskirt` to `RO-18_Healer_Satchel`. All 17 have a `2M_OBJ/` export.
  - Nyxen: `NY-01_Underlayer_Shirt` to `NY-21_Mask_of_Mask`. 14 of the 21 have a `2M_OBJ/` export.
  - Agmundr: `Break-Out/AG-01_Torso_Armor` to `Break-Out/AG-16_Bag_of_Holding`. `BREAKOUT_INDEX.md` lists the 16 planned pieces from his final-battle kit sheet, and each piece folder has a `README.md` describing it. 14 folders exist so far (AG-08 Burgundy Sash and AG-10 Trousers do not), and 12 have a `2M_OBJ/` export (all but the two pauldrons). The armor concept images and the Goliath Mountainbreaker character sheet that were in `references/` now sit at the top of `Break-Out/`.
- **A `<Character>/` package** with the rigged candidate. Its `README.md` lists the contents and `MANIFEST.json` records the status, FBX validation counts and SHA-256 checksums. The repo also has the rebind diagnostics JSON, the motion and pose review renders, the costume-hide mask and the costume textures. The FBX and `.blend` files are local only.
- **Whole-costume exports:** `OBJ_1M_BANG/` and `OBJ_2M_BANG/` for Agmundr, `2M_OBJ/` for Astaroth, and `US_armor/` for Nyxen and Rose. Textures are in the repo and meshes are local.

Rose's costume folder also has `context_full_costume_front.png` and `context_full_costume_back.png`.

## Final candidates

`_FINAL_CANDIDATES/` holds the current candidate for every character except Lilith (kid). Each has a preview image in the repo. All except Umbral serpent also have an ID-prep FBX that is local only (for example `AS_idprep_v004.fbx`). Some candidates carry more:

- **Agmundr:** his MetaHuman files (`MH_AG_01.dna`, `MH_AG_01.json`, `MH_AG_AS_01.mhpkg`), the `AG_idprep_v002` textures, and a `_superseded/` folder with the previous preview.
- **Agmundr and Nyxen:** an approved costume fit, `costume_art1/` for Agmundr and `costume_art3/` for Nyxen. Each `APPROVAL.txt` records the approval by Gavin on 2026-11-29. The repo has five turnaround renders (front, front three-quarter, side, back three-quarter and back), `fit_params.json` and the costume-hide and face-costume-hide masks. The rebind FBX and `.blend` are local only.
- **Agmundr, Astaroth, Nyxen and Rose:** a `Costume/` folder with the rebind v001 diagnostics, motion review and costume-hide mask.
- **Astaroth:** `accessories/` (horns and tail; textures in the repo, FBX local) and `costume_articles_v1/`. That folder holds the per-article textures (ascot, belt, book, boots, coat, pants, staff and vest), `fit_params.json`, an article sheet, the costume-hide and face-costume-hide masks, and the Python and PowerShell scripts that run the article fitting chain (`article_*.py`, `full_chain.ps1` and related).
- **Lilith:** `accessories/` with left and right wing FBX files, local only.
- **Umbral serpent:** rig versions v001 to v004 and a creature FBX (all local), with a review sheet per rig version, a jaw-open render for v003, and mouth-front and mouth-open renders for v004.

## Final MetaHumans

`_FINAL_METAHUMANS/` holds the Unreal content for Agmundr, Astaroth, Nyxen and Rose, saved on 2026-11-29 from `X:\UE_Projects\ASOT_YP_Rebuild\Content`. Each character has the same layout:

- `Content/MetaHumans/<name>/`: the character's MetaHuman, including the face mesh, with the shared `MetaHumans/Common/` assets
- `Content/_1A1_/<name>/`: the costume (with its articles) and materials, plus accessories and weapons for Astaroth
- `Content/_1A1_/Anim/`: the character's animations and the retarget assets

All 1,843 files are `.uasset` files, about 5.1 GB in total, and 11 are over GitHub's 100 MB limit, so they are local only. The repo has `save_log.txt`, which lists the file count and size saved for each character.

## Old generation folders

**_OLD_GEN_2026-11-22_to_24/** holds the work from November 22 to 24, 2026. The pipeline has changed since then, so these sets are older and are kept for comparison only. A typical old-gen folder has:

- `ref/`: the reference images used for that generation
- `OBJ/`, `FBX/`: export folders, with their texture PNGs in the repo and the meshes local
- `GLB/`, `USDZ/`: export folders that are local only
- `QUAD_8K+TOPO/`: quad and topology passes with 8K textures
- `assessment_pbr/`: PBR assessment renders and their JSON results
- `_quad_assessment/`: assessment sheets, logs and stats for the quad, topology and 50K runs
- `sheet_<character>.png`: the character's overview sheet from that round

Folder names inside old-gen sets were kept as they were when the work was done, so their capitalization varies.

## Top-level files

- `_OLD_GEN_2026-11-22_to_24_shared_pipeline/`: the PowerShell and Python scripts that produced the old-gen assessment sheets, including `fbx_to_obj.py`, plus the shared run logs and stats summaries.
- `_HERO_BLUEPRINTS/`: the current hero blueprint renders shown at the top of this README.
- `_FINAL_METAHUMANS/`: the saved Unreal MetaHuman content (see [Final MetaHumans](#final-metahumans)).
- `need_sort/`: 22 screenshots that could not be matched to a character yet.
- `cast_faces.jpg`: a face sheet across the cast.

## What is not in the repo

`.gitignore` excludes the model, scene and Unreal asset files: `.obj`, `.fbx`, `.glb`, `.usdz`, `.blend`, `.blend1`, `.iAvatar`, `.uasset` and `.umap`. Together they come to about 28 GB, and 122 of them are over GitHub's 100 MB file limit. They remain in the local working copy next to their textures.

`.gitignore` also excludes `_BLENDER_SIDE_PROJECT/`, a local-only folder that is never committed, and Windows `desktop.ini` files.
