"""Add HSTS, nosniff and header defaults to every HTTPRoute rule in an environment's ssl-gateway.yml.

Several PodiumD apps send no Strict-Transport-Security and/or no
X-Content-Type-Options header (PABC, ITA, OMC, Open Archiefbeheer, Open Beheer,
Open Formulieren). HSTS belongs at the edge, where TLS terminates. nosniff is an
application concern, but it has only one value, so the edge can add it safely
until every vendor sends it. The edge here is NGINX Gateway Fabric: the
HTTPRoutes in <gemeente>/<env>/ssl-gateway.yml (ExternalsPodiumD and SSC's
hosting repo); the podiumd chart does not render routes.

The script gives every rule of every HTTPRoute one response header filter:

  - type: ResponseHeaderModifier
    responseHeaderModifier:
      set:
        - name: Strict-Transport-Security
          value: max-age=31536000
        - name: X-Content-Type-Options
          value: nosniff

`set` replaces a value the app sends itself, so the header is never sent twice.

It also gives every rule a reference to the NGF SnippetsFilter
security-header-defaults, and adds that SnippetsFilter to the file once, in the
routes' namespace:

  - type: ExtensionRef
    extensionRef:
      group: gateway.nginx.org
      kind: SnippetsFilter
      name: security-header-defaults

The SnippetsFilter adds Referrer-Policy, Permissions-Policy, X-Frame-Options
and, on files only (a 200 or 206 that is not an HTML page or a script), a
Content-Security-Policy, each only where the app sent none, so an app's own
policy always wins. A 304 gets none of them. X-Frame-Options is added
only when the app sent neither X-Frame-Options nor any CSP. It also hides
X-XSS-Protection, which browsers no longer use.

NGF must run with snippets on (--snippets, Helm value
nginxGateway.snippets.enable): without it every rule with the reference answers
an error. The script adds the reference only when the file already has a
SnippetsFilter or SnippetsPolicy, which works only with snippets on, or with
--snippets-confirmed. Otherwise it changes nothing and reports an error.

Per rule:
  - no ResponseHeaderModifier yet: the filter above is added after the rule's
    last filter (or as a new `filters:` list when the rule has none);
  - a ResponseHeaderModifier already there: only the missing headers are added to
    its `set` list. A header that is already set, added or removed there keeps the
    environment's choice (e.g. its own HSTS max-age with includeSubDomains).
    A choice weaker than the script's own gets a warning (in every mode, without
    changing the exit code): HSTS removed, without max-age or with a max-age
    below --hsts-max-age, and X-Content-Type-Options removed or not nosniff;
  - no reference to security-header-defaults yet: it is added after the rule's
    last filter;
  - a rule that redirects (RequestRedirect) or has no backendRefs is skipped: no
    backend answers it, so no response headers can be modified.

A route with a backendRef to a zgw-office-addin Service refers to the
SnippetsFilter security-header-office-addin instead: Office on the web frames
the add-in's task pane, so X-Frame-Options would break it. That SnippetsFilter
adds a Content-Security-Policy whose frame-ancestors allow only the add-in's own
origin and the Office on the web hosts, Referrer-Policy and Permissions-Policy,
each only where the add-in sent none and not on a 304, and hides X-Frame-Options
and X-XSS-Protection.

A SnippetsFilter of the script's already in the file is kept; when it differs
from the script's, the script warns. The routes that refer to one SnippetsFilter
must all be in one namespace. Other documents and other fields are left alone.
The file is edited line by line: only new lines are inserted, and the
SnippetsFilter is appended as a new document, so comments, quoting and the
file's layout stay as they are. Before writing, the script checks that the
edited file parses to exactly the original documents plus the additions; it
refuses to write a file that does not. Running it twice is safe: the second run
changes nothing.

Usage:
  pip install ruamel.yaml
  python3 migrate-gateway-security-headers.py --dry-run --gemeenten-dir <repo>/applications/gemeenten
  python3 migrate-gateway-security-headers.py --gemeenten-dir <repo>/applications/gemeenten
  python3 migrate-gateway-security-headers.py --check --gemeenten-dir <repo>/applications/gemeenten
  python3 migrate-gateway-security-headers.py --snippets-confirmed path/to/ssl-gateway.yml
  python3 migrate-gateway-security-headers.py path/to/ssl-gateway.yml ...
"""

from __future__ import annotations

import argparse
import copy
import re
import sys

from migrate_common import MigrationError
from migrate_common import load_rt_all
from migrate_common import load_safe_all
from migrate_common import plain_scalar
from migrate_common import run
from migrate_common import seq_offset
from ruamel.yaml.comments import CommentedMap, CommentedSeq

DEFAULT_HSTS_MAX_AGE = 31536000
HEADER_FILTER = "ResponseHeaderModifier"
NO_BACKEND_FILTERS = {"RequestRedirect"}
WARNING = "warning: "
DEFAULTS_FILTER = "security-header-defaults"
OFFICE_ADDIN_FILTER = "security-header-office-addin"
OFFICE_ADDIN_PREFIX = "zgw-office-addin"
# nginx adds no header whose value is empty, so each map yields "" where the app sent its own. A 304 gets
# none: apps (Django among them) leave their policy headers off a 304, whose headers update the cached 200.
DEFAULTS_DOC = """\
apiVersion: gateway.nginx.org/v1alpha1
kind: SnippetsFilter
metadata:
  name: security-header-defaults
{namespace}spec:
  snippets:
    - context: http
      value: |
        map "$status|$upstream_http_referrer_policy" $podiumd_referrer_policy {{
          "~^304\\|" "";
          "~\\|$" "strict-origin-when-cross-origin";
          default "";
        }}
        # A Feature-Policy is the app's own policy too (ZAC); both headers make Chrome warn.
        map "$status|$upstream_http_permissions_policy$upstream_http_feature_policy" $podiumd_permissions_policy {{
          "~^304\\|" "";
          "~\\|$" "accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), microphone=(), payment=(), usb=()";
          default "";
        }}
        # An app with its own CSP decided about framing (Keycloak frames its own pages cross-origin).
        map "$status|$upstream_http_x_frame_options|$upstream_http_content_security_policy" $podiumd_frame_options {{
          "~^304\\|" "";
          "~\\|\\|$" "SAMEORIGIN";
          default "";
        }}
        # Files only: an HTML page's policy is the app's, and a script's CSP would bind the worker it starts.
        # 'self' lets the app's own pages embed the file (ZAC's PDF preview in an <object>).
        map "$status|$upstream_http_content_security_policy|$upstream_http_content_type" $podiumd_file_csp {{
          "~*^20[06]\\|\\|(text/html|(text|application)/(x-)?(java|ecma)script)" "";
          "~^20[06]\\|\\|" "default-src 'none'; frame-ancestors 'self'";
          default "";
        }}
    - context: http.server.location
      value: |
        add_header Referrer-Policy $podiumd_referrer_policy always;
        add_header Permissions-Policy $podiumd_permissions_policy always;
        add_header X-Frame-Options $podiumd_frame_options always;
        add_header Content-Security-Policy $podiumd_file_csp always;
        proxy_hide_header X-XSS-Protection;
"""
# Own variable names: map variables are global to NGF's nginx, and a second map for a name silently replaces the
# first, for the routes of security-header-defaults too.
OFFICE_ADDIN_DOC = """\
apiVersion: gateway.nginx.org/v1alpha1
kind: SnippetsFilter
metadata:
  name: security-header-office-addin
{namespace}spec:
  snippets:
    - context: http
      value: |
        map "$status|$upstream_http_content_security_policy" $podiumd_addin_csp {{
          "~^304\\|" "";
          "~\\|$" "frame-ancestors 'self' https://*.officeapps.live.com https://*.office.com https://*.office365.com https://*.cloud.microsoft https://*.sharepoint.com";
          default "";
        }}
        map "$status|$upstream_http_referrer_policy" $podiumd_addin_referrer_policy {{
          "~^304\\|" "";
          "~\\|$" "strict-origin-when-cross-origin";
          default "";
        }}
        map "$status|$upstream_http_permissions_policy" $podiumd_addin_permissions_policy {{
          "~^304\\|" "";
          "~\\|$" "camera=(), microphone=(), geolocation=()";
          default "";
        }}
    - context: http.server.location
      value: |
        add_header Content-Security-Policy $podiumd_addin_csp always;
        add_header Referrer-Policy $podiumd_addin_referrer_policy always;
        add_header Permissions-Policy $podiumd_addin_permissions_policy always;
        proxy_hide_header X-Frame-Options;
        proxy_hide_header X-XSS-Protection;
"""
FILTER_DOCS = {DEFAULTS_FILTER: DEFAULTS_DOC, OFFICE_ADDIN_FILTER: OFFICE_ADDIN_DOC}


def headers(hsts_max_age: int) -> list[dict]:
    return [
        {"name": "Strict-Transport-Security", "value": f"max-age={hsts_max_age}"},
        {"name": "X-Content-Type-Options", "value": "nosniff"},
    ]


def _last_line(node, start_line: int) -> int:
    """The last line (0-based) a block node occupies, from ruamel's line info."""
    last = start_line
    if isinstance(node, CommentedMap):
        for key, value in node.items():
            key_line, _ = node.lc.key(key)
            value_line, _ = node.lc.value(key)
            last = max(last, key_line, value_line, _last_line(value, value_line))
    elif isinstance(node, CommentedSeq):
        for index, item in enumerate(node):
            item_line, _ = node.lc.item(index)
            last = max(last, item_line, _last_line(item, item_line))
    elif isinstance(node, str) and "\n" in node.rstrip("\n"):
        last = max(last, start_line + node.rstrip("\n").count("\n") + 1)
    return last


def _block_seq(node, what: str) -> CommentedSeq:
    # An empty list can only be written in flow style ([]), so it is refused too.
    if not isinstance(node, CommentedSeq) or not node or node.fa.flow_style():
        raise MigrationError(f"{what} is not a block list; add the headers by hand")
    return node


def _header_lines(items: list[dict], dash_col: int) -> list[str]:
    lines = []
    for item in items:
        lines.append(" " * dash_col + f"- name: {plain_scalar(item['name'])}")
        lines.append(" " * (dash_col + 2) + f"value: {plain_scalar(item['value'])}")
    return lines


def _filter_lines(items: list[dict], dash_col: int, offset: int) -> list[str]:
    """A ResponseHeaderModifier filter item, its "- " at dash_col."""
    body = dash_col + 2
    return [
        " " * dash_col + f"- type: {HEADER_FILTER}",
        " " * body + "responseHeaderModifier:",
        " " * (body + 2) + "set:",
        *_header_lines(items, body + 2 + offset),
    ]


def _ref(name: str) -> dict:
    return {"type": "ExtensionRef", "extensionRef": {"group": "gateway.nginx.org", "kind": "SnippetsFilter", "name": name}}


def _ref_lines(name: str, dash_col: int) -> list[str]:
    """The ExtensionRef filter item to SnippetsFilter name, its "- " at dash_col."""
    return [
        " " * dash_col + "- type: ExtensionRef",
        " " * (dash_col + 2) + "extensionRef:",
        *(" " * (dash_col + 4) + f"{key}: {value}" for key, value in _ref(name)["extensionRef"].items()),
    ]


def _has_ref(filters, name: str) -> bool:
    return any(isinstance(f, dict) and f.get("type") == "ExtensionRef"
               and (f.get("extensionRef") or {}).get("name") == name for f in filters or [])


def _route_filter(route: CommentedMap) -> str:
    """The SnippetsFilter a route refers to: the Office add-in's own, or the defaults."""
    rules = (route.get("spec") or {}).get("rules") or []
    addin = any(str(ref.get("name", "")).startswith(OFFICE_ADDIN_PREFIX)
                for rule in rules if isinstance(rule, dict)
                for ref in rule.get("backendRefs") or [] if isinstance(ref, dict))
    return OFFICE_ADDIN_FILTER if addin else DEFAULTS_FILTER


def _uses_snippets(docs: list) -> bool:
    return any(isinstance(d, dict) and d.get("kind") in {"SnippetsFilter", "SnippetsPolicy"} for d in docs)


def _filter_doc(name: str, namespace: str | None) -> str:
    return FILTER_DOCS[name].format(namespace=f"  namespace: {plain_scalar(namespace)}\n" if namespace else "")


class Inserts:
    """Lines to insert after given 0-based lines, applied bottom-up."""

    def __init__(self) -> None:
        self.ops: list[tuple[int, list[str]]] = []

    def after(self, line: int, new: list[str]) -> None:
        self.ops.append((line, new))

    def apply(self, lines: list[str]) -> list[str]:
        out = list(lines)
        ordered = sorted(enumerate(self.ops), key=lambda op: (op[1][0], op[0]), reverse=True)
        for _, (line, new) in ordered:
            out[line + 1:line + 1] = new
        return out


def _named(items, name: str) -> bool:
    return any(isinstance(i, dict) and str(i.get("name", "")).lower() == name.lower() for i in items or [])


def _value(items, name: str) -> str | None:
    for i in items or []:
        if isinstance(i, dict) and str(i.get("name", "")).lower() == name.lower():
            return str(i.get("value", ""))
    return None


def _weaker(present: list, removed: list, hsts_max_age: int) -> list[str]:
    """What an existing ResponseHeaderModifier sets weaker than the script would."""
    found = []
    removed_names = {str(r).lower() for r in removed}
    if "strict-transport-security" in removed_names:
        found.append("removes Strict-Transport-Security")
    hsts = _value(present, "Strict-Transport-Security")
    if hsts is not None:
        age = re.search(r"max-age\s*=\s*\"?(\d+)", hsts, re.IGNORECASE)
        if not age:
            found.append(f"Strict-Transport-Security has no max-age ({hsts!r})")
        elif int(age.group(1)) < hsts_max_age:
            found.append(f"Strict-Transport-Security max-age={age.group(1)} is below {hsts_max_age}")
    if "x-content-type-options" in removed_names:
        found.append("removes X-Content-Type-Options")
    nosniff = _value(present, "X-Content-Type-Options")
    if nosniff is not None and nosniff.strip().lower() != "nosniff":
        found.append(f"X-Content-Type-Options is {nosniff!r}, not nosniff")
    return found


def _complete_headers(filters: CommentedSeq, index: int, want_filter: dict, wanted: list[dict], local: int,
                      ins: Inserts, warnings: list[str], hsts_max_age: int) -> str | None:
    """Add the headers an existing ResponseHeaderModifier lacks; a weaker header is kept and warned about."""
    modifier = filters[index].get("responseHeaderModifier")
    if not isinstance(modifier, CommentedMap):
        raise MigrationError("a ResponseHeaderModifier filter has no responseHeaderModifier mapping; fix it by hand")
    present = [*(modifier.get("set") or []), *(modifier.get("add") or [])]
    removed = modifier.get("remove") or []
    warnings.extend(_weaker(present, removed, hsts_max_age))
    missing = [h for h in wanted if not _named(present, h["name"])
               and not any(str(r).lower() == h["name"].lower() for r in removed)]
    if not missing:
        return None
    want_filter["responseHeaderModifier"].setdefault("set", []).extend(copy.deepcopy(missing))
    if "set" in modifier:
        set_list = _block_seq(modifier["set"], "responseHeaderModifier.set")
        set_line, set_col = modifier.lc.key("set")
        ins.after(_last_line(set_list, set_line),
                  _header_lines(missing, set_col + seq_offset(set_list, set_col, local)))
    else:
        mod_line, mod_col = filters[index].lc.key("responseHeaderModifier")
        child_col = modifier.lc.key(next(iter(modifier)))[1] if modifier else mod_col + 2
        ins.after(_last_line(modifier, mod_line), [" " * child_col + "set:", *_header_lines(missing, child_col + local)])
    return "headers completed"


def _migrate_rule(rule: CommentedMap, rule_line: int, rule_col: int, want_rule: dict, wanted: list[dict],
                  offset: int, ins: Inserts, warnings: list[str], hsts_max_age: int, snippets: str) -> str | None:
    """Plan the inserts for one rule and apply the same change to want_rule. Returns a note or None.

    A header the rule already sets weaker than wanted is appended to warnings; it is kept as it is.
    """
    filters = rule.get("filters")
    types = [f.get("type") for f in filters or [] if isinstance(f, dict)]
    if NO_BACKEND_FILTERS & set(types) or not rule.get("backendRefs"):
        return "skipped (redirect or no backendRefs)"

    if "filters" in rule:
        filters = _block_seq(filters, "filters")
        key_line, key_col = rule.lc.key("filters")
        local = seq_offset(filters, key_col, offset)
        dash_col, anchor, head = key_col + local, _last_line(filters, key_line), []
    else:
        local = offset
        dash_col, anchor, head = rule_col + offset, _last_line(rule, rule_line), [" " * rule_col + "filters:"]
        want_rule["filters"] = []

    changes = []
    items: list[str] = []
    existing = [i for i, f in enumerate(filters or []) if isinstance(f, dict) and f.get("type") == HEADER_FILTER]
    if existing:
        changes.append(_complete_headers(filters, existing[0], want_rule["filters"][existing[0]], wanted, local,
                                         ins, warnings, hsts_max_age))
    else:
        items += _filter_lines(wanted, dash_col, local)
        want_rule["filters"].append({"type": HEADER_FILTER, "responseHeaderModifier": {"set": copy.deepcopy(wanted)}})
        changes.append("headers added")
    if not _has_ref(filters, snippets):
        items += _ref_lines(snippets, dash_col)
        want_rule["filters"].append(_ref(snippets))
        changes.append(f"{snippets} added")
    if items:
        ins.after(anchor, head + items)
    return ", ".join(c for c in changes if c) or None


def _add_filter_doc(name: str, docs: list, want: list, namespaces: set, notes: list[str]) -> str | None:
    """SnippetsFilter name's document to append, or None when the file has it already."""
    if not namespaces:
        return None
    if len(namespaces) > 1:
        names = ", ".join(sorted(str(n) for n in namespaces))
        raise MigrationError(f"routes in more than one namespace ({names}) need {name}; add it by hand")
    namespace = next(iter(namespaces))
    text = _filter_doc(name, namespace)
    ours = load_safe_all(text)[0]
    for doc, want_doc in zip(docs, want):
        if (isinstance(doc, CommentedMap) and doc.get("kind") == "SnippetsFilter"
                and (doc.get("metadata") or {}).get("name") == name
                and (namespace is None or (doc.get("metadata") or {}).get("namespace") == namespace)):
            if want_doc.get("spec") != ours["spec"]:
                notes.append(f"{WARNING}SnippetsFilter {name} differs from the script's; kept")
            return None
    want.append(ours)
    notes.append(f"SnippetsFilter {name}: added")
    return text


def migrate_text(text: str, hsts_max_age: int = DEFAULT_HSTS_MAX_AGE,
                 snippets_confirmed: bool = False) -> tuple[str, list[str]]:
    """Return (new_text, notes). Raises MigrationError."""
    docs = load_rt_all(text)
    want = load_safe_all(text)
    wanted = headers(hsts_max_age)
    ins = Inserts()
    notes: list[str] = []
    namespaces: dict[str, set] = {name: set() for name in FILTER_DOCS}
    refs_added = False
    for doc, want_doc in zip(docs, want):
        if not isinstance(doc, CommentedMap) or doc.get("kind") != "HTTPRoute":
            continue
        name = (doc.get("metadata") or {}).get("name", "?")
        rules = (doc.get("spec") or {}).get("rules")
        if not rules:
            continue
        rules = _block_seq(rules, f"HTTPRoute {name} spec.rules")
        snippets = _route_filter(doc)
        # A whole route's change in one note; per-rule details only when they differ.
        results = []
        for index, rule in enumerate(rules):
            if not isinstance(rule, CommentedMap):
                raise MigrationError(f"HTTPRoute {name} rule {index + 1} is not a mapping")
            line, col = rules.lc.item(index)
            weak: list[str] = []
            try:
                results.append(_migrate_rule(rule, line, col, want_doc["spec"]["rules"][index], wanted,
                                             seq_offset(rules, doc["spec"].lc.key("rules")[1], 2), ins,
                                             weak, hsts_max_age, snippets))
            except MigrationError as e:
                raise MigrationError(f"HTTPRoute {name} rule {index + 1}: {e}") from None
            notes.extend(f"{WARNING}{name} rule {index + 1} {w}; kept" for w in weak)
        refs_added |= any(f"{snippets} added" in (r or "") for r in results)
        if any(not (r or "").startswith("skipped") for r in results):
            namespaces[snippets].add((doc.get("metadata") or {}).get("namespace"))
        done = [r for r in results if r]
        if not done:
            continue
        if len(set(done)) == 1 and len(done) == len(results):
            notes.append(f"{name}: {done[0]}")
        else:
            notes.append(f"{name}: " + ", ".join(f"rule {i + 1} {r}" for i, r in enumerate(results) if r))

    doc_texts = [d for name, found in namespaces.items() if (d := _add_filter_doc(name, docs, want, found, notes))]
    if (refs_added or doc_texts) and not snippets_confirmed and not _uses_snippets(docs):
        raise MigrationError("no SnippetsFilter or SnippetsPolicy in the file shows that NGF runs with snippets on; "
                             "without them every route that refers to one answers an error. Ask SSC to run the "
                             "Haven pipeline with enableSnippetsFilter on, check --snippets in NGF's args, then "
                             "run again with --snippets-confirmed")
    if not ins.ops and not doc_texts:
        return text, notes
    out = "\n".join(ins.apply(text.split("\n")))
    for doc_text in doc_texts:
        out += ("" if out.endswith("\n") else "\n") + "---\n" + doc_text
    if load_safe_all(out) != want:
        raise MigrationError("self-check failed: the edited file does not match the intended routes; nothing written")
    return out, notes


def _change_notes(notes: list[str]) -> list[str]:
    """The notes --check shows: warnings and what is added or completed."""
    return [n for n in notes if n.startswith(WARNING) or " added" in n or " completed" in n]


def _positive_int(value: str) -> int:
    number = int(value)
    if number <= 0:
        raise argparse.ArgumentTypeError("must be positive")
    return number


def _add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--hsts-max-age",
        type=_positive_int,
        default=DEFAULT_HSTS_MAX_AGE,
        help=f"HSTS max-age in seconds (default {DEFAULT_HSTS_MAX_AGE}, one year)",
    )
    parser.add_argument(
        "--snippets-confirmed",
        action="store_true",
        help="NGF runs with snippets on; needed when the file has no SnippetsFilter or SnippetsPolicy yet",
    )


def _migrate(text: str, args: argparse.Namespace) -> tuple[str, list[str]]:
    return migrate_text(text, args.hsts_max_age, args.snippets_confirmed)


def _warned(_counts: dict[str, int], notes: list[list[str]]) -> str:
    warned = sum(any(n.startswith(WARNING) for n in file_notes) for file_notes in notes)
    return f"; {warned} with weaker headers kept (warnings above)" if warned else ""


if __name__ == "__main__":
    sys.exit(
        run(
            __doc__,
            _migrate,
            file_name="ssl-gateway.yml",
            add_arguments=_add_arguments,
            check_notes=_change_notes,
            summary_suffix=_warned,
        )
    )
