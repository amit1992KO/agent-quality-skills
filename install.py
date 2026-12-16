"""Copy all four skills to one existing project. Uses only the standard library."""

import argparse
from pathlib import Path

SOURCE = Path(__file__).resolve().parent / ".claude" / "skills"
FILES = {
    "continuous-improvement": (
        "LICENSE",
        "SKILL.md",
        "agents/openai.yaml",
        "references/cycle.md",
        "references/learning.md",
        "references/audit.md",
        "scripts/route.py",
    ),
    "build-evals": (
        "LICENSE",
        "SKILL.md",
        "agents/openai.yaml",
        "references/execution.md",
        "scripts/local_experiment.py",
        "scripts/test_local_experiment.py",
    ),
    "improve-with-evals": (
        "LICENSE",
        "SKILL.md",
        "agents/openai.yaml",
        "references/evidence.md",
        "references/loop.md",
        "scripts/compare_runs.py",
        "scripts/test_compare_runs.py",
    ),
    "trace-what-matters": (
        "LICENSE",
        "SKILL.md",
        "agents/openai.yaml",
        "assets/check-proof.rq",
        "assets/decisions.rq",
        "assets/history.rq",
        "assets/quality.shacl.ttl",
        "assets/quality.ttl",
        "assets/stage.md",
        "references/activation.md",
        "references/discovery.md",
        "references/evals-handoff.md",
        "references/ontology.md",
        "references/process.md",
        "references/stage-work.md",
        "scripts/test_tracker_check.py",
        "scripts/tracker_check.py",
    ),
}
FOLDERS = {"codex": ".agents", "claude": ".claude"}


def install(project: Path, agent: str) -> Path:
    project = project.resolve(strict=True)
    if not project.is_dir():
        raise NotADirectoryError(str(project))
    parent = project / FOLDERS[agent] / "skills"
    if parent.parent.is_symlink() or parent.is_symlink():
        raise ValueError(f"Check the linked destination before installing: {parent}")
    for name, files in FILES.items():
        source, dest = SOURCE / name, parent / name
        if dest.exists() or dest.is_symlink():
            raise FileExistsError(f"Existing skill, no files copied: {dest}")
        for relative in files:
            path = source / relative
            if path.resolve() != path or not path.is_file():
                raise FileNotFoundError(f"Missing or linked source: {path}")
    parent.mkdir(parents=True, exist_ok=True)
    for name, files in FILES.items():
        (parent / name).mkdir()
        for relative in files:
            output = parent / name / relative
            output.parent.mkdir(exist_ok=True)
            with output.open("xb") as stream:
                stream.write((SOURCE / name / relative).read_bytes())
    return parent


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent", choices=tuple(FOLDERS), required=True)
    parser.add_argument("--project", type=Path, required=True)
    args = parser.parse_args()
    try:
        dest = install(args.project, args.agent)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(f"Installed {len(FILES)} skills in {dest}")


if __name__ == "__main__":
    main()
