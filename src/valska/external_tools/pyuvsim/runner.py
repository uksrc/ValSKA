"""Runner abstractions for executing pyuvsim via conda or containers."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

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
pyuvsimInstall = PyuvsimInstall
