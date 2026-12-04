"""Tests for recording a clean ``odoodev start ... -u all`` in the update state."""

from __future__ import annotations

from pathlib import Path

import pytest

from odoodev.core.module_update import (
    StartUpdateRecorder,
    load_update_state,
    stale_reason,
    update_target_from_argv,
)

BASE = ["/venv/bin/python", "/srv/odoo-bin", "-c", "/conf/odoo.conf", "--dev=all"]
HEADS = {"server": "a" * 40, "addons": "b" * 40}


def _log(level: str, db: str, logger: str, message: str) -> str:
    return f"2026-12-04 09:23:45,123 4567 {level} {db} {logger}: {message}\n"


VERSION_LINE = _log("INFO", "?", "odoo", "Odoo version 19.0")
LOADED_LINE = _log("INFO", "v19_demo", "odoo.registry", "Registry loaded in 98.123s")


# ---------------------------------------------------------------------------
# argv → target database
# ---------------------------------------------------------------------------


class TestUpdateTargetFromArgv:
    @pytest.mark.parametrize(
        ("extra", "expected"),
        [
            (["-d", "v19_demo", "-u", "all"], "v19_demo"),
            (["--database=v19_demo", "--update=all"], "v19_demo"),
            (["-d", "v19_demo", "-u", "base,all"], "v19_demo"),
            (["-d", "v19_demo", "-u", "sale"], None),
            (["-d", "v19_demo"], None),
            (["-d", "a,b", "-u", "all"], None),
        ],
    )
    def test_explicit_args(self, extra, expected):
        assert update_target_from_argv(BASE + extra) == expected

    def test_last_value_wins_like_odoo(self):
        # TUI restart appends `-d other` / `-u module` to the original argv.
        assert update_target_from_argv(BASE + ["-d", "one", "-u", "all", "-d", "two"]) == "two"
        assert update_target_from_argv(BASE + ["-d", "one", "-u", "all", "-u", "sale"]) is None

    def test_config_db_name_is_the_fallback(self):
        assert update_target_from_argv(BASE + ["-u", "all"], fallback_db="from_conf") == "from_conf"
        assert update_target_from_argv(BASE + ["-u", "all"]) is None


# ---------------------------------------------------------------------------
# Recorder
# ---------------------------------------------------------------------------


@pytest.fixture
def state_path(tmp_path: Path) -> str:
    return str(tmp_path / ".odoodev-update-state.yaml")


def _recorder(state_path: str, heads: dict[str, str] | None = None) -> StartUpdateRecorder:
    return StartUpdateRecorder(state_path, lambda: dict(heads or HEADS))


class TestStartUpdateRecorder:
    def test_clean_cycle_is_recorded(self, state_path):
        rec = _recorder(state_path)
        rec.begin(BASE + ["-d", "v19_demo", "-u", "all"])
        for line in (VERSION_LINE, _log("WARNING", "v19_demo", "odoo.models", "harmless"), LOADED_LINE):
            event = rec.feed(line)
        assert event is not None and event.recorded
        assert stale_reason(load_update_state(state_path), "v19_demo", HEADS) is None

    def test_error_before_registry_load_is_not_recorded(self, state_path):
        rec = _recorder(state_path)
        rec.begin(BASE + ["-d", "v19_demo", "-u", "all"])
        rec.feed(_log("ERROR", "v19_demo", "odoo.modules.loading", "boom"))
        event = rec.feed(LOADED_LINE)
        assert event is not None and not event.recorded and event.errors == 1
        assert stale_reason(load_update_state(state_path), "v19_demo", HEADS) == "never updated"

    def test_without_update_all_nothing_happens(self, state_path):
        rec = _recorder(state_path)
        rec.begin(BASE + ["-d", "v19_demo"])
        assert rec.target is None
        assert rec.feed(LOADED_LINE) is None
        assert not Path(state_path).exists()

    def test_registry_of_another_database_is_ignored(self, state_path):
        rec = _recorder(state_path)
        rec.begin(BASE + ["-d", "v19_demo", "-u", "all"])
        assert rec.feed(_log("INFO", "other_db", "odoo.registry", "Registry loaded in 1.0s")) is None
        assert rec.feed(LOADED_LINE).recorded

    def test_only_first_load_per_cycle_counts(self, state_path):
        rec = _recorder(state_path)
        rec.begin(BASE + ["-d", "v19_demo", "-u", "all"])
        assert rec.feed(LOADED_LINE).recorded
        # A later registry reload (e.g. after a module install from the UI) is no -u all.
        assert rec.feed(LOADED_LINE) is None

    def test_hot_reload_starts_a_new_cycle(self, state_path):
        rec = _recorder(state_path)
        rec.begin(BASE + ["-d", "v19_demo", "-u", "all"])
        rec.feed(_log("ERROR", "v19_demo", "odoo.http", "request failed"))
        assert not rec.feed(LOADED_LINE).recorded
        # --dev=reload re-execs odoo-bin with the same argv: errors reset.
        rec.feed(VERSION_LINE)
        assert rec.feed(LOADED_LINE).recorded

    def test_ansi_coloured_lines_are_understood(self, state_path):
        rec = _recorder(state_path)
        rec.begin(BASE + ["-d", "v19_demo", "-u", "all"])
        coloured = LOADED_LINE.replace(" INFO ", " \x1b[1;32m\x1b[1;49mINFO\x1b[0m ")
        assert rec.feed(coloured).recorded

    def test_failing_heads_provider_is_reported_not_raised(self, state_path):
        def broken() -> dict[str, str]:
            raise RuntimeError("git missing")

        rec = StartUpdateRecorder(state_path, broken)
        rec.begin(BASE + ["-d", "v19_demo", "-u", "all"])
        event = rec.feed(LOADED_LINE)
        assert event is not None and not event.recorded and event.message == "git missing"

    def test_keeps_other_databases_in_the_state(self, state_path):
        from odoodev.core.module_update import record_update, save_update_state

        state = {"databases": {}}
        record_update(state, "other_db", HEADS)
        save_update_state(state_path, state)
        rec = _recorder(state_path)
        rec.begin(BASE + ["-d", "v19_demo", "-u", "all"])
        rec.feed(LOADED_LINE)
        assert set(load_update_state(state_path)["databases"]) == {"other_db", "v19_demo"}


# ---------------------------------------------------------------------------
# OdooProcess tells the recorder every argv it starts with
# ---------------------------------------------------------------------------


def test_odoo_process_reports_effective_argv_on_restart(monkeypatch):
    from odoodev.tui import odoo_process

    seen: list[list[str]] = []

    class FakePopen:
        def __init__(self, cmd, **kwargs):
            self.pid = 1
            self.stdout = iter(())

        def poll(self):
            return 0

    monkeypatch.setattr(odoo_process.subprocess, "Popen", FakePopen)
    monkeypatch.setattr(odoo_process.threading.Thread, "start", lambda self: None)
    proc = odoo_process.OdooProcess(BASE + ["-u", "all"], env={}, cwd="/", on_start=seen.append)
    proc.start()
    proc.restart(extra_args=["-d", "other"])
    assert seen == [BASE + ["-u", "all"], BASE + ["-u", "all", "-d", "other"]]


# ---------------------------------------------------------------------------
# Plain `odoodev start -u all` (no TUI) pipes Odoo's output through the recorder
# ---------------------------------------------------------------------------


def test_plain_start_records_clean_update(tmp_path, monkeypatch):
    import sys
    from types import SimpleNamespace

    from odoodev.commands import start as start_mod

    venv = tmp_path / ".venv"
    (venv / "bin").mkdir(parents=True)
    (venv / "bin" / "python3").symlink_to(sys.executable)
    odoo_dir = tmp_path / "server"
    odoo_dir.mkdir()
    (odoo_dir / "odoo-bin").write_text("")
    config_path = tmp_path / "odoo.conf"
    config_path.write_text("[options]\n")
    native_dir = tmp_path / "native"
    version_cfg = SimpleNamespace(
        paths=SimpleNamespace(native_dir=str(native_dir)),
        ports=SimpleNamespace(odoo=19069, mailpit=19025),
    )
    popen_kwargs: dict = {}

    class FakePopen:
        def __init__(self, cmd, **kwargs):
            popen_kwargs.update(kwargs)
            self.stdout = iter([VERSION_LINE, LOADED_LINE])
            self.returncode = 0

        def wait(self):
            return 0

    monkeypatch.setattr(start_mod.subprocess, "Popen", FakePopen)
    monkeypatch.setattr(start_mod, "check_port", lambda *a, **k: False)
    monkeypatch.setattr("odoodev.commands.db_update.repo_heads", lambda cfg: dict(HEADS))

    with pytest.raises(SystemExit):
        start_mod._start_odoo(
            str(odoo_dir),
            str(config_path),
            "dev",
            ("-d", "v19_demo", "-u", "all"),
            {},
            str(venv),
            version="19",
            version_cfg=version_cfg,
        )

    assert popen_kwargs.get("stdout") is start_mod.subprocess.PIPE
    state = load_update_state(str(native_dir / ".odoodev-update-state.yaml"))
    assert stale_reason(state, "v19_demo", HEADS) is None


def test_plain_start_without_update_keeps_inherited_stdout(tmp_path, monkeypatch):
    import sys
    from types import SimpleNamespace

    from odoodev.commands import start as start_mod

    venv = tmp_path / ".venv"
    (venv / "bin").mkdir(parents=True)
    (venv / "bin" / "python3").symlink_to(sys.executable)
    odoo_dir = tmp_path / "server"
    odoo_dir.mkdir()
    config_path = tmp_path / "odoo.conf"
    config_path.write_text("[options]\n")
    version_cfg = SimpleNamespace(
        paths=SimpleNamespace(native_dir=str(tmp_path / "native")),
        ports=SimpleNamespace(odoo=19069, mailpit=19025),
    )
    popen_kwargs: dict = {}

    class FakePopen:
        def __init__(self, cmd, **kwargs):
            popen_kwargs.update(kwargs)
            self.returncode = 0

        def wait(self):
            return 0

    monkeypatch.setattr(start_mod.subprocess, "Popen", FakePopen)
    monkeypatch.setattr(start_mod, "check_port", lambda *a, **k: False)

    with pytest.raises(SystemExit):
        start_mod._start_odoo(
            str(odoo_dir),
            str(config_path),
            "dev",
            ("-d", "v19_demo"),
            {},
            str(venv),
            version="19",
            version_cfg=version_cfg,
        )

    assert "stdout" not in popen_kwargs
