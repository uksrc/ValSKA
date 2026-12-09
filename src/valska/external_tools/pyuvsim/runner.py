"""Runner abstractions for executing pyuvsim via conda or containers."""

from __future__ import annotations

import warnings
from dataclasses import dataclass
from pathlib import Path

# Public re-exports for backwards compatibility.
from valska.external_tools.common.runner import (
    CondaRunner as CondaRunner,
)
from valska.external_tools.common.runner import (
    ContainerRunner as ContainerRunner,
)
from valska.external_tools.common.runner import ToolInstall


@dataclass(frozen=True)
class PyuvsimInstall(ToolInstall):
    install_path: Path = Path()
    run_module: str = "pyuvsim.uvsim"
    run_function: str = "run_uvsim"


# Backwards compatibility alias
class pyuvsimInstall(PyuvsimInstall):
    def __init__(self, *args, **kwargs):
        warnings.warn(
            "pyuvsimInstall is deprecated and will be removed in a future "
            "release. Use PyuvsimInstall instead.",
            DeprecationWarning,
            stacklevel=2,
        )
        super().__init__(*args, **kwargs)
