from pathlib import Path

import pytest

from valska.external_tools.common.runner import CondaRunner
from valska.external_tools.pyuvsim.runner import PyuvsimInstall
from valska.external_tools.pyuvsim.slurm import render_submit_script


def test_slurm_module_still_importable():
    import valska.external_tools.pyuvsim.slurm

    assert valska.external_tools.pyuvsim.slurm is not None


def test_render_submit_script_warns_deprecated_api():
    with pytest.warns(
        DeprecationWarning,
        match="deprecated",
    ):
        render_submit_script(
            install=PyuvsimInstall(),
            runner=CondaRunner(
                "source /opt/conda/etc/profile.d/conda.sh",
                "pyuvsim",
            ),
            config_yaml=Path("/tmp/config.yaml"),
            run_dir=Path("/tmp/run"),
        )


def test_render_submit_script_accepts_legacy_signature():
    script = render_submit_script(
        install=PyuvsimInstall(),
        runner=CondaRunner(
            "source /opt/conda/etc/profile.d/conda.sh",
            "pyuvsim",
        ),
        config_yaml=Path("/tmp/config.yaml"),
        run_dir=Path("/tmp/run"),
        mode="simulate",
    )

    assert "run_uvsim" in script


def test_render_submit_script_maps_simulate_mode_to_cpu():
    script = render_submit_script(
        install=PyuvsimInstall(),
        runner=CondaRunner(
            "source /opt/conda/etc/profile.d/conda.sh",
            "pyuvsim",
        ),
        config_yaml=Path("/tmp/config.yaml"),
        run_dir=Path("/tmp/run"),
        mode="simulate",
    )

    assert "timing-cpu-" in script
