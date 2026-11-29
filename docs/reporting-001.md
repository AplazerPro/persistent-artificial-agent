# Reporting 001

Produces four files for a run ID:
- Episodes JSON: detailed per-episode metrics, and optional traces if captured.
- Aggregate JSON: concise aggregate metrics and learning summary.
- Episodes CSV: flat rows for spreadsheet analysis.
- Master report TXT: human-readable summary.

Aggregates completion/death/interruption counts and rates, survival, final energy/hunger, quality/reward, action frequency and success/failure, harvested resource totals, water, item consumption, REST recovery, regeneration events, and death reasons. Technical interruptions are explicitly separate from death and completion. Run ID filenames are sanitized.
