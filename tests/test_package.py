"""A fresh checkout and an independent user project are the two entry points."""

import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "skills"
SKILLS = {
    "goal-to-checks",
    "build-evals",
    "ship-check",
    "result-check",
    "trace-what-matters",
    "continuous-improvement",
}


def install(project: Path, agent: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            str(ROOT / "install.py"),
            "--agent",
            agent,
            "--project",
            str(project),
        ],
        cwd=project,
        capture_output=True,
        text=True,
        timeout=10,
    )


@pytest.mark.parametrize(
    ("agent", "folder"), [("codex", ".agents"), ("claude", ".claude")]
)
def test_install_in_another_project(tmp_path: Path, agent: str, folder: str) -> None:
    result = install(tmp_path, agent)
    assert result.returncode == 0, result.stderr
    destination = tmp_path / folder / "skills"
    assert {p.name for p in destination.iterdir()} == SKILLS
    for name in SKILLS:
        skill = destination / name
        assert (skill / "LICENSE").read_bytes() == (ROOT / "LICENSE").read_bytes()
        expected = {
            path.relative_to(SOURCE / name)
            for path in (SOURCE / name).rglob("*")
            if path.is_file() and path.suffix in {".py", ".yaml", ".ttl", ".md", ".rq"}
        }
        actual = {
            path.relative_to(skill)
            for path in skill.rglob("*")
            if path.is_file() and path.name != "LICENSE"
        }
        assert actual == expected
        header, body = (skill / "SKILL.md").read_text().split("---", 2)[1:]
        meta = yaml.safe_load(header)
        assert meta["name"] == name and meta["description"].strip() and body.strip()
        ui = yaml.safe_load((skill / "agents/openai.yaml").read_text())
        assert "$" + name in ui["interface"]["default_prompt"]
        for page in skill.rglob("*.md"):
            for link in re.findall(r"\]\(([^)]+)\)", page.read_text()):
                if link.startswith(("http://", "https://", "#")):
                    continue
                resolved = (page.parent / link.split("#", 1)[0]).resolve()
                assert resolved.is_relative_to(destination) and resolved.exists(), link
    assert (ROOT / ".agents/skills").samefile(SOURCE)


def test_preflight_does_not_partially_install_on_conflict(tmp_path: Path) -> None:
    parent = tmp_path / ".agents/skills"
    existing = parent / "ship-check"
    existing.mkdir(parents=True)
    (existing / "SKILL.md").write_text("my customized version")
    result = install(tmp_path, "codex")
    assert result.returncode != 0 and "no files copied" in result.stderr
    assert list(parent.iterdir()) == [existing]
    assert (existing / "SKILL.md").read_text() == "my customized version"


def test_linked_destination_is_not_written(tmp_path: Path) -> None:
    other = tmp_path / "unrelated"
    other.mkdir()
    (tmp_path / ".claude").symlink_to(other, target_is_directory=True)
    assert install(tmp_path, "claude").returncode != 0
    assert not list(other.iterdir())


def test_copy_only_skill_assets(tmp_path: Path) -> None:
    import shutil

    checkout = tmp_path / "checkout"
    checkout.mkdir()
    shutil.copyfile(ROOT / "install.py", checkout / "install.py")
    local = checkout / "skills"
    shutil.copytree(SOURCE, local)
    folder = local / "build-evals"
    (folder / "private.json").write_text("unrelated")
    (folder / "cache.md").symlink_to(folder / "private.json")
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            str(checkout / "install.py"),
            "--agent",
            "codex",
            "--project",
            str(tmp_path),
        ],
        capture_output=True,
        timeout=10,
    )
    assert result.returncode == 0
    target = tmp_path / ".agents/skills/build-evals"
    assert not (target / "private.json").exists()
    assert not (target / "cache.md").exists()


@pytest.mark.parametrize("agent", ["codex", "claude"])
def test_installed_review(tmp_path: Path, agent: str) -> None:
    assert install(tmp_path, agent).returncode == 0
    folder = ".agents" if agent == "codex" else ".claude"
    router = tmp_path / folder / "skills/continuous-improvement/scripts/route.py"
    for flags, expected in [
        (["pending"], "wait"),
        (["coverage", "experiment"], "trace-what-matters"),
        (["judge"], "build-evals"),
        (["intent"], "goal-to-checks"),
        (["lesson"], "memory"),
        (["experiment"], "ship-check"),
        (["harm", "unknown"], "contain"),
        (["unknown", "experiment"], "investigate"),
        (["blocked", "experiment"], "stop"),
        (["unchanged"], "quiet"),
        # Harm that already happened outranks a missing permission.
        (["blocked", "harm"], "contain"),
    ]:
        result = subprocess.run(
            [sys.executable, "-I", "-B", str(router), *flags],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
        )
        assert result.stdout.strip() == expected
