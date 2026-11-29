"""Experiment 001 reporting: aggregate summaries and JSON/CSV/text exports."""
from __future__ import annotations
import csv
import json
import re
from pathlib import Path
from typing import Any, Iterable
from .runner import EpisodeResult

def _dict_result(result: EpisodeResult | dict[str,Any]) -> dict[str,Any]:
    return result.to_dict() if isinstance(result,EpisodeResult) else dict(result)

def aggregate_results(results: Iterable[EpisodeResult | dict[str,Any]], *,
                     learning_summary: dict[str,Any] | None=None) -> dict[str,Any]:
    rows=[_dict_result(r) for r in results]
    n=len(rows)
    completed=sum(1 for r in rows if r["terminal"] and r["terminal_reason"]=="time_limit")
    deaths=sum(1 for r in rows if r["terminal"] and str(r["terminal_reason"]).startswith("death"))
    interrupted=n-completed-deaths
    def avg(key: str, terminal_only: bool=False):
        source=[r[key] for r in rows if r[key] is not None and (not terminal_only or r["terminal"])]
        return round(sum(source)/len(source),4) if source else None
    action_totals:dict[str,int]={}; harvest_totals:dict[str,int]={}; consumed_totals:dict[str,int]={}
    death_reasons:dict[str,int]={}
    for r in rows:
        for action,count in r.get("action_counts",{}).items():
            action_totals[action]=action_totals.get(action,0)+int(count)
        for item,count in r.get("harvested_items",{}).items():
            harvest_totals[item]=harvest_totals.get(item,0)+int(count)
        for item,count in r.get("consumed_items",{}).items():
            consumed_totals[item]=consumed_totals.get(item,0)+int(count)
        if r["terminal"] and str(r["terminal_reason"]).startswith("death"):
            death_reasons[r["terminal_reason"]]=death_reasons.get(r["terminal_reason"],0)+1
    scored=[r["terminal_reward"] for r in rows if r["terminal_reward"] is not None]
    summary={
        "episode_count":n,"completed_count":completed,"death_count":deaths,"interrupted_count":interrupted,
        "completion_rate":round(completed/n,4) if n else None,
        "death_rate":round(deaths/n,4) if n else None,
        "average_survival_fraction":avg("survival_fraction"),
        "average_survival_days":avg("days"),
        "average_final_energy":avg("final_energy"),
        "average_final_hunger":avg("final_hunger"),
        "average_quality_score":avg("quality_score"),
        "average_terminal_reward":round(sum(scored)/len(scored),4) if scored else None,
        "total_actions":sum(int(r["action_count"]) for r in rows),
        "total_successful_actions":sum(int(r["successful_actions"]) for r in rows),
        "total_failed_actions":sum(int(r["failed_actions"]) for r in rows),
        "action_frequency":action_totals,"harvest_totals":harvest_totals,
        "water_collected":sum(int(r["collected_water"]) for r in rows),
        "consumed_totals":consumed_totals,
        "rest_energy_recovered":round(sum(float(r["rest_energy_recovered"]) for r in rows),4),
        "regrowth_events":sum(int(r["regrowth_events"]) for r in rows),
        "death_reasons":death_reasons,
        "learning_summary":learning_summary,
    }
    return {"summary":summary,"episodes":rows}

def write_reports(results: Iterable[EpisodeResult | dict[str,Any]], output_dir: str|Path, *,
                  run_id: str="run", learning_summary: dict[str,Any] | None=None) -> dict[str,str]:
    data=aggregate_results(results,learning_summary=learning_summary)
    safe_id=re.sub(r"[^A-Za-z0-9_.-]+","_",run_id).strip("._") or "run"
    directory=Path(output_dir); directory.mkdir(parents=True,exist_ok=True)
    json_path=directory/f"experiment_001_{safe_id}_episodes.json"
    aggregate_path=directory/f"experiment_001_{safe_id}_aggregate.json"
    csv_path=directory/f"experiment_001_{safe_id}_episodes.csv"
    text_path=directory/f"experiment_001_{safe_id}_master_report.txt"
    json_path.write_text(json.dumps(data,indent=2,sort_keys=True),encoding="utf-8")
    aggregate_path.write_text(json.dumps(data["summary"],indent=2,sort_keys=True),encoding="utf-8")
    columns=("seed","profile_id","terminal","terminal_reason","ticks","days","survival_fraction",
        "final_energy","final_hunger","quality_score","terminal_reward","action_count","successful_actions",
        "failed_actions","harvested_items","collected_water","consumed_items","rest_energy_recovered","regrowth_events")
    with csv_path.open("w",newline="",encoding="utf-8") as handle:
        writer=csv.DictWriter(handle,fieldnames=columns); writer.writeheader()
        for row in data["episodes"]:
            flattened=dict(row)
            for key in ("harvested_items","consumed_items"):
                flattened[key]=json.dumps(row.get(key,{}),sort_keys=True)
            writer.writerow({key:flattened.get(key) for key in columns})
    s=data["summary"]
    report_lines=[
        f"Experiment 001 Master Report — {safe_id}",
        f"Episodes: {s['episode_count']}",
        f"Completed: {s['completed_count']} | Deaths: {s['death_count']} | Technical interruptions: {s['interrupted_count']}",
        f"Completion rate: {s['completion_rate']}",
        f"Average survival fraction: {s['average_survival_fraction']}",
        f"Average survival days: {s['average_survival_days']}",
        f"Average final energy: {s['average_final_energy']}",
        f"Average final hunger: {s['average_final_hunger']}",
        f"Average quality score: {s['average_quality_score']}",
        f"Average terminal reward: {s['average_terminal_reward']}",
        f"Total actions: {s['total_actions']} | Successful: {s['total_successful_actions']} | Failed: {s['total_failed_actions']}",
        f"Action frequency: {json.dumps(s['action_frequency'],sort_keys=True)}",
        f"Harvest totals: {json.dumps(s['harvest_totals'],sort_keys=True)}",
        f"Water collected: {s['water_collected']}",
        f"Items consumed: {json.dumps(s['consumed_totals'],sort_keys=True)}",
        f"Rest energy recovered: {s['rest_energy_recovered']}",
        f"Regrowth events: {s['regrowth_events']}",
        f"Death reasons: {json.dumps(s['death_reasons'],sort_keys=True)}",
        f"Learning summary: {json.dumps(s['learning_summary'],sort_keys=True)}",
        "Technical interruptions are not counted as deaths or successful completions.",
    ]
    text_path.write_text("\n".join(report_lines)+"\n",encoding="utf-8")
    return {"episodes_json":str(json_path),"aggregate_json":str(aggregate_path),
        "episodes_csv":str(csv_path),"master_report_txt":str(text_path)}
