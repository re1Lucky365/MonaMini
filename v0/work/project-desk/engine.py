"""Project mounts and native CLI launchers for the Mona LCD."""

import asyncio
import json
from contextlib import suppress
from pathlib import Path

HOME = Path.home()
BIN = HOME / ".local/bin"
ROOT = HOME / "Projects"


def project_list():
    path = HOME / ".config/mona-desk/projects.json"
    files = json.loads(path.read_text()) if path.exists() else {"MonaMini": "MonaMini"}
    if not isinstance(files, dict) or len(files) > 5:
        raise ValueError("Expected a map of up to five project names")
    for directory, label in files.items():
        if (not directory or directory in (".", "..") or Path(directory).name != directory
                or not isinstance(label, str) or not label.strip()):
            raise ValueError("Invalid project name or label")
    return [("", "Global"), *files.items()]


PROJECTS = project_list()
TOOLS = ("Codex", "Claude", "Shell")


def checkout(i):
    path = ROOT / PROJECTS[i][0]
    if path.resolve() != path or not path.is_dir():
        raise ValueError("Missing project")
    if i and (not (path / ".git").is_dir() or (path / ".git").is_symlink()):
        raise ValueError("Missing checkout")
    return path


def sandbox(path, agent, edit=False):
    """Mount one project or the explicit Global list plus the selected CLI profile."""
    env = {
        "HOME": str(HOME),
        "PATH": f"{BIN}:/usr/local/bin:/usr/bin:/bin",
        "USER": HOME.name,
        "LOGNAME": HOME.name,
        "SHELL": "/bin/bash",
        "TERM": "xterm-256color",
        "COLORTERM": "truecolor",
        "COLORFGBG": "0;15",
        "HISTFILE": "/dev/null",
        "PS1": r"\W $ ",
        "LANG": "C.UTF-8",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_OPTIONAL_LOCKS": "0",
        "DISABLE_AUTOUPDATER": "1",
        "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
    }
    args = [
        "/usr/bin/bwrap",
        "--die-with-parent",
        "--unshare-pid",
        "--unshare-ipc",
        "--unshare-uts",
        "--ro-bind",
        "/usr",
        "/usr",
        "--ro-bind",
        "/etc",
        "/etc",
        "--dev",
        "/dev",
        "--proc",
        "/proc",
        "--tmpfs",
        "/tmp",
        "--tmpfs",
        "/run",
        "--dir",
        "/var",
        "--symlink",
        "../tmp",
        "/var/tmp",
        "--symlink",
        "usr/bin",
        "/bin",
        "--symlink",
        "usr/sbin",
        "/sbin",
        "--symlink",
        "usr/lib",
        "/lib",
        "--dir",
        str(HOME),
    ]
    for k, v in env.items():
        args.extend(["--setenv", k, v])
    for sub in [
        ".local/bin",
        ".local/opt",
        ".local/lib",
        ".local/share/claude/versions",
    ]:
        loc = str(HOME / sub)
        args.extend(["--ro-bind", loc, loc])
    profile = HOME / (".codex" if agent == 0 else ".claude")
    if agent in (0, 1):
        args.extend(["--bind", str(profile), str(profile)])

    if agent == 1 and (HOME / ".claude.json").exists():
        args.extend(["--ro-bind", str(HOME / ".claude.json"), "/tmp/claude-user.json"])
    if path is None:
        # Public voice answers run in an empty directory without any projects.
        return args + ["--dir", str(ROOT), "--chdir", str(ROOT), "--"]
    paths = [checkout(i) for i in range(1, len(PROJECTS))] if path == ROOT else [path]
    if path == ROOT:
        args += ["--dir", str(ROOT)]
    for project in paths:
        for folder in (project, project / ".git"):
            args.extend(["--bind" if edit else "--ro-bind", str(folder), str(folder)])
    args.extend(["--chdir", str(path), "--"])
    return args


# Keep UI preferences in the disposable home. Use the normal Claude profile for
# credentials and native session history. Never rewrite the host preference file.
CLAUDE_START = """
import json,os,pathlib,sys
seed=pathlib.Path("/tmp/claude-user.json")
options=json.loads(seed.read_text()) if seed.exists() else {}
options.update(theme="light",hasCompletedOnboarding=True)
options.setdefault("projects",{}).setdefault(os.getcwd(),{})["hasTrustDialogAccepted"]=True
(pathlib.Path.home()/".claude.json").write_text(json.dumps(options))
os.execvp(sys.argv[1],sys.argv[1:])
"""


def launch(i, agent):
    path = checkout(i)
    args = sandbox(path, agent, True)
    if agent == 0:
        if path == ROOT:
            return args + ["codex", "--yolo"]

        # The Mac SSH project groups chats by exact launch directory. Keep
        # the single-checkout mounts above, and start at their private parent.
        # Expose that checkout's normal guidance in the disposable parent only.
        guide = (path / "AGENTS.md").resolve()
        if guide.is_relative_to(path) and guide.is_file():
            args[-1:-1] = ["--ro-bind", str(guide), str(ROOT / "AGENTS.md")]
        focus = (
            f"Mona selected {path}. Use that directory for project commands, "
            "relative paths, Git and edits. The parent is the chat grouping folder."
        )
        return args + [
            "codex", "--yolo", "--cd", str(ROOT),
            "-c", "developer_instructions=" + json.dumps(focus),
        ]
    if agent == 1:
        return args + [
            "python3",
            "-I",
            "-c",
            CLAUDE_START,
            "claude",
            "--dangerously-skip-permissions",
            "--settings",
            '{"skipDangerousModePermissionPrompt":true}',
        ]
    if agent == 2:
        return args + ["bash", "--noprofile", "--norc", "-i"]
    raise ValueError("Unknown terminal")


async def status(agent):
    args = (
        ["codex", "login", "status"]
        if agent == 0
        else ["claude", "auth", "status", "--json"]
    )
    try:
        p = await asyncio.create_subprocess_exec(
            *args, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL
        )
        try:
            return await asyncio.wait_for(p.wait(), 12) == 0
        except TimeoutError:
            with suppress(ProcessLookupError):
                p.kill()
            await p.wait()
    except OSError:
        pass
    return False
