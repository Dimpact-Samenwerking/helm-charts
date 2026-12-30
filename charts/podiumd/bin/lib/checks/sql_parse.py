"""Parse every SQL snippet the chart hands to psql, with PostgreSQL's own parser (pglast).

psql reports a syntax or quoting error only when the Job runs on an
environment; parsing here reports it before the deploy.
"""

import re

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

import yaml

from pglast import ast
from pglast import parser

from lib.checks.shellcheck import PSQL
from lib.checks.shellcheck import EmbeddedScript
from lib.checks.shellcheck import ShellScript
from lib.checks.shellcheck import find_shell_scripts
from lib.checks.shellcheck import script_location
from lib.render_scope import RenderedDoc
from lib.render_scope import ResourceLocations
from lib.render_scope import parse_rendered_doc
from lib.render_scope import render_chart_docs
from lib.render_scope import resource_identity
from lib.render_scope import split_own_docs
from lib.settings import gate_shellcheck_shells
from lib.yaml_types import YamlValue
from lib.yaml_types import is_yaml_value

_HEREDOC_RE = re.compile(r"<<(-?)\s*(?:'(\w+)'|\"(\w+)\"|(\w+))")
_FUNCTION_RE = re.compile(r"^\s*([A-Za-z_]\w*)\s*\(\)\s*\{(.*)$")
_PSQL_WORD_RE = re.compile(rf"\b{PSQL}\b")
# psql runs meta-commands (\echo, \set, ...) itself; the server never sees them.
_META_COMMAND_RE = re.compile(r"^\s*\\")
# psql variables (:name, :'name' and :"name"); not a ::cast, nor a colon inside a word or URL.
_PSQL_VARIABLE_RE = re.compile(r"(?<![:\w]):(?:'(\w+)'|\"(\w+)\"|([A-Za-z_]\w*))")
# DO's body is a string to the SQL parser; PL/pgSQL parses it as a function body.
_PLPGSQL_WRAPPER = "CREATE FUNCTION sql_parse() RETURNS void LANGUAGE plpgsql AS {body};"
_SCRIPT_SUFFIXES = {".sh": "sh", ".sql": PSQL}

type Locate = Callable[[int], str]


class SqlSnippet(NamedTuple):
    """SQL as psql gets it; `locate` names the source of a script line, the SQL's first line is `first_line`."""

    text: str
    first_line: int
    locate: Locate

    def location(self, sql_line: int) -> str:
        """The source location of psql's line `sql_line` (1-based)."""
        return self.locate(self.first_line + sql_line - 1)


@dataclass(frozen=True)
class RenderedLocation:
    """A script line in a rendered doc, as shellcheck names it."""

    origin: EmbeddedScript
    locations: ResourceLocations

    def __call__(self, line: int) -> str:
        """script_location of `line`."""
        return script_location(self.origin, str(line), self.locations)


@dataclass(frozen=True)
class FileLocation:
    """A script line in a file under scripts/: its file line, else its script line."""

    name: Path
    script_path: str
    offset: int | None

    def __call__(self, line: int) -> str:
        """'<file>:<line>', or '<file> (<path>) — script line <line>' when the script was not found in the file."""
        if self.offset is None:
            return f"{self.name} ({self.script_path}) — script line {line}"
        return f"{self.name}:{self.offset + line}"


class Heredoc(NamedTuple):
    """A quoted-delimiter heredoc fed to psql: its first body line in the script (1-based) and its body."""

    first_line: int
    body: str


def _first_index(lines: list[str], start: int, matches: Callable[[str], bool]) -> int | None:
    """Index of the first line from `start` on that `matches`, or None."""
    hits = (pos for pos, text in enumerate(lines[start:], start) if matches(text))
    return next(hits, None)


def _function_body(lines: list[str], index: int, rest: str) -> list[str]:
    """The lines of the shell function opened on `lines[index]`, whose text after "{" is `rest`."""
    # "${1}" also holds a "}": only a closing brace at the end makes a one-line function.
    if rest.rstrip().endswith("}"):
        return [rest]
    # The function's own "}" has the indentation of its opening line, so an inner function's does not end it.
    opening = lines[index]
    indent = opening[: len(opening) - len(opening.lstrip())]
    end = _first_index(lines, index + 1, lambda text: text.rstrip() == f"{indent}}}")
    return [rest, *lines[index + 1 : end]]


def _psql_functions(lines: list[str]) -> set[str]:
    """Names of the shell functions whose body calls psql."""
    names: set[str] = set()
    for index, line in enumerate(lines):
        match = _FUNCTION_RE.match(line)
        body = _function_body(lines, index, match.group(2)) if match else []
        if match and any(_PSQL_WORD_RE.search(part) for part in body):
            names.add(match.group(1))
    return names


def _psql_callers(lines: list[str]) -> re.Pattern[str]:
    """Matches psql or a shell function of `lines` that calls it, as a word."""
    callers = sorted({PSQL, *_psql_functions(lines)})
    names = "|".join(re.escape(name) for name in callers)
    return re.compile(rf"\b(?:{names})\b")


class HeredocOpener(NamedTuple):
    """A heredoc's delimiter, whether it is quoted (its body is literal) and whether "<<-" strips tabs."""

    delimiter: str
    quoted: bool
    strip_tabs: bool

    def as_read(self, text: str) -> str:
        """`text` as the shell reads a heredoc line: without leading tabs after "<<-"."""
        return text.lstrip("\t") if self.strip_tabs else text

    def is_end(self, text: str) -> bool:
        """Whether `text` ends the heredoc, as the shell matches it."""
        return self.as_read(text) == self.delimiter

    def body(self, lines: list[str]) -> str:
        """The heredoc's text from its body `lines`."""
        joined = "\n".join(self.as_read(line) for line in lines)
        return f"{joined}\n"


def _heredoc_opener(line: str, callers: re.Pattern[str]) -> HeredocOpener | None:
    """The heredoc that `line` opens for a psql caller, or None."""
    match = _HEREDOC_RE.search(line)
    if match is None or not callers.search(line[: match.start()]):
        return None
    single, double, bare = match.group(2), match.group(3), match.group(4)
    return HeredocOpener(single or double or bare, bare is None, match.group(1) == "-")


def psql_heredocs(script: str) -> tuple[list[Heredoc], int]:
    """The heredocs in `script` that psql (directly or through a shell function) reads.

    Returns them and the number left out because their delimiter is unquoted:
    the shell expands those, so their text is not the SQL psql gets.
    """
    lines = script.split("\n")
    callers = _psql_callers(lines)
    found: list[Heredoc] = []
    unquoted = 0
    index = 0
    while index < len(lines):
        opener = _heredoc_opener(lines[index], callers)
        end = _first_index(lines, index + 1, opener.is_end) if opener else None
        if opener is None or end is None:
            index += 1
            continue
        if opener.quoted:
            body = opener.body(lines[index + 1 : end])
            found.append(Heredoc(index + 2, body))
        else:
            unquoted += 1
        index = end + 1
    return found, unquoted


def script_file_offset(file_lines: list[str], script: str) -> int | None:
    """0-based line of `file_lines` where `script` (a YAML block scalar's text) starts, when it matches exactly once."""
    wanted = [text.strip() for text in script.rstrip("\n").split("\n")]
    stripped = [text.strip() for text in file_lines]
    window = len(wanted)
    candidates = range(len(stripped) - window + 1)
    starts = [start for start in candidates if stripped[start : start + window] == wanted]
    return starts[0] if len(starts) == 1 else None


def server_sql(text: str) -> str:
    """`text` as psql sends it to the server: meta-command lines blanked, variables given a dummy value.

    Line numbers stay the same.
    """
    lines = ("" if _META_COMMAND_RE.match(line) else line for line in text.split("\n"))
    return _PSQL_VARIABLE_RE.sub(_dummy_value, "\n".join(lines))


def _dummy_value(match: re.Match[str]) -> str:
    """A psql variable's dummy value, quoted as :'name' or :"name" asks."""
    if match.group(1):
        return "'x'"
    return '"x"' if match.group(2) else "x"


def _dollar_quoted(body: str) -> str:
    """`body` in a dollar quote whose tag does not occur in it."""
    tag = "$sql_parse$"
    while tag in body:
        tag = f"${tag.strip('$')}_$"
    return f"{tag}{body}{tag}"


def do_body(statement: ast.Node | None) -> str | None:
    """The PL/pgSQL body of a DO statement, or None for another statement or language."""
    if not isinstance(statement, ast.DoStmt):
        return None
    options = {item.defname: item.arg for item in statement.args or () if isinstance(item, ast.DefElem)}
    language = options.get("language")
    if isinstance(language, ast.String) and language.sval != "plpgsql":
        return None
    body = options.get("as")
    return body.sval if isinstance(body, ast.String) else None


def _line_at(text: str, offset: int) -> int:
    """The 1-based line of `text` that holds character `offset`."""
    return text.count("\n", 0, offset) + 1


def _error_parts(error: parser.ParseError) -> tuple[str, int | None]:
    """A parse error's message and its 0-based offset in the parsed text, when it has one."""
    parts: tuple[object, ...] = error.args
    message = str(parts[0])
    location = parts[1] if len(parts) > 1 else None
    return message, location if isinstance(location, int) else None


def _plpgsql_error(body: str) -> str | None:
    """The message of PL/pgSQL's syntax error in a DO block's `body`, or None."""
    try:
        parser.parse_plpgsql_json(_PLPGSQL_WRAPPER.format(body=_dollar_quoted(body)))
    except parser.ParseError as error:
        return _error_parts(error)[0]
    return None


def _do_block_error(text: str, raw: ast.RawStmt) -> tuple[int, str] | None:
    """(line where it ends, message) when `raw` is a DO block whose PL/pgSQL does not parse, else None."""
    body = do_body(raw.stmt)
    message = None if body is None else _plpgsql_error(body)
    if message is None:
        return None
    start = raw.stmt_location or 0
    end = start + raw.stmt_len if raw.stmt_len else len(text.rstrip())
    return _line_at(text, end), f"{message} (in the DO block that ends here)"


def sql_errors(text: str) -> list[tuple[int, str]]:
    """(line, message) of the syntax error in `text`, else of each DO block whose PL/pgSQL does not parse.

    The parser stops at the first SQL syntax error. A PL/pgSQL error has no
    position in `text`, so it names the line where its DO block ends.
    """
    try:
        statements = parser.parse_sql(text)
    except parser.ParseError as error:
        message, location = _error_parts(error)
        # Without a location ("at end of input") the error is at the last character, not after a final newline.
        return [(_line_at(text, len(text.rstrip()) if location is None else location), message)]
    return [found for raw in statements if (found := _do_block_error(text, raw)) is not None]


def snippet_findings(snippet: SqlSnippet) -> list[str]:
    """'<location>: <message>' for each syntax error in `snippet`."""
    errors = sql_errors(server_sql(snippet.text))
    return [f"{snippet.location(line)}: {message}" for line, message in errors]


def _script_snippets(script: str, shell: str, locate: Locate) -> tuple[list[SqlSnippet], int]:
    """The SQL in one script: all of a `psql -c` argument or *.sql entry, else its psql heredocs."""
    if shell == PSQL:
        return [SqlSnippet(script, 1, locate)], 0
    heredocs, unquoted = psql_heredocs(script)
    return [SqlSnippet(doc.body, doc.first_line, locate) for doc in heredocs], unquoted


def configmap_scripts(doc: YamlValue, source: str) -> list[ShellScript]:
    """A ConfigMap's data entries that are scripts to mount: *.sh as a shell script, *.sql as SQL."""
    if not isinstance(doc, dict) or doc.get("kind") != "ConfigMap":
        return []
    data = doc.get("data")
    if not isinstance(data, dict):
        return []
    return [
        ShellScript(source, f".data.{key}", _SCRIPT_SUFFIXES[Path(key).suffix], value)
        for key, value in data.items()
        if isinstance(value, str) and Path(key).suffix in _SCRIPT_SUFFIXES
    ]


def _doc_scripts(doc: YamlValue, source: str, shell_names: set[str]) -> list[ShellScript]:
    """The scripts in one doc: container `<shell|psql> -c` arguments and ConfigMap script entries."""
    return [*find_shell_scripts(doc, source, shell_names | {PSQL}), *configmap_scripts(doc, source)]


def rendered_snippets(
    own_docs: list[RenderedDoc], shell_names: set[str], locations: ResourceLocations
) -> tuple[list[SqlSnippet], int]:
    """The SQL in the own templates, located by script line and rendered line."""
    snippets: list[SqlSnippet] = []
    unquoted = 0
    for source, doc_text in own_docs:
        parsed = parse_rendered_doc(doc_text)
        if parsed is None:
            continue
        identity = resource_identity(parsed)
        for script in _doc_scripts(parsed, source, shell_names):
            location = RenderedLocation(EmbeddedScript(*script, *identity), locations)
            found, skipped = _script_snippets(script.script_text, script.shell, location)
            snippets.extend(found)
            unquoted += skipped
    return snippets, unquoted


def _manifest_snippets(text: str, name: Path, shell_names: set[str]) -> tuple[list[SqlSnippet], int]:
    """The SQL in one manifest under scripts/, located by file line."""
    snippets: list[SqlSnippet] = []
    unquoted = 0
    file_lines = text.split("\n")
    docs = [doc for doc in yaml.safe_load_all(text) if doc is not None and is_yaml_value(doc)]
    for doc in docs:
        for script in _doc_scripts(doc, str(name), shell_names):
            location = FileLocation(name, script.path, script_file_offset(file_lines, script.script_text))
            found, skipped = _script_snippets(script.script_text, script.shell, location)
            snippets.extend(found)
            unquoted += skipped
    return snippets, unquoted


def file_snippets(chart_dir: Path, shell_names: set[str]) -> tuple[list[SqlSnippet], int]:
    """The SQL in scripts/: manifests applied by hand and shell scripts, located by file line."""
    snippets: list[SqlSnippet] = []
    unquoted = 0
    repo_dir = chart_dir.parent.parent
    for path in sorted([*chart_dir.glob("scripts/**/*.yaml"), *chart_dir.glob("scripts/**/*.sh")]):
        name = path.relative_to(repo_dir)
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".sh":
            found, skipped = _script_snippets(text, "sh", FileLocation(name, "", 0))
        else:
            found, skipped = _manifest_snippets(text, name, shell_names)
        snippets.extend(found)
        unquoted += skipped
    return snippets, unquoted


def check_sql_parse(chart_dir: Path, extra_args: list[str]) -> tuple[bool, str]:
    """Parse the SQL of the own templates and scripts/; vendored charts' SQL is not checked."""
    rendered, error = render_chart_docs(chart_dir, extra_args)
    if rendered is None:
        return False, error or "helm template failed to render"
    shell_names = gate_shellcheck_shells(chart_dir)
    own_docs, _ = split_own_docs(rendered.docs)
    in_templates, unquoted_templates = rendered_snippets(own_docs, shell_names, rendered.locations)
    in_files, unquoted_files = file_snippets(chart_dir, shell_names)
    snippets = [*in_templates, *in_files]
    findings = [finding for snippet in snippets for finding in snippet_findings(snippet)]
    unquoted = unquoted_templates + unquoted_files
    skipped = f", {unquoted} heredoc(s) with an unquoted delimiter not checked" if unquoted else ""
    if findings:
        print(f"Found {len(findings)} SQL syntax error(s) in this chart's own SQL:")
        for finding in findings:
            print(f"  {finding}")
    else:
        print(f"OK: {len(snippets)} SQL snippet(s) parse{skipped}")
    return not findings, f"{len(findings)} syntax error(s) in {len(snippets)} SQL snippet(s){skipped}"
