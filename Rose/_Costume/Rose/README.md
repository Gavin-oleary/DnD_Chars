# Rose costume rig candidate

This package contains a weighted high-detail costume candidate. It has not passed garment fit, collision, or Unreal import acceptance.

- `Rose_Costume_Rig_Candidate.fbx`: garment meshes plus 341-bone MetaHuman armature, without the diagnostic body.
- `Rose_Rigged_Review.blend`: editable rig scene with the MetaHuman body for inspection.
- `Rose_BodyMask_Motion_Review.blend`: reversible body visibility diagnostic.
- `Textures/`: diffuse, metallic, roughness, and normal source maps.
- `Rose_Pose_Review.png`: initial arm motion evidence.
- `FBX_Import_Validation.json` and `MANIFEST.json`: round-trip inspection and SHA-256 checksums.

**Open issue:** Pose pilot follows the left arm. Cape and surcoat require broader motion and collision tests.
