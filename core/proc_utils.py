# -*- coding: utf-8 -*-
"""
Utilidades seguras de subprocesos para Windows y POSIX.
Evita bloqueos por tuberías abiertas tras expirar el timeout matando el árbol de procesos completo.
"""
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace


def kill_process_tree(pid: int) -> None:
    """Termina el proceso y todos sus procesos hijos de forma segura."""
    if sys.platform == "win32":
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(pid)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    else:
        try:
            os.killpg(os.getpgid(pid), 9)
        except Exception:
            pass


def run_command_safe(
    cmd,
    cwd: str,
    timeout: int = 60,
    shell: bool = False,
) -> SimpleNamespace:
    """
    Ejecuta un comando con límite de tiempo estricto, matando el árbol de hijos en TimeoutExpired
    para evitar que procesos huérfanos en Windows mantengan bloqueado stdout/stderr.
    """
    popen_kwargs = {
        "cwd": cwd,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
        "shell": shell,
    }
    if sys.platform == "win32":
        popen_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        popen_kwargs["start_new_session"] = True

    proc = subprocess.Popen(cmd, **popen_kwargs)
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
        return SimpleNamespace(returncode=proc.returncode, stdout=stdout, stderr=stderr)
    except subprocess.TimeoutExpired:
        kill_process_tree(proc.pid)
        try:
            proc.kill()
        except Exception:
            pass
        try:
            proc.communicate(timeout=3)
        except Exception:
            pass
        raise


def resolve_python_executable(project_dir: Path, fallback_root: Path | None = None) -> str:
    """Resuelve el intérprete Python de un entorno virtual local (.venv / venv) si existe."""
    candidates = []
    roots = [project_dir]
    if fallback_root and fallback_root != project_dir:
        roots.append(fallback_root)

    for base in roots:
        for venv_name in (".venv", "venv"):
            if sys.platform == "win32":
                candidates.append(base / venv_name / "Scripts" / "python.exe")
            else:
                candidates.append(base / venv_name / "bin" / "python")

    for cand in candidates:
        if cand.exists() and cand.is_file():
            return str(cand)
    return sys.executable
