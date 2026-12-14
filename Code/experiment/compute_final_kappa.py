"""Compute the final Cohen's kappa report from the *_result.csv files the two
graders actually returned, writing results/grading_report.json.

`results/grader_1.csv`/`grader_2.csv` are kept as the pristine blank sheets
sent out (useful as an audit trail of what was sent); the filled-in copies
came back as `grader_1_result.csv`/`grader_2_result.csv`. `run.py kappa`
only reads the plain `grader_1.csv`/`grader_2.csv` names, so point it at the
result files instead of overwriting the sent copies.

    python compute_final_kappa.py
"""
from pathlib import Path

import run

run.GRADER_1 = Path("results/grader_1_result.csv")
run.GRADER_2 = Path("results/grader_2_result.csv")
run.cmd_kappa(require_final=True)
