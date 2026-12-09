"""Runner abstractions for executing external tools via conda or containers."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ToolInstall:
    """
    Stores where the external tool lives. Object that inherit
    may expand this to other installation properties.
    """

    install_path: Path

    @property
    def repo_path(self) -> Path:
        """Backward compatibility alias."""
        return self.install_path


@dataclass(frozen=True)
class CondaRunner:
    """
    Run the tool via a named conda environment.

    conda_activate should point to conda.sh (or equivalent) so that
    `conda activate` works inside non-interactive batch shells (slurm).
    """

    conda_activate: (
        str | None  # e.g. "source /path/to/miniconda3/etc/profile.d/conda.sh"
    )
    env_name: str | None  # e.g. "bayeseor"

    @property
    def bash_prefix(self) -> str:
        """Return shell lines to activate the conda environment."""

        # TODO: replace these with a new SystemRunner which
        # doesn't activate a new conda environment.
        if not self.conda_activate and not self.env_name:
            return ""

        if not self.conda_activate or not self.env_name:
            raise ValueError(
                "conda_activate and env_name must both be set, or both be None"
            )

        return f"{self.conda_activate}\nconda activate {self.env_name}\n"

    @property
    def python_exe(self) -> list[str]:
        return ["python"]


@dataclass(frozen=True)
class ContainerRunner:
    """
    Future: Run the tool inside a container (Apptainer/Singularity).

    This is included now so we don’t need to redesign the API later.
    The only thing that should change is how we construct the command line;
    config rendering and output directory conventions stay identical.

    Example future command:
      apptainer exec --bind <binds> <image.sif> python <run-analysis.py> <config.yaml>
    """

    apptainer_exe: str  # "apptainer" or "singularity"
    image_path: Path
    bind_paths: tuple[Path, ...] = ()

    @property
    def bash_prefix(self) -> str:
        return ""

    @property
    def python_exe(self) -> list[str]:

        bind_args = []
        for path in self.bind_paths:
            bind_args.extend(["--bind", str(path)])

        return [
            self.apptainer_exe,
            "exec",
            *bind_args,
            str(self.image_path),
            "python",
        ]
