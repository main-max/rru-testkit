"""现场留存与失败钩子用例。"""

import json
import subprocess
import sys
from pathlib import Path

from rru_testkit.exceptions import CaseAssertionError
from rru_testkit.report.artifacts import ArtifactStore, safe_name


def test_safe_name() -> None:
    assert safe_name("tests/test_a.py::test_b[bw=20]") == "tests_test_a.py_test_b_bw_20"
    assert safe_name("///") == "case"


def test_store_custom_run_id(tmp_path: Path) -> None:
    store = ArtifactStore(tmp_path, run_id="run-1")
    case = store.case("demo")
    assert case.directory == tmp_path / "run-1" / "demo"
    assert case.directory.is_dir()


def test_store_default_run_id(tmp_path: Path) -> None:
    store = ArtifactStore(tmp_path)
    assert len(store.run_id) == 15
    assert store.run_id[8] == "-"


def test_save_files(tmp_path: Path) -> None:
    case = ArtifactStore(tmp_path, run_id="r").case("c")
    assert case.save_text("raw.txt", "trace").read_text(encoding="utf-8") == "trace"
    assert case.save_bytes("shot.png", b"\x89PNG").read_bytes() == b"\x89PNG"
    data = json.loads(case.save_json("meta.json", {"a": 1}).read_text(encoding="utf-8"))
    assert data == {"a": 1}


def test_save_known_exception(tmp_path: Path) -> None:
    case = ArtifactStore(tmp_path, run_id="r").case("c")
    exc = CaseAssertionError("超限", expected=1, actual=2, case="aclr")
    payload = json.loads(case.save_exception(exc).read_text(encoding="utf-8"))
    assert payload["type"] == "CaseAssertionError"
    assert payload["category"] == "case"
    assert payload["context"]["expected"] == 1


def test_save_unknown_exception(tmp_path: Path) -> None:
    case = ArtifactStore(tmp_path, run_id="r").case("c")
    payload = json.loads(case.save_exception(ValueError("bad")).read_text(encoding="utf-8"))
    assert payload["type"] == "ValueError"
    assert payload["category"] == "unknown"
    assert payload["message"] == "bad"


def test_failure_artifacts_end_to_end(tmp_path: Path) -> None:
    (tmp_path / "test_boom.py").write_text(
        "def test_boom():\n"
        "    print('stdout-line')\n"
        "    assert False, 'boom'\n"
        "\n"
        "def test_attach(artifacts):\n"
        "    artifacts.save_text('raw.txt', 'trace-data')\n",
        encoding="utf-8",
    )
    artifacts_dir = tmp_path / "art"
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "test_boom.py",
            "-q",
            "--artifacts-dir",
            str(artifacts_dir),
            "-p",
            "no:cacheprovider",
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 1, proc.stdout + proc.stderr

    result_files = list(artifacts_dir.rglob("result.json"))
    assert len(result_files) == 1
    case_dir = result_files[0].parent
    result = json.loads(result_files[0].read_text(encoding="utf-8"))
    assert result["phase"] == "call"
    assert "boom" in result["longrepr"]
    assert (case_dir / "stdout.log").read_text(encoding="utf-8").strip() == "stdout-line"
    error = json.loads((case_dir / "error.json").read_text(encoding="utf-8"))
    assert error["type"] == "AssertionError"

    raw = list(artifacts_dir.rglob("raw.txt"))
    assert raw and raw[0].read_text(encoding="utf-8") == "trace-data"
