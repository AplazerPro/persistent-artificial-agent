# Action System 001

## Scope
Implements the first action loop: `WAIT`, `LOOK`, and `MOVE`. Observation content, resource interactions, inventory, harvesting, and learning remain out of scope.

## Rules
- Each supported action advances one tick, including an attempted but blocked/invalid movement.
- Hunger increases by configured amount each tick and is capped at maximum hunger.
- Energy movement costs are charged only for successful moves. Invalid/blocked moves cost time and hunger, but no movement energy.
- Straight movement costs configured straight cost; diagonal movement costs configured diagonal cost.
- `LOOK` is currently an observation placeholder. It has no observation output. The first four consecutive LOOK actions are free; each fifth consecutive LOOK costs configured energy. Any non-LOOK action resets the consecutive LOOK counter.
- `WAIT` costs no energy.
- At zero energy, a consecutive-tick grace counter increments; it resets when energy rises above zero. Death occurs at configured grace duration.
- At maximum hunger, a consecutive-tick grace counter increments; it resets when hunger falls below maximum. Death occurs at configured grace duration.
- If death and time limit coincide, death takes precedence as terminal reason.
- Every recognized action produces an event containing requested parameters, success/failure, costs, before/after state, and terminal information.

## Event log
The executor stores in-memory events. Persistence/export is not yet implemented.

## Test coverage
Covers WAIT hunger/tick, LOOK cost sequence and reset, successful movement costs, blocked movement tick/no movement cost, energy/hunger death grace, event serialization, and terminal/unsupported-action rejection.
