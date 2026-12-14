"""v0.80.0: ``--no-anonymize-companies`` keeps real company names after a restore.

Natural persons, bank accounts, employees and leads stay anonymized; only the
company partners (``is_company = true``) are left alone. Covered here: the CLI
flag, the dev playbook step ``db.restore`` and the playbook schema. The core
function and ``server.restore`` are tested in test_database / test_server_automation.
"""

from __future__ import annotations

import pytest
from click.testing import CliRunner

from odoodev.cli import cli
from tests import test_automation as _ta
from tests import test_database as _td
from tests.test_automation import mock_version_cfg  # noqa: F401 — fixture re-export

# Harness reuse by composition (see test_reset_auth).
_CLI = _td.TestRestoreCliFlags()
_PB = _ta.TestDbRestoreHandler()


def _record_companies(monkeypatch, module, calls):
    monkeypatch.setattr(
        module,
        "anonymize_database",
        lambda name, **k: (calls.setdefault("anon", []).append(k.get("anonymize_companies")), True)[1],
    )


class TestCliFlag:
    def _run(self, monkeypatch, tmp_path, *flags):
        from odoodev.commands import db as db_cmd

        calls: dict = {}
        backup = tmp_path / "b.zip"
        backup.write_text("x")
        _CLI._patch_flow(monkeypatch, tmp_path, calls)
        _record_companies(monkeypatch, db_cmd, calls)
        result = _CLI._restore(backup, *flags)
        assert result.exit_code == 0, result.output
        return calls, result

    def test_help_lists_the_flag(self):
        result = CliRunner().invoke(cli, ["db", "restore", "--help"])
        assert "--no-anonymize-companies" in result.output

    def test_companies_anonymized_by_default(self, monkeypatch, tmp_path):
        calls, _ = self._run(monkeypatch, tmp_path, "--anonymize", "-y")
        assert calls["anon"] == [True]

    def test_no_anonymize_companies(self, monkeypatch, tmp_path):
        calls, result = self._run(monkeypatch, tmp_path, "--anonymize", "--no-anonymize-companies", "-y")
        assert calls["anon"] == [False]
        assert "company partners keep their names" in result.output

    def test_flag_alone_does_not_start_anonymization(self, monkeypatch, tmp_path):
        calls, _ = self._run(monkeypatch, tmp_path, "--no-anonymize-companies", "-y")
        assert "anon" not in calls


class TestDevPlaybookStep:
    @pytest.mark.parametrize(
        ("extra", "expected"),
        [
            ({}, True),
            ({"anonymize-companies": False}, False),
            ({"anonymize_companies": False}, False),
            ({"anonymize-companies": True}, True),
        ],
    )
    def test_passed_through(self, monkeypatch, tmp_path, mock_version_cfg, extra, expected):  # noqa: F811
        import odoodev.core.database as dbmod
        from odoodev.core.automation import handle_db_restore

        calls: dict = {}
        _PB._patch_restore_flow(monkeypatch, tmp_path, calls)
        _record_companies(monkeypatch, dbmod, calls)
        monkeypatch.setattr(dbmod, "run_recompute", lambda name, **k: (True, ""))
        result = handle_db_restore(mock_version_cfg, _PB._restore_args(tmp_path, anonymize=True, **extra))
        assert result.status == "ok"
        assert calls["anon"] == [expected]


class TestPlaybookSchema:
    def test_both_restore_steps_offer_the_arg(self):
        from odoodev.core.playbook_schema import STEP_ARG_SPECS

        dev = {a.name: a for a in STEP_ARG_SPECS["db.restore"].args}
        server = {a.name: a for a in STEP_ARG_SPECS["server.restore"].args}
        assert dev["anonymize-companies"].default is True
        assert server["anonymize_companies"].default is True
