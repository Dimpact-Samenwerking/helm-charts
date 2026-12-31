"""lib.checks.sql_parse: finding the SQL handed to psql, parsing it, and mapping errors back to their source."""

from pathlib import Path

from lib.checks.sql_parse import Heredoc
from lib.checks.sql_parse import file_snippets
from lib.checks.sql_parse import psql_heredocs
from lib.checks.sql_parse import rendered_snippets
from lib.checks.sql_parse import script_file_offset
from lib.checks.sql_parse import server_sql
from lib.checks.sql_parse import snippet_findings
from lib.checks.sql_parse import sql_errors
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


def test_function_whose_first_line_has_a_parameter_expansion():
    script = 'q() { db="${1}"\n  psql -X -d "$db"\n}\nq app <<\'SQL\'\nSELECT 4;\nSQL\n'
    assert psql_heredocs(script) == ([Heredoc(5, "SELECT 4;\n")], 0)


def test_function_with_an_inner_function_counts_as_a_psql_caller():
    """An inner function's "}" does not end the outer function's body."""
    script = "run_sql() {\n  helper() {\n    :\n  }\n  psql -X \"$@\"\n}\nrun_sql <<'Q'\nSELECT 5;\nQ\n"
    assert psql_heredocs(script) == ([Heredoc(8, "SELECT 5;\n")], 0)


def test_server_sql_blanks_meta_commands_and_fills_variables():
    text = r"""\echo 'Backup:'
SELECT :'name', :count, :"col", x::text, 'http://host:8080/a';
"""
    assert server_sql(text) == "\nSELECT 'x', x, \"x\", x::text, 'http://host:8080/a';\n"


def test_sql_error_names_its_own_line():
    assert sql_errors("SELECT 1;\nSELECT 'ZAC's tables';\n") == [(2, 'syntax error at or near "tables"')]


def test_error_at_end_of_input_names_the_last_line():
    """An error without a location ("at end of input") is on the snippet's last line, not after it."""
    assert sql_errors("SELECT 1 FROM\n") == [(1, "syntax error at end of input")]


def test_unterminated_string_is_an_error():
    assert sql_errors("SELECT 1;\nSELECT 'abc\n") == [(2, 'unterminated quoted string at or near "\'abc\n"')]


def test_plpgsql_error_names_the_end_of_its_do_block():
    text = "SELECT 1;\nDO $$\nBEGIN\n  IF true THEN NULL;\nEND $$;\nSELECT 2;\n"
    assert sql_errors(text) == [(5, "syntax error at end of input (in the DO block that ends here)")]


def test_valid_sql_and_other_languages_have_no_errors():
    text = "BEGIN;\nDO $$\nBEGIN\n  RAISE NOTICE 'a $sql_parse$ b';\nEND $$;\nDO LANGUAGE plperl $$ any; $$;\nCOMMIT;\n"
    assert sql_errors(text) == []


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


def test_findings_name_the_source_line(tmp_path: Path):
    chart_dir = tmp_path / "charts" / "podiumd"
    (chart_dir / "scripts").mkdir(parents=True)
    (chart_dir / "scripts" / "backup.yaml").write_text(APOSTROPHE_JOB, encoding="utf-8")
    snippets, _ = file_snippets(chart_dir, SHELLS)
    # The RAISE line is file line 14, the DO block ends on 15.
    assert snippet_findings(snippets[0]) == [
        'charts/podiumd/scripts/backup.yaml:15: syntax error at or near "s" (in the DO block that ends here)'
    ]
