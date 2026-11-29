# Batch 1: Interaction Integration 001

## Included systems
- LOOK now returns a local Perception 001 observation in its action event.
- Runtime tracks mutable resource stocks separately from immutable generator platforms.
- HARVEST supports resource platforms within Chebyshev distance 1; harvest quantity is bounded by current stock and platform yield, and inventory capacity.
- Inventory stores item stacks in configurable slots (default five), with a stack size of 99.
- PICK_UP and DROP move items through a runtime-local dropped-item list.
- USE consumes berries, mushrooms, fruit, or collected water.
- COLLECT_WATER collects one unit from a water-feature tile within Chebyshev distance 1. Finite features track units; river features with null capacity are treated as unlimited.
- Every supported action advances one tick, including failed actions. Hunger and survival checks retain Action System 001 rules.

## Item mapping
berry_bush -> berries; mushroom_patch -> mushrooms; fruit_tree -> fruit; wood_tree -> wood; stone_deposit -> stone; seed_plant -> seeds.

## Food rules
- berries: +6 energy, -4 hunger, 1.5 energy cost
- mushrooms: +5 energy, -2 hunger, 1.5 energy cost
- fruit: +10 energy, -7 hunger, 1.5 energy cost
- water: +0.2 energy, 0.1 energy cost

## Boundaries
Resource stock regeneration is not included yet. This is intentionally separate for Batch 2. Resource platform data remains immutable; runtime stock is a separate dictionary. This branch is stacked on Perception 001 and leaves main untouched.
