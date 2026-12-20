"""Check Codex grouping without starting a terminal or connecting to any account."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import engine


def check():
    with TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        project = root / "sample"
        (project / ".git").mkdir(parents=True)
        (project / "guide.md").write_text("Example instructions")
        (project / "AGENTS.md").symlink_to("guide.md")
        with patch.multiple(
            engine,
            ROOT=root,
            PROJECTS=[("", "Global"), ("sample", "Sample"), ("other", "Other")],
        ):
            args = engine.launch(1, 0)
            assert args[args.index("--cd") + 1] == str(root)
            assert args[args.index("--chdir") + 1] == str(project)
            assert str(project) in json.loads(args[-1].split("=", 1)[1])
            assert str(root / "other") not in args
            assert str(root / "AGENTS.md") in args
            assert str(project / "guide.md") in args
            # Never promote an instruction symlink pointing outside the checkout.
            (project / "AGENTS.md").unlink()
            (root / "unrelated").write_text("Unrelated")
            (project / "AGENTS.md").symlink_to(root / "unrelated")
            assert str(root / "AGENTS.md") not in engine.launch(1, 0)
            for agent in (1, 2):
                cmd = engine.launch(1, agent)
                assert "--cd" not in cmd
                assert cmd[cmd.index("--chdir") + 1] == str(project)
    print("PASS Codex groups by Mona, with one selected checkout and its own guidance")


if __name__ == "__main__":
    check()
