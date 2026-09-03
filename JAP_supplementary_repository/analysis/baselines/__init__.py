"""Classical reconstruction baselines cited in the manuscript.

Four references are named in Section 3.4 as the comparison set, and none of
them existed in the repository:

===========================  ====  ==================================
method                       ref   module
===========================  ====  ==================================
total-variation denoising     62   :mod:`.tv`
non-local means               63   :mod:`.nlmeans`
compressed sensing            64   :mod:`.cs`
Gaussian-process regression   65   :mod:`.gpr`
===========================  ====  ==================================

Every implementation is plain NumPy - no SciPy, scikit-image or scikit-learn -
so the comparison runs anywhere the rest of the repository runs and does not
pin the results to a third-party version.

Each solver has the same signature::

    reconstruct(observed, mask=None, **params) -> np.ndarray

``mask`` is an optional boolean array that is True on pixels known to have
failed.  Passing it turns the denoiser into an inpainter, which mirrors the
``automatic`` / ``oracle_mask`` split already used by the crash benchmark.
"""

from .tv import tv_reconstruct
from .nlmeans import nlm_reconstruct
from .cs import cs_reconstruct
from .gpr import gp_reconstruct

BASELINES = {
    "tv": tv_reconstruct,
    "nlm": nlm_reconstruct,
    "cs": cs_reconstruct,
    "gp": gp_reconstruct,
}

LABELS = {
    "tv": "Total variation",
    "nlm": "Non-local means",
    "cs": "Compressed sensing",
    "gp": "Gaussian process",
}

REFS = {"tv": 62, "nlm": 63, "cs": 64, "gp": 65}

__all__ = ["BASELINES", "LABELS", "REFS",
           "tv_reconstruct", "nlm_reconstruct", "cs_reconstruct", "gp_reconstruct"]
