import json
from pathlib import Path

from tests.utils import mock_sbatch, write_pyuvsim_submit_fixture
from valska.external_tools.common.submit import RunOptions, submit_tool_run
from valska.external_tools.pyuvsim.submit import PyuvsimSubmitPlan


def test_submit_pyuvsim_run_exists():
    """Test for backwards compatibility"""
    from valska.external_tools.pyuvsim import submit_pyuvsim_run

    assert callable(submit_pyuvsim_run)


def test_pyuvsim_install_alias():
    """Test for backwards compatibility"""
    from valska.external_tools.pyuvsim.runner import (
        PyuvsimInstall,
        pyuvsimInstall,
    )

    assert issubclass(pyuvsimInstall, PyuvsimInstall)


def test_submit_all_preserves_stage_order_paths_and_jobs_json(
    tmp_path: Path,
    monkeypatch,
) -> None:
    """
    Tests end-to-end behaviour: submission order, script paths,
    command arguments, job IDs and persisted records.
    """

    run_dir = tmp_path

    write_pyuvsim_submit_fixture(run_dir)
    run_dir = run_dir.resolve()

    submissions = mock_sbatch(monkeypatch, "pyuvsim")

    result = submit_tool_run(
        run_dir,
        stage_id="all",
        submit_plan=PyuvsimSubmitPlan,
        options=RunOptions(
            sbatch_exe="fake-sbatch",
            dry_run=False,
        ),
    )

    # 1. Submissions occurred in expected order

    assert [s["script"].name for s in submissions] == [
        "submit_simulate.sh",
        "submit_beamcheck.sh",
    ]

    assert [s["job_id"] for s in submissions] == [
        "10101",
        "20202",
    ]

    assert all(s["cwd"] == run_dir for s in submissions)
    assert all(s["sbatch_exe"] == "fake-sbatch" for s in submissions)
    assert all(s["dry_run"] is False for s in submissions)

    # 2. Returned commands preserve submission ordering

    assert len(result["commands"]) == 2

    assert "submit_simulate.sh" in result["commands"][0]
    assert "submit_beamcheck.sh" in result["commands"][1]

    # 3. Job metadata is preserved

    jobs = result["jobs"]

    assert "jobs" not in jobs
    assert set(jobs) == {"simulate", "beamcheck"}

    assert jobs["simulate"] == {
        "script": str(run_dir / "submit_simulate.sh"),
        "job_id": "10101",
    }

    assert jobs["beamcheck"] == {
        "script": str(run_dir / "submit_beamcheck.sh"),
        "job_id": "20202",
    }

    # 4. On-disk record matches returned record

    jobs_path = run_dir / "jobs.json"

    assert jobs_path.is_file()

    saved = json.loads(jobs_path.read_text(encoding="utf-8"))

    assert saved["jobs"]["simulate"] == jobs["simulate"]
    assert saved["jobs"]["beamcheck"] == jobs["beamcheck"]

    assert len(saved["history"]) == 1
    assert saved["history"][0]["stage"] == "all"
    assert saved["history"][0]["commands"] == result["commands"]

    assert saved == result


def test_build_submit_plan_resolves_relative_paths(
    tmp_path: Path,
) -> None:
    """Artefact paths are resolved relative to run_dir."""

    run_dir = tmp_path
    write_pyuvsim_submit_fixture(run_dir)

    plan = PyuvsimSubmitPlan(
        run_dir=run_dir, stage_id="simulate", options=RunOptions()
    )

    assert plan.simulate_script == (run_dir / "submit_simulate.sh").resolve()

    assert plan.beamcheck_script == (run_dir / "submit_beamcheck.sh").resolve()


def test_build_submit_plan_allows_missing_beamcheck(
    tmp_path: Path,
) -> None:
    """Beamcheck artefact is optional."""

    run_dir = tmp_path

    (run_dir / "manifest.json").write_text(
        json.dumps(
            {
                "artefacts": {
                    "submit_sh_simulate": "submit_simulate.sh",
                }
            }
        )
    )

    plan = PyuvsimSubmitPlan(
        run_dir=run_dir, stage_id="simulate", options=RunOptions()
    )

    assert plan.beamcheck_script is None


def test_submit_all_without_beamcheck_submits_simulate_only(
    tmp_path: Path,
    monkeypatch,
) -> None:
    """'all' should degrade cleanly to simulate when beamcheck is absent."""

    run_dir = tmp_path
    (run_dir / "submit_simulate.sh").write_text("#!/bin/bash\n")
    (run_dir / "manifest.json").write_text(
        json.dumps(
            {
                "artefacts": {
                    "submit_sh_simulate": "submit_simulate.sh",
                }
            }
        )
    )

    submissions = mock_sbatch(monkeypatch, "pyuvsim")

    result = submit_tool_run(
        run_dir,
        stage_id="all",
        submit_plan=PyuvsimSubmitPlan,
        options=RunOptions(
            sbatch_exe="fake-sbatch",
        ),
    )

    assert len(submissions) == 1

    assert submissions[0]["script"].name == "submit_simulate.sh"

    assert set(result["jobs"]) == {"simulate"}

    assert len(result["commands"]) == 1

    assert "submit_simulate.sh" in result["commands"][0]
