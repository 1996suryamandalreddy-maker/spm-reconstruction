from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def read_json(relative: str):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def read_csv(relative: str):
    with (ROOT / relative).open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def close(value: float, expected: float, tolerance: float = 1e-6) -> None:
    assert abs(value - expected) <= tolerance, (value, expected)


def main() -> None:
    audit = read_json("results/factorial_ablation/factorial_ablation_audit_full_128x128_r5.json")
    assert audit["n_cases"] == 120
    assert audit["n_models"] == 12
    assert audit["n_model_runs"] == 2880

    runs = read_csv("results/factorial_ablation/factorial_ablation_runs_full_128x128_r5.csv")
    assert len(runs) == 2880

    uncertainty = read_json("results/uncertainty_calibration/decision_summary.json")
    assert uncertainty["calibration_cases"] == 54
    assert uncertainty["heldout_test_cases"] == 54
    assert uncertainty["splits_disjoint"] is True
    close(float(uncertainty["raw_test_coverage_95"]["all"]), 0.7362343535665294)
    close(float(uncertainty["calibrated_test_coverage_95"]["all"]), 0.9191181198559669)
    assert float(uncertainty["heldout_pixel_error_uncertainty_spearman"]) > 0.5

    effects = read_csv("results/factorial_ablation/factorial_effect_sizes.csv")
    overall_rmse = {
        row["effect"]: float(row["mean"])
        for row in effects
        if row["metric"] == "rmse" and row["stratum"] == "overall"
    }
    close(overall_rmse["confidence"], 9.501137597409315)
    close(overall_rmse["state"], -0.4162897090841764)
    close(overall_rmse["coupling"], -3.345549076509768)
    close(overall_rmse["dual_pass"], -66.26299133704505)
    close(overall_rmse["smoother"], 6.610187345865373)

    required = [
        "results/baselines/baseline_comparison.csv",
        "results/baselines/baseline_hyperparameters.json",
        "results/stm_lattice/stm_lattice_metrics.csv",
        "results/afm_calibration/afm_calibration_metrology.csv",
        "results/real_data_validation/real_consistency_diagnosis.csv",
        "results/real_data_validation/decision_summary.json",
    ]
    for relative in required:
        assert (ROOT / relative).is_file(), relative

    print("frozen_results=PASS")
    print("factorial_records=2880")
    print("calibration_cases=54 heldout_cases=54")


if __name__ == "__main__":
    main()

