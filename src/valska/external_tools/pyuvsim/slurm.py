"""Compatibility wrapper."""

from warnings import warn

from valska.external_tools.common.slurm import (
    render_submit_script as _common_render_submit_script,
)
from valska.external_tools.pyuvsim import TOOL_NAME
from valska.external_tools.pyuvsim.setup import prepare_pyuvsim_commands

__all__ = [
    "render_submit_script",
]


# Maintain old method for compatability
def render_submit_script(
    *,
    runner,
    install,
    config_yaml,
    run_dir,
    slurm=None,
    mode="simulate",
):

    warn(
        "'pyuvsim.slurm.render_submit_script' is deprecated; use 'common.slurm.render_submit_script' instead.",
        DeprecationWarning,
        stacklevel=2,
    )

    if mode != "simulate":
        raise ValueError("mode must be: 'simulate'")

    command = prepare_pyuvsim_commands(
        runner=runner,
        install=install,
        config_yaml=config_yaml,
    )

    return _common_render_submit_script(
        command=command,
        runner=runner,
        config_yaml=config_yaml,
        run_dir=run_dir,
        slurm=slurm,
        mode="cpu",
        tool_name=TOOL_NAME,
    )
