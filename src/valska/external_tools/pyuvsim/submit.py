"""Submission helpers for pyuvsim prepared run directories."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal
from warnings import warn

from valska.external_tools.common.submit import (
    _RECORD,
    InvalidArgumentError,
    JobsFile,
    MissingDependencyError,
    RunOptions,
    Stage,
    StageType,
    SubmitPlan,
    ensure_script_exists,
    get_path_from_artefacts,
    run_sbatch,
    submit_tool_run,
)

_STAGE = Literal["simulate", "all"]


#####################################################
# Maintain compatibility with previous public methods


def submit_pyuvsim_run(
    run_dir: Path,
    *,
    stage: _STAGE = "all",
    sbatch_exe: str = "sbatch",
    dry_run: bool = False,
    force: bool = False,
    record: _RECORD = "jobs.json",
) -> dict[str, Any]:
    """Compatibility wrapper around submit_tool_run."""

    warn(
        "'submit_pyuvsim_run' is deprecated; use 'submit_tool_run' instead.",
        DeprecationWarning,
        stacklevel=2,
    )

    return submit_tool_run(
        run_dir,
        stage_id=stage,
        submit_plan=PyuvsimSubmitPlan,
        options=RunOptions(
            sbatch_exe=sbatch_exe,
            dry_run=dry_run,
            force=force,
            record=record,
        ),
    )


#####################################################


class PyuvsimStageType(StageType):
    @staticmethod
    def simulate_setup(
        plan: PyuvsimSubmitPlan,
        result: dict[str, Any],
    ) -> dict[str, Any]:

        ensure_script_exists(plan.simulate_script, "simulate")

        if plan.beamcheck_script is not None:
            ensure_script_exists(plan.beamcheck_script, "beamcheck")

        jobs = result.get("jobs") or {}

        # --------------------
        # Simulate submission
        # --------------------
        jobid, cmd = run_sbatch(
            plan.simulate_script,
            dependency_afterok=None,
            sbatch_exe=plan.options.sbatch_exe,
            cwd=plan.run_dir,
            dry_run=plan.options.dry_run,
        )
        result["commands"].append(cmd)

        jobs["simulate"] = {
            "script": str(plan.simulate_script),
            "job_id": jobid,
        }
        result["jobs"] = jobs

        # Start beam check if required
        if plan.beamcheck_script is not None:
            jobid, cmd = run_sbatch(
                plan.beamcheck_script,
                sbatch_exe=plan.options.sbatch_exe,
                cwd=plan.run_dir,
                dry_run=plan.options.dry_run,
            )
            result["commands"].append(cmd)
            result["jobs"]["beamcheck"] = {
                "script": str(plan.beamcheck_script),
                "job_id": jobid,
            }

        return result

    # To make beamcheck a separate stage add stage method here.
    # @staticmethod
    # def beamcheck_setup(
    #     plan: PyuvsimSubmitPlan,
    #     result: dict[str, Any],
    # ) -> dict[str, Any]:

    SIMULATE = Stage(name="simulate", method=simulate_setup)
    # BEAMCHECK = Stage(name="beamcheck", method=beamcheck_setup)


@dataclass
class PyuvsimRunOptions(RunOptions):
    beamcheck: bool = True
    beamcheck_log_suffix: str = ".beamcheck.log"
    beamcheck_fig_suffix: str = ".beamcheck.png"


#     # Specify fields which should go into the jobs file
#     # and what their jobs.json names are.
#     # see BayesEorJobsFile class definition
#     output_fields: ClassVar[dict[str, str]] = {
#         **RunOptions.output_fields,
#         #"hypothesis": "hypothesis",
#     }


# class PyuvsimJobsFile(JobsFile):
# extra_fields = [("hypothesis", "")]


@dataclass()
class PyuvsimSubmitPlan(SubmitPlan[RunOptions]):
    """Resolved paths needed to submit a prepared BayesEoR run."""

    simulate_script: Path = field(init=False)
    beamcheck_script: Path | None = field(init=False)

    def __post_init__(self):
        super().__post_init__()

        self.requested_stages = self.resolve_stages(self.stage_id)

        self.jobs_file = JobsFile()

        manifest = self.load_manifest()

        artefacts = manifest.get("artefacts", {})
        if not isinstance(artefacts, dict):
            raise MissingDependencyError(
                "manifest['artefacts'] is missing or not a dict"
            )

        simulate_script = get_path_from_artefacts(
            artefacts, "submit_sh_simulate", required=True
        )
        beamcheck_script = get_path_from_artefacts(
            artefacts, "submit_sh_beamcheck", required=False
        )

        self.simulate_script = self.normalise_path(simulate_script)  # type: ignore[assignment]
        self.beamcheck_script = self.normalise_path(beamcheck_script)

    def resolve_stages(self, stage: str) -> list[Stage]:
        """Resolve Pyuvsim stages"""

        # These are the possible stages for this module
        stages = {
            "simulate": [PyuvsimStageType.SIMULATE],
            # "beamcheck": [PyuvsimStageType.BEAMCHECK],
            "all": [PyuvsimStageType.SIMULATE],
        }

        try:
            return [stage_type.value for stage_type in stages[stage]]
        except KeyError:
            raise InvalidArgumentError(
                f"Unknown Pyuvsim submission stage: {stage}"
            )

    def check_no_existing_jobs(self, force: bool):
        """
        Checks that jobs.json does not already contain entries for
        SIMULATE stage.
        If jobs are found, raises an exception (unless force=True)
        """
        existing_jobs = self.load_jobs()

        # Second-line guardrail: refuse re-submission if simulate is already recorded,
        # unless force=True.
        if existing_jobs is not None and not force:
            jobs = (
                existing_jobs.get("jobs")
                if isinstance(existing_jobs, dict)
                else None
            )
            if isinstance(jobs, dict):
                sim = jobs.get("simulate")
                if isinstance(sim, dict) and sim.get("job_id"):
                    raise InvalidArgumentError(
                        f"Simulate job already recorded in jobs.json for {self.run_dir}. "
                        "Refusing to submit again. Use --force or --resubmit."
                    )
                # Check the beamcheck job here?
