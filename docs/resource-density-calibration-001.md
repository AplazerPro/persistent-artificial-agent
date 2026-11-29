# Resource density calibration 001

Approved test: compare the original Resource Generator 001 profile with a profile whose six base placement-event probabilities are halved.

**The baseline is unchanged.** The test profile is experimental and named `resource_density_half_001`.

| Resource | Original | Half-density test |
|---|---:|---:|
| Berry bush | 0.05 | 0.025 |
| Mushroom patch | 0.04 | 0.02 |
| Fruit tree | 0.02 | 0.01 |
| Wood tree | 0.08 | 0.04 |
| Stone deposit | 0.04 | 0.02 |
| Seed plant | 0.03 | 0.015 |

Cluster probability distributions, terrain suitability, cluster size/radius, water, terrain, map size, and all other settings remain unchanged.

## Fair comparison

Run both profiles over exactly the same seed range (1–100). The reports will be saved in separate folders to avoid overwriting.

From the project folder in PowerShell:

```powershell
$env:PYTHONPATH = "$PWD\src"
python audit_resource_generation.py --count 100 --start-seed 1 --profile baseline_001 --output-dir reports\density_original
python audit_resource_generation.py --count 100 --start-seed 1 --profile resource_density_half_001 --output-dir reports\density_half
```

Both runs should use the same terrain seeds, and the audit script's spawn proxy uses the same seed logic. Compare:
- mean platform counts for each resource type
- mean total platforms per world
- mean unique resource tile share
- worlds without food/resources
- nearest-food proxy distances (diagnostic only; actual spawn generator is not implemented)
- cluster sizes and spatial distances
- structural violations (must remain zero)

These are calibration measurements, not grounds for automatically rejecting difficult or unusual maps. The baseline remains protected; do not merge either PR until review.

