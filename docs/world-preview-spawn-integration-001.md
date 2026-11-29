# World Preview + Spawn Integration 001

The text world preview now composes the generated terrain, water, resources, and spawn point for a chosen seed/profile.

- The spawn marker is `A` in both printed maps.
- The preview prints the spawn coordinates and terrain type.
- The terrain/water and resource maps remain separate layer views.
- This is a diagnostic preview; it does not simulate movement, visibility, harvestability, or survival.

## Paired comparison commands
Run from the repository root:

```powershell
python run_world_preview.py --seed 17 --profile baseline_001
python run_world_preview.py --seed 17 --profile resource_density_half_001
```

Keep the seed fixed while changing only the profile to compare resource density under identical terrain, water, and spawn. Repeat with several seeds, including odd-looking or sparse cases. The spawn coordinates may differ if the valid dry tile pool differs, so the previews should be interpreted as profile-specific random spawns, not necessarily identical spawn coordinates across profiles.

CI includes a smoke test for both profiles to confirm spawn is shown in the preview.
