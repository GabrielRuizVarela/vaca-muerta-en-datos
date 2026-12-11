"""scripts/publicar_regla.sh: a rule commit's text reaches the public copy before its analysis runs (D159 "a").

Hermetic: a small git repo with copies of both publishing scripts and the never-publish list, and a local bare repo
as PUBLIC_REMOTE. No network.
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
NOREPLY = "54688063+GabrielRuizVarela@users.noreply.github.com"
# Built from pieces so this file never contains a string the scan would flag.
HOME_PATH = "/home/" + "vg/dev/x"


def _git(cwd, *args):
    env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"}
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True, env=env)


def _write(root, rel, text):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _commit(src, msg):
    _git(src, "add", "-A")
    _git(src, "commit", "-q", "-m", msg)
    return _git(src, "rev-parse", "HEAD").stdout.strip()


def _run_script(src, bare, name, *args):
    cmd = ["bash", str(src / "scripts" / name), *args]
    full_env = {**os.environ, "PUBLIC_REMOTE": str(bare)}
    return subprocess.run(cmd, cwd=src, capture_output=True, text=True, env=full_env, timeout=50)


@pytest.fixture
def env(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    _git(src, "init", "-q", "-b", "main")
    _git(src, "config", "user.name", "Someone Else")
    _git(src, "config", "user.email", "someone@example.com")
    (src / "scripts").mkdir()
    for name in ("publicar_regla.sh", "publicar_copia.sh", "no_publicar.txt"):
        shutil.copy(REPO / "scripts" / name, src / "scripts" / name)
    _write(src, "README.md", "# Public\n")
    _write(src, "docs/reglas-fijadas.md", "# Reglas\n")
    _write(src, "AGENTS.md", "internal\n")
    _commit(src, "initial")

    bare = tmp_path / "public.git"
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(bare))
    msg = tmp_path / "msg.txt"
    msg.write_text("Primera copia\n", encoding="utf-8")
    # The public copy already holds one curated commit.
    r = _run_script(src, bare, "publicar_copia.sh", "--ref", "HEAD", "--message-file", str(msg))
    assert r.returncode == 0, r.stderr
    return {"src": src, "bare": bare, "msg": msg}


def _regla(env, *args):
    return _run_script(env["src"], env["bare"], "publicar_regla.sh", *args)


def _public_head(env):
    return _git(env["bare"], "rev-parse", "main").stdout.strip()


def _rule_commit(env, text="## R9\nUmbral 0,05.\n"):
    _write(env["src"], "docs/reglas-fijadas.md", "# Reglas\n" + text)
    _write(env["src"], "AGENTS.md", "internal, changed\n")
    return _commit(env["src"], "R9: regla fijada")


def test_dry_run_names_sha_and_pushes_nothing(env):
    sha = _rule_commit(env)
    before = _public_head(env)
    r = _regla(env, "--ref", sha, "--dry-run")
    assert r.returncode == 0, r.stderr
    assert "nothing pushed" in r.stdout
    assert sha in r.stdout and sha[:7] in r.stdout
    assert "docs/reglas-fijadas.md" in r.stdout
    assert "skip (no_publicar.txt): AGENTS.md" in r.stdout
    assert _public_head(env) == before


def test_push_appends_rule_then_full_publish_keeps_it(env):
    sha = _rule_commit(env)
    before = _public_head(env)
    r = _regla(env, "--ref", sha)
    assert r.returncode == 0, r.stderr
    rule_pub = _public_head(env)
    assert f"public: {rule_pub}" in r.stdout
    assert _git(env["bare"], "rev-parse", "main^").stdout.strip() == before
    log = _git(env["bare"], "log", "-1", "--format=%an <%ae>%n%B", "main").stdout
    assert f"<{NOREPLY}>" in log and sha in log
    files = _git(env["bare"], "show", "--name-only", "--format=", "main").stdout.split()
    assert files == ["docs/reglas-fijadas.md"]
    assert "R9" in _git(env["bare"], "show", "main:docs/reglas-fijadas.md").stdout

    # The next normal publish lands on top; the rule commit stays in the history.
    _write(env["src"], "docs/resultado.md", "resultado\n")
    _commit(env["src"], "resultado")
    r = _run_script(env["src"], env["bare"], "publicar_copia.sh", "--ref", "HEAD", "--message-file", str(env["msg"]))
    assert r.returncode == 0, r.stderr
    assert _git(env["bare"], "rev-parse", "main^").stdout.strip() == rule_pub


def test_private_pattern_refused(env):
    sha = _rule_commit(env, text=f"ver {HOME_PATH}\n")
    before = _public_head(env)
    r = _regla(env, "--ref", sha, "--dry-run")
    assert r.returncode == 3
    assert _public_head(env) == before


def test_only_unpublishable_files_refused(env):
    _write(env["src"], "AGENTS.md", "internal only\n")
    sha = _commit(env["src"], "internal")
    assert _regla(env, "--ref", sha, "--dry-run").returncode == 3


def test_rule_from_lagging_branch_keeps_newer_public_text(env):
    # main gains text and is published; the rule commit sits on a branch cut before it.
    base = _git(env["src"], "rev-parse", "HEAD").stdout.strip()
    _write(env["src"], "README.md", "# Public\nTexto nuevo.\n")
    _commit(env["src"], "texto nuevo")
    r = _run_script(env["src"], env["bare"], "publicar_copia.sh", "--ref", "HEAD", "--message-file", str(env["msg"]))
    assert r.returncode == 0, r.stderr
    _git(env["src"], "checkout", "-q", "-b", "regla", base)
    sha = _rule_commit(env)
    r = _regla(env, "--ref", sha)
    assert r.returncode == 0, r.stderr
    assert "Texto nuevo." in _git(env["bare"], "show", "main:README.md").stdout
    assert "R9" in _git(env["bare"], "show", "main:docs/reglas-fijadas.md").stdout
