# -*- coding: utf-8 -*-
"""VortexCode CLI integration + a Python-3.8-friendly free-LLM fallback CLI.

The full VortexCode harness is installed from GitHub into the Aaron AppData
directory. On Windows 7 / Python 3.8 (or when the heavyweight install is not
possible) Aaron uses a lite CLI that runs on the same free LLM API pool.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Callable, Dict, List, Optional

from aaron_ai.platform_compat import (
    GITHUB_REPO_URL,
    is_windows,
    open_url,
    terminal_command,
)
from aaron_ai.services.installer import (
    ExecutionResult,
    build_vortex_plan,
    execute_plan,
    venv_python,
    vortex_target_dir,
)
from aaron_ai.services.system_probe import SystemProfile

LogCallback = Callable[[str], None]


def vortex_dir() -> Path:
    return vortex_target_dir()


def lite_script_path() -> Path:
    return vortex_dir() / "vortex_lite.py"


def launcher_path() -> Path:
    return vortex_dir() / ("vortex.cmd" if is_windows() else "vortex.sh")


def is_installed() -> bool:
    target = vortex_dir()
    if not target.is_dir():
        return False
    py = venv_python(target / ".venv")
    if not py.is_file():
        return False
    if (target / "pyproject.toml").is_file():
        return True
    return lite_script_path().is_file()


def is_lite_install() -> bool:
    target = vortex_dir()
    return (target / "vortex_lite.py").is_file() and not (target / "pyproject.toml").is_file()


def install(
    profile: Optional[SystemProfile] = None,
    use_ai: bool = True,
    dry_run: bool = False,
    log: Optional[LogCallback] = None,
) -> ExecutionResult:
    plan = build_vortex_plan(profile=profile, use_ai=use_ai, log=log)
    return execute_plan(plan, log=log, dry_run=dry_run)


def cli_command(task: Optional[str] = None) -> Optional[List[str]]:
    """Returns the argv for the installed Vortex CLI (or the lite CLI)."""
    target = vortex_dir()
    if not is_installed():
        return None
    py = venv_python(target / ".venv")
    if lite_script_path().is_file() and not (target / "pyproject.toml").is_file():
        argv = [str(py), str(lite_script_path())]
    else:
        argv = [str(py), "-m", "vortexcode"]
    if task:
        argv += ["run", "-p", task]
    return argv


def launch_external(task: Optional[str] = None) -> bool:
    argv = cli_command(task)
    if not argv:
        return False
    cmd = terminal_command(argv)
    if cmd:
        try:
            subprocess.Popen(cmd, cwd=str(vortex_dir()))
            return True
        except Exception:
            pass
    return launch_embedded(task) is not None


def launch_embedded(task: Optional[str] = None) -> Optional[subprocess.Popen]:
    """Starts the CLI with pipes so a GUI console can stream its output."""
    argv = cli_command(task)
    if not argv:
        return None
    env = dict(os.environ)
    env.setdefault("PYTHONUNBUFFERED", "1")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    creationflags = 0x08000000 if is_windows() else 0
    try:
        return subprocess.Popen(
            argv,
            cwd=str(vortex_dir()),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            env=env,
            creationflags=creationflags,
        )
    except Exception:
        return None


def status() -> Dict[str, object]:
    return {
        "installed": is_installed(),
        "lite": is_lite_install(),
        "dir": str(vortex_dir()),
        "launcher": str(launcher_path()),
        "source": GITHUB_REPO_URL,
    }


# --------------------------------------------------------------------- fallback CLI

def _print(text: str = "") -> None:
    try:
        print(text, flush=True)
    except Exception:
        pass


def _router():
    from aaron_ai.core.free_llm_router import get_free_router

    return get_free_router()


def _banner() -> None:
    _print("=" * 72)
    _print("  ⚡ VORTEX LITE CLI — бесплатные LLM API без подписок и ключей")
    _print("  Источник: " + GITHUB_REPO_URL)
    _print("  Команды: /models  /model <id|auto>  /apikey <prov> <key>  /refresh  /help  /exit")
    _print("=" * 72)


def run_fallback_cli() -> int:
    """A small interactive console that works on Python 3.8+ and any OS."""
    router = _router()
    _banner()
    history: List[Dict[str, str]] = []
    while True:
        try:
            line = input("vortex> ").strip()
        except (EOFError, KeyboardInterrupt):
            _print("\nВыход.")
            return 0
        if not line:
            continue
        low = line.lower()
        if low in ("/exit", "/quit", "exit", "quit"):
            return 0
        if low in ("/help", "help"):
            _print("Обычный текст — запрос к бесплатному пулу. /models — статус, /model <id|auto>, /apikey, /refresh, /exit.")
            continue
        if low == "/models":
            for item in router.list_nodes_status()[:40]:
                _print(f"{item.get('id'):<44} {item.get('provider',''):<14} {item.get('state','')} health={item.get('health_score','')}")
            continue
        if low.startswith("/model"):
            spec = line[6:].strip()
            if spec:
                _print(router.set_preferred_model(spec or "auto"))
            else:
                _print(router.get_preferred_model())
            continue
        if low.startswith("/apikey"):
            parts = line.split(maxsplit=2)
            if len(parts) < 3:
                _print("Использование: /apikey groq <ключ>")
                continue
            _print(router.set_api_key(parts[1], parts[2]))
            continue
        if low == "/refresh":
            _print(json.dumps(router.refresh_catalog(force=True), ensure_ascii=False)[:2000])
            continue
        history.append({"role": "user", "content": line})
        try:
            _print("…")
            result = router.chat_completion(
                [{"role": "system", "content": "You are a concise, helpful coding assistant. Reply in the user's language."}] + history[-16:],
                temperature=0.2,
                max_tokens=2048,
                stream=False,
            )
            answer = str(result.get("content") or "").strip()
            _print(answer)
            history.append({"role": "assistant", "content": answer})
        except KeyboardInterrupt:
            _print("\n[остановлено]")
        except Exception as exc:
            _print(f"[ошибка] {exc}")


def one_shot(prompt: str, log: Optional[LogCallback] = None) -> str:
    """Calls the free pool directly (used by the GUI console)."""
    try:
        router = _router()
        result = router.chat_completion(
            [
                {"role": "system", "content": "You are VortexCode CLI, a concise coding assistant."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            max_tokens=2048,
            stream=False,
        )
        return str(result.get("content") or "").strip()
    except Exception as exc:
        if log:
            log(f"Vortex free pool error: {exc}")
        return f"[ошибка] {exc}"


def open_github() -> bool:
    return open_url(GITHUB_REPO_URL)


if __name__ == "__main__":
    sys.exit(run_fallback_cli())
