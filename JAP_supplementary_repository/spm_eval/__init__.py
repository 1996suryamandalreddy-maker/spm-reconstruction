"""
spm_eval
--------
Evaluation, metrics, and reporting for SPM reconstruction.

Quick start
-----------
    from spm_eval import Evaluator, ComparisonTable
    from spm_eval.metrics import rmse, ssim

    ev     = Evaluator()
    record = ev.evaluate(result, data)
    print(record['rmse'])
"""

from .metrics   import (rmse, mae, rmse_by_line, rmse_by_region,
                         ssim, psd_rmse, psd_curves,
                         coverage, mean_uncertainty, nll,
                         classifier_auc, classifier_fpr, classifier_fnr)
from .evaluator import Evaluator, CollectionReport
# Plotting is an optional presentation layer. Keeping this import optional lets
# the estimator and numerical metrics run in minimal verification environments.
try:
    from .report import ComparisonTable
except ModuleNotFoundError as exc:
    if exc.name != 'matplotlib':
        raise
    ComparisonTable = None

__all__ = [
    'Evaluator', 'CollectionReport', 'ComparisonTable',
    'rmse', 'mae', 'rmse_by_line', 'rmse_by_region',
    'ssim', 'psd_rmse', 'psd_curves',
    'coverage', 'mean_uncertainty', 'nll',
    'classifier_auc', 'classifier_fpr', 'classifier_fnr',
]
