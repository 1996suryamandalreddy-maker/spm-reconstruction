"""Read the collaborator AFM acquisitions (``data/afm_richard/raw/*.pickle``).

The pickles were written with ``aespm`` and hold one unused ``torch`` tensor.
``AcquisitionUnpickler`` substitutes placeholders for exactly those class
references so that neither package is needed; everything else is unpickled
normally.  ``load_acquisition`` returns the dictionary the pickle holds; its
``"topo"`` entry has ``.data`` (channel planes; plane 0 is the Height trace,
plane 1 the Height retrace when eight planes are present) and ``.header``.
"""

from __future__ import annotations

import pickle
from pathlib import Path

import numpy as np


def _discard_torch_storage(_: bytes) -> None:
    """Avoid a heavyweight torch dependency for an unused tensor in the pickle."""
    return None


def _placeholder_tensor(_storage, _offset, size, _stride, *_) -> np.ndarray:
    return np.empty(tuple(size), dtype=np.float64)


class _IBWDataPlaceholder:
    """Minimal state carrier for the unavailable aespm.tools.IBWData class."""

    def __setstate__(self, state) -> None:
        if isinstance(state, dict):
            self.__dict__.update(state)
        else:
            self.__dict__["state"] = state


class AcquisitionUnpickler(pickle.Unpickler):
    def find_class(self, module: str, name: str):
        if (module, name) == ("torch.storage", "_load_from_bytes"):
            return _discard_torch_storage
        if (module, name) == ("torch._utils", "_rebuild_tensor_v2"):
            return _placeholder_tensor
        if (module, name) == ("aespm.tools", "IBWData"):
            return _IBWDataPlaceholder
        return super().find_class(module, name)



# Backwards-compatible alias for scripts and notebooks written against the old name.
_AcquisitionUnpickler = AcquisitionUnpickler


def load_acquisition(path):
    with Path(path).open("rb") as stream:
        return AcquisitionUnpickler(stream).load()
