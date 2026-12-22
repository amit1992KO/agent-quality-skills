"""Copy every skill into one existing project. Uses only the standard library."""

import argparse
from pathlib import Path

SOURCE = Path(__file__).resolve().parent / "skills"
FILES = {
    "goal-to-checks": (
        "LICENSE",
        "SKILL.md",
        "agents/openai.yaml",
        "references/interview.md",
    ),
    "build-evals": (
        "LICENSE",
        "SKILL.md",
        "agents/openai.yaml",
        "references/execution.md",
        "references/graders.md",
        "scripts/local_experiment.py",
    ),
    "ship-check": (
        "LICENSE",
        "SKILL.md",
        "agents/openai.yaml",
        "references/fair-comparison.md",
        "references/files.md",
        "references/rules.md",
        "scripts/quality.py",
    ),
    "result-check": (
        "LICENSE",
        "SKILL.md",
        "agents/openai.yaml",
        "references/files.md",
        "references/rules.md",
    ),
    "trace-what-matters": (
        "LICENSE",
        "SKILL.md",
        "agents/openai.yaml",
        "references/delivery.md",
    ),
    "continuous-improvement": (
        "LICENSE",
        "SKILL.md",
        "agents/openai.yaml",
        "references/audit.md",
        "references/choose.md",
        "references/cycle.md",
        "references/memory.md",
        "scripts/route.py",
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
