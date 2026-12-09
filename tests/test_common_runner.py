from pathlib import Path

import pytest

from valska.external_tools.common.runner import (
    CondaRunner,
    ContainerRunner,
)


def test_condarunner_no_activation_returns_empty_prefix():
    runner = CondaRunner(
        conda_activate=None,
        env_name=None,
    )

    assert runner.bash_prefix == ""


def test_condarunner_rejects_partial_activation_config():
    runner = CondaRunner(
        conda_activate="source /opt/conda/etc/profile.d/conda.sh",
        env_name=None,
    )

    with pytest.raises(
        ValueError,
        match="must both be set",
    ):
        _ = runner.bash_prefix


def test_containerrunner_python_exe():
    runner = ContainerRunner(
        apptainer_exe="apptainer",
        image_path=Path("/tmp/pyuvsim.sif"),
        bind_paths=(
            Path("/data"),
            Path("/scratch"),
        ),
    )

    assert runner.python_exe == [
        "apptainer",
        "exec",
        "--bind",
        "/data",
        "--bind",
        "/scratch",
        "/tmp/pyuvsim.sif",
        "python",
    ]
