# -*- coding: utf-8 -*-
"""Adaptive cross-platform installer / command planner for Aaron AI.

Highlights
----------
* Detects the OS, version and kernel and builds a command plan for that system.
* Windows 7/8 fall back to a portable ZIP install and Python 3.8 lite CLI mode.
* Linux 5.x+ and macOS use a normal venv install.
* The plan can be refined by the free VortexCode LLM pool ("AI selects the
  commands") but every AI command is validated against an allow-list before it
  is ever executed — the app never runs arbitrary model output.
* All actions are logged; the UI can show them silently in the background.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Callable, Dict, List, Optional
import urllib.request
import zipfile

from aaron_ai.integrations.lite_cli_template import LITE_CLI_SOURCE
from aaron_ai.platform_compat import (
    GITHUB_ZIP_URL,
    GITHUB_REPO_URL,
    is_macos,
    is_windows,
    run_python,
    run_shell,
)
from aaron_ai.services.system_probe import SystemProfile, detect_system

LogCallback = Callable[[str], None]
ProgressCallback = Callable[[float, str], None]

_SAFE_BINARIES = {
    "python", "python3", "py", "pip", "pip3", "git", "apt", "apt-get", "dnf", "pacman",
    "zypper", "apk", "brew", "port", "winget", "choco", "scoop", "curl", "wget", "tar",
    "unzip", "powershell", "pwsh", "cmd", "ver", "uname", "sw_vers", "systeminfo",
    "findstr", "echo", "mkdir", "xcopy", "copy", "set", "export", "chmod", "ls", "dir",
}

_DANGEROUS_PATTERNS = [
    r"rm\s+-rf\s+/(?:\s|$)", r"\bmkfs\b", r"\bdd\s+if=", r"\bformat\s+[a-zA-Z]:", r"del\s+/f\s+/s\s+/q\s+[a-zA-Z]:\\",
    r"\bshutdown\b", r"diskpart", r"bcdedit", r"reg\s+delete", r"remove-item\s+-recurse.*c:\\",
    r"invoke-expression", r"\biex\b", r"curl[^|]*\|\s*(?:sh|bash)", r"wget[^|]*\|\s*(?:sh|bash)",
    r":\(\)\s*\{", r"chmod\s+-R\s+777\s+/", r"sudo\s+rm\s+-rf", r">\s*/dev/sd", r"shred\b",
]


@dataclass
class PlanStep:
    title: str
    kind: str = "shell"  # shell | python
    commands: List[str] = field(default_factory=list)
    handler: str = ""
    args: Dict[str, object] = field(default_factory=dict)
    optional: bool = False
    needs_admin: bool = False
    note: str = ""


@dataclass
class InstallPlan:
    action: str
    profile: SystemProfile
    target_dir: str
    mode: str  # full | lite
    steps: List[PlanStep] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    ai_notes: str = ""
    created_at: str = ""

    def to_dict(self) -> Dict:
        data = asdict(self)
        data["profile"] = self.profile.to_dict()
        return data

    def describe(self) -> str:
        lines = [
            f"Action: {self.action}",
            f"System: {self.profile.pretty()}",
            f"Target: {self.target_dir}",
            f"Mode: {self.mode}",
        ]
        if self.ai_notes:
            lines.append(f"AI: {self.ai_notes}")
        for idx, step in enumerate(self.steps, 1):
            lines.append(f"{idx}. [{step.kind}] {step.title}")
            for cmd in step.commands:
                lines.append(f"    $ {cmd}")
            if step.note:
                lines.append(f"    # {step.note}")
        if self.warnings:
            lines.append("Warnings: " + "; ".join(self.warnings))
        return "\n".join(lines)


def _app_data_dir() -> Path:
    """Standalone AppData lookup (kept dependency-free for the installer)."""
    if is_windows():
        base = os.environ.get("APPDATA") or os.path.expanduser(r"~\AppData\Roaming")
        path = Path(base) / "AaronAI"
    elif is_macos():
        path = Path.home() / "Library" / "Application Support" / "AaronAI"
    else:
        path = Path(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")) / "aaronai"
    try:
        path.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass
    return path


def vortex_target_dir() -> Path:
    return _app_data_dir() / "vendor" / "vortexcode"


def venv_python(venv_dir: Path) -> Path:
    if is_windows():
        return venv_dir / "Scripts" / "python.exe"
    return venv_dir / "bin" / "python"


def _preflight_commands(profile: SystemProfile) -> List[str]:
    if profile.os_family == "windows":
        return [
            "ver",
            'systeminfo | findstr /B /C:"OS Name" /C:"OS Version"',
            "python --version",
        ]
    if profile.os_family == "macos":
        return ["sw_vers", "uname -r", "python3 --version"]
    return ["uname -r", "cat /etc/os-release 2>/dev/null | head -5", "python3 --version"]


def python_is_modern() -> bool:
    return sys.version_info >= (3, 10)


def build_vortex_plan(
    profile: Optional[SystemProfile] = None,
    target_dir: Optional[Path] = None,
    use_ai: bool = False,
    log: Optional[LogCallback] = None,
) -> InstallPlan:
    profile = profile or detect_system()
    target = Path(target_dir) if target_dir else vortex_target_dir()
    target.parent.mkdir(parents=True, exist_ok=True)
    mode = "full" if python_is_modern() else "lite"
    if profile.os_family == "windows" and profile.windows_build and profile.windows_build < 10240:
        mode = "lite"  # Windows 7/8: portable ZIP + Python 3.8 lite CLI
    warnings: List[str] = []
    if profile.os_family == "windows" and profile.windows_build and profile.windows_build < 7600:
        warnings.append("Windows старше 7 не поддерживается; команды будут ограничены.")
    if profile.os_family == "linux" and profile.linux_kernel_major and profile.linux_kernel_major < 5:
        warnings.append("Ядро Linux < 5.x: включён совместимый режим без новых зависимостей.")
    if mode == "lite":
        warnings.append(
            "Python < 3.10: VortexCode ставится в lite-режиме (бесплатный LLM CLI без тяжёлых зависимостей, совместим с Win7/Python 3.8)."
        )

    plan = InstallPlan(
        action="install_vortex_cli",
        profile=profile,
        target_dir=str(target),
        mode=mode,
        warnings=warnings,
        created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )

    plan.steps.append(
        PlanStep(
            title="Проверка системы",
            kind="shell",
            commands=_preflight_commands(profile),
            optional=True,
            note="Команды выбраны под вашу ОС/ядро; вывод показывается в логе.",
        )
    )
    plan.steps.append(
        PlanStep(
            title="Скачать VortexCode с GitHub (portable, без git)",
            kind="python",
            handler="download_zip",
            args={"url": GITHUB_ZIP_URL, "dest": str(target.with_suffix(".zip"))},
            note="Используется ZIP-архив: работает даже на Windows 7 без git.",
        )
    )
    plan.steps.append(
        PlanStep(
            title="Распаковать репозиторий",
            kind="python",
            handler="extract_zip",
            args={"archive": str(target.with_suffix(".zip")), "target": str(target)},
        )
    )
    plan.steps.append(
        PlanStep(
            title="Создать изолированное окружение Python",
            kind="python",
            handler="create_venv",
            args={"target": str(target), "venv": str(target / ".venv")},
        )
    )
    if mode == "full":
        plan.steps.append(
            PlanStep(
                title="Установить зависимости VortexCode",
                kind="python",
                handler="pip_install",
                args={"venv": str(target / ".venv"), "requirements": str(target / "requirements.txt")},
            )
        )
        plan.steps.append(
            PlanStep(
                title="Установить пакет vortexcode",
                kind="python",
                handler="pip_install_editable",
                args={"venv": str(target / ".venv"), "target": str(target)},
            )
        )
    else:
        plan.steps.append(
            PlanStep(
                title="Установить lite-зависимости (совместимо с Python 3.8)",
                kind="python",
                handler="pip_install_packages",
                args={"venv": str(target / ".venv"), "packages": ["requests>=2.28", "rich>=13.0"]},
            )
        )
    plan.steps.append(
        PlanStep(
            title="Написать кроссплатформенный launcher",
            kind="python",
            handler="write_launcher",
            args={
                "target": str(target),
                "venv": str(target / ".venv"),
                "mode": mode,
                "repo": GITHUB_REPO_URL,
            },
        )
    )
    plan.steps.append(
        PlanStep(
            title="Проверить установку",
            kind="python",
            handler="verify_install",
            args={"target": str(target), "venv": str(target / ".venv"), "mode": mode},
            optional=True,
        )
    )

    if use_ai:
        refine_plan_with_ai(plan, log=log)
    return plan


# --------------------------------------------------------------------- AI refinement

_SYSTEM_PROMPT = (
    "You are a cross-platform installation planner for a coding CLI. "
    "Given an OS profile and a base plan, return ONLY valid JSON with keys "
    '"preflight" (array of safe shell commands for THIS OS) and "notes" (short string). '
    "Never output destructive commands, sudo rm, format, dd, shutdown, diskpart, or shell pipes into sh/bash. "
    "Use commands that exist on the selected OS family. Return JSON only."
)


def _validate_command(cmd: str) -> bool:
    text = (cmd or "").strip()
    if not text or len(text) > 400:
        return False
    low = text.lower()
    for pat in _DANGEROUS_PATTERNS:
        if re.search(pat, low):
            return False
    first = re.split(r"\s+", text, maxsplit=1)[0].strip("\"'")
    first = Path(first).name.lower()
    if first not in _SAFE_BINARIES:
        return False
    # Disallow output redirection to system files and command substitution.
    if re.search(r">\s*/(?:etc|usr|bin|sbin|boot|dev|proc|sys)\b", low):
        return False
    if "`" in text or "$(" in text:
        return False
    return True


def refine_plan_with_ai(plan: InstallPlan, log: Optional[LogCallback] = None) -> bool:
    """Asks the free LLM pool to tailor the preflight commands. Never fatal."""
    try:
        from aaron_ai.core.free_llm_router import get_free_router

        router = get_free_router()
        user_prompt = (
            "OS profile JSON:\n"
            + json.dumps(plan.profile.to_dict(), ensure_ascii=False)
            + "\nBase plan summary:\n"
            + plan.describe()
            + "\nReturn JSON only."
        )
        if log:
            log("🤖 AI подбирает команды под вашу ОС через бесплатные API VortexCode…")
        result = router.chat_completion(
            [
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.1,
            max_tokens=700,
            preferred_model=None,
            stream=False,
        )
        raw = str(result.get("content") or "").strip()
        match = re.search(r"\{[\s\S]*\}", raw)
        if not match:
            return False
        data = json.loads(match.group(0))
        commands = data.get("preflight") or []
        notes = str(data.get("notes") or "").strip()
        valid = [str(c).strip() for c in commands if _validate_command(str(c))]
        if valid:
            for step in plan.steps:
                if step.title == "Проверка системы":
                    step.commands = valid[:8]
                    break
        if notes:
            plan.ai_notes = notes[:400]
        if log:
            log(f"🤖 AI выбрал {len(valid)} безопасных команд под {plan.profile.os_name}.")
        return bool(valid or notes)
    except Exception as exc:
        if log:
            log(f"AI-подбор команд недоступен ({exc}); используется базовый план.")
        return False


# --------------------------------------------------------------------- execution

@dataclass
class ExecutionResult:
    success: bool
    log_lines: List[str] = field(default_factory=list)
    error: str = ""
    target_dir: str = ""

    def text(self) -> str:
        return "\n".join(self.log_lines)


def _log(log_lines: List[str], cb: Optional[LogCallback], message: str) -> None:
    stamp = datetime.now().strftime("%H:%M:%S")
    line = f"[{stamp}] {message}"
    log_lines.append(line)
    if cb:
        try:
            cb(line)
        except Exception:
            pass


def _find_repo_root(extract_dir: Path) -> Path:
    candidates = [p for p in extract_dir.iterdir() if p.is_dir()]
    for candidate in candidates:
        if (candidate / "pyproject.toml").is_file() or (candidate / "main.py").is_file():
            return candidate
    return extract_dir


def _execute_python_step(step: PlanStep, plan: InstallPlan, log_lines: List[str], log: Optional[LogCallback]) -> bool:
    handler = step.handler
    args = step.args or {}
    if handler == "download_zip":
        url = str(args.get("url") or GITHUB_ZIP_URL)
        dest = Path(str(args.get("dest")))
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(".part")
        _log(log_lines, log, f"Скачивание {url}")
        req = urllib.request.Request(url, headers={"User-Agent": "AaronAI-Installer/6.1"})
        with urllib.request.urlopen(req, timeout=90) as resp, open(tmp, "wb") as fp:
            total = int(resp.headers.get("Content-Length") or 0)
            downloaded = 0
            while True:
                chunk = resp.read(256 * 1024)
                if not chunk:
                    break
                fp.write(chunk)
                downloaded += len(chunk)
                if total:
                    _log(log_lines, log, f"  {downloaded * 100 // total}% ({downloaded // 1024} KiB)")
        tmp.replace(dest)
        _log(log_lines, log, f"Скачано: {dest} ({dest.stat().st_size} байт)")
        return True

    if handler == "extract_zip":
        archive = Path(str(args.get("archive")))
        target = Path(str(args.get("target")))
        target.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(archive) as zf:
            zf.extractall(target.parent)
        extracted = target.parent / archive.stem.replace(".zip", "")
        repo_root = _find_repo_root(extracted if extracted.exists() else target.parent)
        if repo_root != target:
            if target.exists():
                shutil.rmtree(target, ignore_errors=True)
            shutil.move(str(repo_root), str(target))
        try:
            archive.unlink()
        except Exception:
            pass
        _log(log_lines, log, f"Репозиторий распакован в {target}")
        return True

    if handler == "create_venv":
        target = Path(str(args.get("target")))
        venv = Path(str(args.get("venv")))
        _log(log_lines, log, f"Создание venv: {venv}")
        res = run_python(["-m", "venv", str(venv)], cwd=target, timeout=300)
        if res["returncode"] != 0:
            _log(log_lines, log, "venv недоступен, пробуем virtualenv…")
            fallback = run_python(["-m", "pip", "install", "--user", "virtualenv"], timeout=300)
            _log(log_lines, log, str(fallback.get("stdout") or fallback.get("stderr") or ""))
            res = run_python(["-m", "virtualenv", str(venv)], cwd=target, timeout=300)
        ok = res["returncode"] == 0 and venv_python(venv).exists()
        _log(log_lines, log, (str(res.get("stdout") or "") + str(res.get("stderr") or "")).strip()[-1200:])
        return ok

    if handler in ("pip_install", "pip_install_packages", "pip_install_editable"):
        venv = Path(str(args.get("venv")))
        py = venv_python(venv)
        if not py.exists():
            _log(log_lines, log, "Python venv не найден")
            return False
        cmd = [str(py), "-m", "pip", "install", "--disable-pip-version-check", "--no-input"]
        if handler == "pip_install":
            req = Path(str(args.get("requirements")))
            if not req.is_file():
                _log(log_lines, log, f"requirements.txt не найден: {req}")
                return False
            cmd += ["-r", str(req)]
        elif handler == "pip_install_packages":
            cmd += [str(p) for p in (args.get("packages") or [])]
        else:
            cmd += ["--no-build-isolation", "--no-deps", "-e", str(args.get("target"))]
        _log(log_lines, log, "Запуск: " + " ".join(cmd))
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(Path(str(args.get("target") or venv.parent))),
                capture_output=True,
                text=True,
                timeout=1800,
            )
            out = (proc.stdout or "") + (proc.stderr or "")
            _log(log_lines, log, out.strip()[-4000:])
            return proc.returncode == 0
        except Exception as exc:
            _log(log_lines, log, f"pip error: {exc}")
            return False

    if handler == "write_launcher":
        target = Path(str(args.get("target")))
        venv = Path(str(args.get("venv")))
        mode = str(args.get("mode") or "full")
        repo = str(args.get("repo") or GITHUB_REPO_URL)
        py = venv_python(venv)
        if mode == "full":
            entry = [str(py), "-m", "vortexcode"]
        else:
            lite = target / "vortex_lite.py"
            lite.write_text(LITE_CLI_SOURCE, encoding="utf-8")
            entry = [str(py), str(lite)]
        if is_windows():
            launcher = target / "vortex.cmd"
            launcher.write_text(
                "@echo off\r\n"
                f"\"{entry[0]}\" " + " ".join(f'"{a}"' for a in entry[1:]) + " %*\r\n",
                encoding="utf-8",
            )
        else:
            launcher = target / "vortex.sh"
            launcher.write_text(
                "#!/usr/bin/env sh\n"
                f"exec \"{entry[0]}\" " + " ".join(f'"{a}"' for a in entry[1:]) + " \"$@\"\n",
                encoding="utf-8",
            )
            try:
                launcher.chmod(0o755)
            except Exception:
                pass
        (target / "SOURCE.txt").write_text(repo + "\n", encoding="utf-8")
        _log(log_lines, log, f"Launcher готов: {launcher}")
        return True

    if handler == "verify_install":
        target = Path(str(args.get("target")))
        venv = Path(str(args.get("venv")))
        py = venv_python(venv)
        mode = str(args.get("mode") or "full")
        if not py.exists():
            _log(log_lines, log, "Проверка: venv Python отсутствует")
            return False
        if mode == "full":
            try:
                proc = subprocess.run(
                    [str(py), "-c", "import vortexcode; print(getattr(vortexcode,'__version__','ok'))"],
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                out = (proc.stdout or "") + (proc.stderr or "")
                _log(log_lines, log, out.strip()[-1500:])
                return proc.returncode == 0
            except Exception as exc:
                _log(log_lines, log, f"verify error: {exc}")
                return False
        _log(log_lines, log, "Lite-режим установлен: запуск через встроенный free-LLM CLI.")
        return True

    _log(log_lines, log, f"Неизвестный handler: {handler}")
    return False


def execute_plan(
    plan: InstallPlan,
    log: Optional[LogCallback] = None,
    dry_run: bool = False,
    stop_event=None,
) -> ExecutionResult:
    log_lines: List[str] = []
    result = ExecutionResult(success=True, target_dir=plan.target_dir)
    _log(log_lines, log, f"=== {plan.action} | {plan.profile.pretty()} | mode={plan.mode} ===")
    if plan.ai_notes:
        _log(log_lines, log, f"AI plan: {plan.ai_notes}")
    for idx, step in enumerate(plan.steps):
        if stop_event is not None and getattr(stop_event, "is_set", lambda: False)():
            result.success = False
            result.error = "Остановлено пользователем"
            break
        _log(log_lines, log, f"▶ {step.title}")
        if step.kind == "skip":
            _log(log_lines, log, "  (шаг пропущен)")
            continue
        if dry_run and step.kind == "python":
            _log(log_lines, log, f"[dry-run] python handler: {step.handler} {step.args}")
            continue
        ok = True
        if step.kind == "shell":
            for cmd in step.commands:
                _log(log_lines, log, f"$ {cmd}")
                out = run_shell(cmd, dry_run=dry_run, timeout=120)
                text = (str(out.get("stdout") or "") + str(out.get("stderr") or "")).strip()
                if text:
                    _log(log_lines, log, text[-1800:])
                if int(out.get("returncode", 0)) != 0 and not step.optional:
                    ok = False
                    result.error = f"Команда завершилась с ошибкой: {cmd}"
                    break
        else:
            try:
                ok = _execute_python_step(step, plan, log_lines, log)
            except Exception as exc:
                ok = False
                result.error = str(exc)
                _log(log_lines, log, f"Ошибка шага: {exc}")
            # Portable fallback: if the GitHub repo does not contain VortexCode
            # (for example, the repo now hosts Aaron AI), switch to the local
            # lite CLI instead of trying to pip-install a non-existent package.
            if ok and step.handler == "extract_zip":
                target = Path(plan.target_dir)
                if not (target / "src" / "vortexcode").is_dir():
                    plan.mode = "lite"
                    plan.warnings.append(
                        "В GitHub-архиве не найден пакет vortexcode — включён локальный lite CLI (бесплатные API работают)."
                    )
                    _log(log_lines, log, "ℹ️ vortexcode не найден в архиве → lite CLI")
                    lite_dep = PlanStep(
                        title="Установить lite-зависимости (portable)",
                        kind="python",
                        handler="pip_install_packages",
                        args={"venv": str(target / ".venv"), "packages": ["requests>=2.28", "rich>=13.0"]},
                    )
                    plan.steps.insert(idx + 1, lite_dep)
                    for future in plan.steps[idx + 2:]:
                        if future.handler in ("pip_install", "pip_install_editable"):
                            future.kind = "skip"
                        if future.handler == "write_launcher":
                            future.args["mode"] = "lite"
                        if future.handler == "verify_install":
                            future.args["mode"] = "lite"
        if not ok and not step.optional:
            result.success = False
            break
    result.log_lines = log_lines
    _log(log_lines, log, "✅ Готово" if result.success else f"❌ Остановлено: {result.error}")
    return result


def quick_install(
    profile: Optional[SystemProfile] = None,
    use_ai: bool = True,
    dry_run: bool = False,
    log: Optional[LogCallback] = None,
) -> ExecutionResult:
    plan = build_vortex_plan(profile=profile, use_ai=use_ai, log=log)
    return execute_plan(plan, log=log, dry_run=dry_run)
