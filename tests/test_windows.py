"""Windows: paths with backslashes, text that is not plain English, and the hook command when python3 is missing.
Each test also runs on macOS and Linux, where it must pass too."""
import json
import os
import subprocess
import sys

from conftest import FINDER, ROOT, skill


def clean_env(**extra):
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    env.update(extra)
    return env


def test_a_plugin_installed_in_a_folder_with_an_accent_is_found(fs, home):
    c = home / ".claude"
    pl = c / "plugins" / "cache" / "m9" / "café-kit" / "1.0"
    skill(str(pl / "skills" / "omega"), "omega", "Builds a landing page with a hero section.")
    (pl / ".claude-plugin").mkdir(parents=True)
    (pl / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "cafe-kit"}), encoding="utf-8")
    rec = json.loads((c / "plugins" / "installed_plugins.json").read_text(encoding="utf-8"))
    rec["plugins"]["cafe-kit@m9"] = [{"scope": "user", "installPath": str(pl), "version": "1.0"}]
    (c / "plugins" / "installed_plugins.json").write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
    got = {s["name"]: s for s in fs.local_skills()}
    assert got["omega"]["state"] == "installed" and got["omega"]["plugin"] == "cafe-kit"


def test_a_plugin_installed_for_this_project_is_found_from_a_subfolder(fs, home, tmp_path, monkeypatch):
    c = home / ".claude"
    pl = c / "plugins" / "cache" / "m8" / "proj-kit" / "1.0"
    skill(str(pl / "skills" / "sigma"), "sigma", "Writes release notes.")
    (pl / ".claude-plugin").mkdir(parents=True)
    (pl / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "proj-kit"}))
    rec = json.loads((c / "plugins" / "installed_plugins.json").read_text())
    proj = tmp_path / "project"
    rec["plugins"]["proj-kit@m8"] = [{"scope": "project", "projectPath": str(proj), "installPath": str(pl), "version": "1.0"}]
    (c / "plugins" / "installed_plugins.json").write_text(json.dumps(rec))
    sub = proj / "src" / "app"
    sub.mkdir(parents=True)
    monkeypatch.chdir(sub)
    got = {s["name"]: s for s in fs.local_skills()}
    assert got["sigma"]["state"] == "installed" and got["sigma"]["plugin"] == "proj-kit"


def test_a_plugin_that_names_its_own_skill_folder_is_read(fs, home):
    c = home / ".claude"
    pl = c / "plugins" / "cache" / "m7" / "own-kit" / "1.0"
    skill(str(pl / "extra" / "tau"), "tau", "Draws a flow chart.")
    (pl / ".claude-plugin").mkdir(parents=True)
    (pl / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "own-kit", "skills": "./extra"}))
    rec = json.loads((c / "plugins" / "installed_plugins.json").read_text())
    rec["plugins"]["own-kit@m7"] = [{"scope": "user", "installPath": str(pl), "version": "1.0"}]
    (c / "plugins" / "installed_plugins.json").write_text(json.dumps(rec))
    got = {s["name"]: s for s in fs.local_skills()}
    assert got["tau"]["state"] == "installed"


def test_text_in_any_language_prints_through_a_pipe(home):
    skill_dir = home / ".claude" / "skills" / "rocket"
    os.makedirs(skill_dir)
    (skill_dir / "SKILL.md").write_text("---\nname: rocket\ndescription: 🚀 Builds a landing page. 着陆页 ✓\n---\n\nbody\n", encoding="utf-8")
    for args in (["landing page", "--no-online"], ["--mine"]):
        r = subprocess.run([sys.executable, FINDER] + args, capture_output=True, env=clean_env())
        assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
        assert "着陆页".encode("utf-8") in r.stdout


def test_the_settings_file_keeps_its_text(fs, home, monkeypatch, tmp_path):
    cfg = tmp_path / "réglages" / "skillselect.json"
    monkeypatch.setenv("SKILLSELECT_CONFIG", str(cfg))
    fs.set_setting("short_answers", False)
    assert fs.setting("short_answers", True) is False


def test_the_cache_keeps_text_in_any_language(fs, tmp_path, monkeypatch):
    monkeypatch.setattr(fs, "CACHE", str(tmp_path / "cache"))
    page = "---\nname: x\ndescription: 🚀 着陆页\n---\n"

    class R:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self, n): return page.encode("utf-8")

    monkeypatch.setattr(fs.urllib.request, "urlopen", lambda *a, **k: R())
    assert fs.get("https://raw.githubusercontent.com/a/b/main/SKILL.md", None, raw=True) == page
    assert fs.get("https://raw.githubusercontent.com/a/b/main/SKILL.md", None, raw=True) == page   # read back from the cache


def test_the_hook_runs_when_python3_is_missing(tmp_path):
    """The command in hooks.json, run by bash with no python3 on the PATH: Windows installs python and py, not python3."""
    import shutil
    bash = shutil.which("bash")
    if not bash or sys.platform == "win32" and "system32" in bash.lower():
        import pytest
        pytest.skip("no bash on this machine")
    cmd = json.load(open(os.path.join(ROOT, "hooks", "hooks.json")))["hooks"]["UserPromptSubmit"][0]["hooks"][0]["command"]
    stub = tmp_path / "bin"
    stub.mkdir()
    # python3 here behaves like the Microsoft Store stand-in: it prints a hint and fails.
    (stub / "python3").write_text("#!/bin/sh\necho 'Python was not found; run without arguments to install from the Microsoft Store' >&2\nexit 9009\n")
    (stub / "python3").chmod(0o755)
    (stub / "python").write_text("#!/bin/sh\nexec '%s' \"$@\"\n" % sys.executable.replace("\\", "/"))
    (stub / "python").chmod(0o755)
    env = clean_env(PATH=str(stub) + os.pathsep + "/usr/bin" + os.pathsep + "/bin", CLAUDE_PLUGIN_ROOT=ROOT, SKILLSELECT_SHORT="1")
    r = subprocess.run([bash, "-c", cmd], capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    assert "short, finished answer" in r.stdout
