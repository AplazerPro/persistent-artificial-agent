"""Diagnostic summary of Q-learning values and state/action reuse."""
from __future__ import annotations
from statistics import mean, median
from typing import Any


def audit_learning_controller(controller: Any) -> dict[str, Any]:
    """Summarize learned values and state/action visitation without mutating the controller."""
    q_table = controller.q_agent.q_values
    visit_counts = controller.action_counts
    values = [float(value) for action_values in q_table.values() for value in action_values.values()]
    visited_states = {state for state, _action in visit_counts}
    learned_states = set(q_table)
    repeated_state_counts: dict[Any, int] = {}
    for (state, _action), count in visit_counts.items():
        repeated_state_counts[state] = repeated_state_counts.get(state, 0) + int(count)
    repeated_states = sum(1 for count in repeated_state_counts.values() if count > 1)
    states_with_multiple_learned_actions = sum(
        1 for actions in q_table.values() if len(actions) > 1
    )
    state_action_visits = sum(int(count) for count in visit_counts.values())
    q_entry_count = len(values)
    positive = sum(value > 0 for value in values)
    negative = sum(value < 0 for value in values)
    zero = q_entry_count - positive - negative
    if values:
        value_stats = {
            "minimum": min(values),
            "maximum": max(values),
            "mean": round(mean(values), 8),
            "median": median(values),
        }
    else:
        value_stats = {"minimum": None, "maximum": None, "mean": None, "median": None}
    bins = {
        "less_than_minus_10": sum(v < -10 for v in values),
        "minus_10_to_minus_1": sum(-10 <= v < -1 for v in values),
        "minus_1_to_0": sum(-1 <= v < 0 for v in values),
        "exactly_zero": zero,
        "0_to_1": sum(0 < v <= 1 for v in values),
        "1_to_10": sum(1 < v <= 10 for v in values),
        "greater_than_10": sum(v > 10 for v in values),
    }
    return {
        "audit_version": 1,
        "learning_enabled": bool(controller.learning_enabled),
        "q_update_count": int(controller.q_agent.update_count),
        "q_state_count": len(learned_states),
        "q_entry_count": q_entry_count,
        "q_values_zero": zero,
        "q_values_positive": positive,
        "q_values_negative": negative,
        "q_value_statistics": value_stats,
        "q_value_distribution": bins,
        "visited_state_count": len(visited_states),
        "visited_state_with_q_count": len(visited_states & learned_states),
        "visited_state_q_coverage": round(len(visited_states & learned_states) / len(visited_states), 6) if visited_states else None,
        "repeatedly_visited_state_count": repeated_states,
        "states_with_multiple_learned_actions": states_with_multiple_learned_actions,
        "state_action_visit_count": state_action_visits,
        "unique_visited_state_action_count": len(visit_counts),
        "repeated_state_action_count": sum(1 for count in visit_counts.values() if count > 1),
        "rng_architecture": {
            "generator_count_per_controller": 1,
            "generator_used_for": ["exploration decision", "random tie-breaking"],
            "rng_state_carried_between_episodes_by_runner": True,
            "episode_agent_seed_formula": "environment_seed + 0xA17 (initial state; runner carries prior controller RNG state when available)",
            "note": "Exploration and tie-breaking share one RNG stream. This audit reports architecture; it does not establish paired-randomness equivalence.",
        },
        "policy_influence_mechanism_tested": False,
    }
