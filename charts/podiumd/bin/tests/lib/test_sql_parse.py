"""lib.checks.sql_parse: finding the SQL handed to psql, mapping psql's lines back, and the step's outcome."""

from pathlib import Path
from subprocess import CompletedProcess

import pytest

from lib.checks import sql_parse
from lib.checks.shellcheck import PSQL
from lib.checks.sql_parse import Heredoc
from lib.checks.sql_parse import check_sql_parse
from lib.checks.sql_parse import file_snippets
from lib.checks.sql_parse import parse_errors
from lib.checks.sql_parse import prepared_sql
from lib.checks.sql_parse import psql_heredocs
from lib.checks.sql_parse import psql_variables
from lib.checks.sql_parse import rendered_snippets
from lib.checks.sql_parse import run_snippets
from lib.checks.sql_parse import script_file_offset
from lib.render_scope import build_resource_locations
from lib.render_scope import split_rendered_by_source

SHELLS = {"sh", "bash"}

# The quote in ZAC's ends the string literal: the bug in Job 01 (#719).
APOSTROPHE_JOB = """\
apiVersion: v1
kind: ConfigMap
metadata:
  name: backup-scripts
data:
  backup.sh: |
    zac_psql() {
        psql -X -q -v ON_ERROR_STOP=1 "$@"
    }
    zac_psql <<'SQL'
    BEGIN;
    DO $$
    BEGIN
        RAISE EXCEPTION 'ZAC's tables have not been changed.';
    END $$;
    COMMIT;
    SQL
---
apiVersion: batch/v1
kind: Job
metadata:
  name: backup
spec:
  template:
    spec:
      containers:
        - name: backup
          image: postgres
          command: ["/bin/sh", "/scripts/backup.sh"]
"""

RENDERED = """\
---
# Source: podiumd/templates/schema-job.yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: schema
spec:
  template:
    spec:
      containers:
        - name: schema
          image: postgres
          command:
            - psql
            - -v
            - ON_ERROR_STOP=1
            - -c
            - |
              CREATE TABLE IF NOT EXISTS t (id int);
"""


def test_heredoc_through_a_psql_function():
    script = "q() {\n  psql -X \"$@\"\n}\nq <<'SQL'\nSELECT 1;\nSQL\n"
    assert psql_heredocs(script) == ([Heredoc(5, "SELECT 1;\n")], 0)


def test_heredoc_to_psql_directly_and_with_tabs_stripped():
    script = 'echo start\npsql -f - <<-"END"\n\tSELECT 2;\n\tEND\n'
    assert psql_heredocs(script) == ([Heredoc(3, "SELECT 2;\n")], 0)


def test_other_heredocs_are_not_sql_and_unquoted_ones_are_counted():
    script = "cat <<'EOF' > /tmp/x\nnot sql\nEOF\npsql <<SQL\nSELECT $X;\nSQL\n"
    assert psql_heredocs(script) == ([], 1)


def test_one_line_function_counts_as_a_psql_caller():
    script = "q() { psql -X \"$@\"; }\nq <<'SQL'\nSELECT 3;\nSQL\n"
    assert psql_heredocs(script) == ([Heredoc(3, "SELECT 3;\n")], 0)


def test_transaction_lines_are_blanked_and_plpgsql_block_ends_kept():
    text = "BEGIN;\nDO $$\nBEGIN\n  NULL;\nEND;\n$$;\ncommit ;\n"
    assert prepared_sql(text) == "\nDO $$\nBEGIN\n  NULL;\nEND;\n$$;\n\n"


def test_psql_variables_skip_casts_and_urls():
    text = "SELECT :'name', :count, x::text, 'http://host:8080/a';"
    assert psql_variables(text) == ["count", "name"]


def test_parse_errors_keeps_only_syntax_and_quoting_errors():
    stderr = (
        'psql:<stdin>:3: ERROR:  relation "t" does not exist\n'
        'psql:<stdin>:5: ERROR:  syntax error at or near "s"\n'
        "LINE 4:     RAISE EXCEPTION 'ZAC's tables';\n"
        'psql:<stdin>:9: ERROR:  unterminated quoted string at or near "\'x"\n'
    )
    assert parse_errors(stderr) == [
        (5, "syntax error at or near \"s\" (LINE 4:     RAISE EXCEPTION 'ZAC's tables';)"),
        (9, 'unterminated quoted string at or near "\'x"'),
    ]


def test_script_file_offset_needs_a_single_exact_match():
    file_lines = ["a:", "  - |", "    one", "    two", "b: 1"]
    assert script_file_offset(file_lines, "one\ntwo\n") == 2
    assert script_file_offset([*file_lines, "    one", "    two"], "one\ntwo\n") is None


def test_manifest_heredoc_lines_map_to_the_file(tmp_path: Path):
    chart_dir = tmp_path / "charts" / "podiumd"
    (chart_dir / "scripts" / "jobs").mkdir(parents=True)
    (chart_dir / "scripts" / "jobs" / "backup.yaml").write_text(APOSTROPHE_JOB, encoding="utf-8")
    snippets, unquoted = file_snippets(chart_dir, SHELLS)
    assert unquoted == 0
    assert len(snippets) == 1
    assert "ZAC's" in snippets[0].text
    # psql line 4 is the RAISE line, file line 14.
    assert snippets[0].location(4) == "charts/podiumd/scripts/jobs/backup.yaml:14"


def test_sql_data_entry_is_one_snippet(tmp_path: Path):
    chart_dir = tmp_path / "charts" / "podiumd"
    (chart_dir / "scripts").mkdir(parents=True)
    manifest = "kind: ConfigMap\ndata:\n  setup.sql: |\n    SELECT 1;\n  notes.txt: plain\n"
    (chart_dir / "scripts" / "cm.yaml").write_text(manifest, encoding="utf-8")
    snippets, _ = file_snippets(chart_dir, SHELLS)
    assert [(snippet.text, snippet.location(1)) for snippet in snippets] == [
        ("SELECT 1;\n", "charts/podiumd/scripts/cm.yaml:4")
    ]


def test_psql_dash_c_in_a_rendered_command_is_one_snippet():
    docs = split_rendered_by_source(RENDERED)
    snippets, unquoted = rendered_snippets(docs, SHELLS, build_resource_locations(RENDERED))
    assert unquoted == 0
    assert [snippet.text for snippet in snippets] == ["CREATE TABLE IF NOT EXISTS t (id int);\n"]
    assert snippets[0].location(1).startswith("podiumd/templates/schema-job.yaml (")
    assert "script line 1" in snippets[0].location(1)


def _fake_docker(stderr: str) -> object:
    """A procutil.run stand-in: docker run/exec/rm succeed, psql answers `stderr`."""

    def fake_run(cmd: list[str], **kwargs: object) -> CompletedProcess[str]:
        return CompletedProcess(cmd, 0, "", stderr if PSQL in cmd else "")

    return fake_run


def test_run_snippets_reports_each_error_at_its_source(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    chart_dir = tmp_path / "charts" / "podiumd"
    (chart_dir / "scripts").mkdir(parents=True)
    (chart_dir / "scripts" / "backup.yaml").write_text(APOSTROPHE_JOB, encoding="utf-8")
    snippets, _ = file_snippets(chart_dir, SHELLS)
    monkeypatch.setattr(sql_parse, "run", _fake_docker('psql:<stdin>:4: ERROR:  syntax error at or near "s"\n'))
    findings, error = run_snippets("postgres@sha256:0", snippets)
    assert error is None
    assert findings == ['statement ending at charts/podiumd/scripts/backup.yaml:14: syntax error at or near "s"']


def test_check_is_skipped_without_docker(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    def is_docker_up() -> bool:
        return False

    monkeypatch.setattr(sql_parse, "is_docker_running", is_docker_up)
    assert check_sql_parse(tmp_path, []) == (True, sql_parse.DOCKER_UNAVAILABLE)
