"""OCI registry helpers for fetching and verifying live image digests (same flow as /fetch-image-digest)."""

import json
import re

from collections.abc import Iterable
from http import HTTPStatus
from http.client import HTTPMessage
from pathlib import Path
from typing import IO
from typing import BinaryIO
from typing import TypedDict
from typing import override
from urllib.error import HTTPError
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.parse import urljoin
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler
from urllib.request import Request
from urllib.request import build_opener
from urllib.request import urlopen

from lib.chart.values_tree_primitives import get_path
from lib.chart.values_tree_primitives import text_at
from lib.procutil import run
from lib.version_numbers import NUMERIC_PREFIX_RE
from lib.version_numbers import TagVersion
from lib.version_numbers import dotted_numbers
from lib.version_numbers import newest_per_major
from lib.yaml_types import YamlValue
from lib.yaml_types import is_yaml_value

MANIFEST_ACCEPT = (
    "application/vnd.oci.image.index.v1+json,"
    "application/vnd.docker.distribution.manifest.list.v2+json,"
    "application/vnd.oci.image.manifest.v1+json,"
    "application/vnd.docker.distribution.manifest.v2+json"
)

# Known token realms, fetched up front to save the 401 round trip; other registries use
# _get_with_dynamic_auth.
TOKEN_ENDPOINTS = {
    "docker.io": "https://auth.docker.io/token?service=registry.docker.io&scope=repository:{repo}:pull",
    "ghcr.io": "https://ghcr.io/token?scope=repository:{repo}:pull",
}
MANIFEST_HOSTS = {
    "docker.io": "registry-1.docker.io",
}

BEARER_CHALLENGE_PARAM_RE = re.compile(r'(\w+)="([^"]*)"')


class TagCheck(TypedDict):
    """Whether one repository has a tag upstream: the repository, its
    parse_repo split, the tag, and registry_tag_exists' (exists, digest)."""

    repository: str
    host: str
    repo_path: str
    tag: str
    exists: bool
    digest: str | None


class ImagePathTagCheck(TagCheck):
    """A TagCheck for the image at one values-tree path."""

    path: str


def _read_json(resp: BinaryIO) -> YamlValue:
    """Parse a registry response body as JSON, raising URLError on a non-JSON 200.

    Rate-limit/proxy HTML pages are routine under load; URLError (an OSError) is what every
    caller already handles, so one bad response degrades to "can't tell" instead of a traceback."""
    raw = resp.read()
    where = getattr(resp, "url", None) or "registry"
    try:
        data: object = json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        msg = f"non-JSON response from {where}: {error}"
        raise URLError(msg) from error
    if not is_yaml_value(data):
        msg = f"unexpected JSON from {where}"
        raise URLError(msg)
    return data


def _read_token(resp: BinaryIO) -> str:
    """_read_json plus the ["token"] lookup; a missing token raises URLError too."""
    token = text_at(_read_json(resp), "token")
    if token is None:
        msg = "auth response carried no token"
        raise URLError(msg)
    return token


def _urlopen(url_or_req: str | Request, timeout: float | None = None):
    """urlopen, passing timeout= only when given.

    Tests mock urlopen with a single-arg callable."""
    # Hosts are config-derived trusted registries, never attacker-controlled (same as ruff S310 exemption).
    if timeout is None:
        return urlopen(url_or_req)  # nosec B310
    return urlopen(url_or_req, timeout=timeout)  # nosec B310


def parse_bearer_challenge(header_value: str | None):
    """Parse a `WWW-Authenticate: Bearer realm=...,service=...,scope=...` header into a dict.

    None unless it is a Bearer challenge with a realm."""
    if not header_value or not header_value.lower().startswith("bearer "):
        return None
    params = dict(BEARER_CHALLENGE_PARAM_RE.findall(header_value))
    return params if "realm" in params else None


class DropAuthOnRedirect(HTTPRedirectHandler):
    """Follow a redirect to another host without the Authorization header.

    Registries redirect blob downloads to a storage CDN (docker.elastic.co does),
    which answers HTTP 400 to the registry's bearer token."""

    @override
    def redirect_request(
        self,
        req: Request,
        fp: IO[bytes],
        code: int,
        msg: str,
        headers: HTTPMessage,
        newurl: str,
    ) -> Request | None:
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and urlsplit(newurl).netloc != urlsplit(req.full_url).netloc:
            new.remove_header("Authorization")
        return new


_BLOB_OPENER = build_opener(DropAuthOnRedirect)


def _urlopen_blob(url_or_req: str | Request, timeout: float | None = None):
    """_urlopen for blob downloads: redirects to another host drop the Authorization header."""
    # Same trusted registry hosts as _urlopen.
    return _BLOB_OPENER.open(url_or_req, timeout=timeout)  # nosec B310


def _get_with_dynamic_auth(
    url: str,
    repo: str,
    headers: dict[str, str],
    timeout: float | None = None,
    method: str = "GET",
):
    """Request url, retrying once with a token from the 401's Bearer challenge realm.

    Needed for registries not in TOKEN_ENDPOINTS, e.g. docker.elastic.co (realm
    docker-auth.elastic.co). Re-raises a 401 without a Bearer challenge. The retry uses the
    same method. A blob download follows a redirect to another host without the
    Authorization header (see DropAuthOnRedirect).

    The token is stored in `headers`, so a caller's next request with the same
    dict (list_tags' next page) skips the 401 and the token fetch."""
    opener = _urlopen_blob if "/blobs/" in url else _urlopen
    try:
        return opener(Request(url, headers=headers, method=method), timeout=timeout)
    except HTTPError as error:
        challenge = None
        if error.code == HTTPStatus.UNAUTHORIZED:
            challenge = parse_bearer_challenge(error.headers.get("WWW-Authenticate"))
        if not challenge:
            raise
        headers["Authorization"] = f"Bearer {_challenge_token(challenge, repo, timeout)}"
        return opener(Request(url, headers=headers, method=method), timeout=timeout)


def _challenge_token(challenge: dict[str, str], repo: str, timeout: float | None) -> str:
    """A pull token from a Bearer challenge's realm, for its scope (default: pull of `repo`) and service."""
    query = {"scope": challenge.get("scope") or f"repository:{repo}:pull"}
    if challenge.get("service"):
        query["service"] = challenge["service"]
    return _read_token(_urlopen(f"{challenge['realm']}?{urlencode(query)}", timeout=timeout))


# Hosts that reject even anonymous manifest reads (network restriction); check_image_digests
# reports their fetch errors separately. Add one only after confirming no auth flow reaches it
# (docker.elastic.co looked like this but just needed _get_with_dynamic_auth).
UNVERIFIABLE_HOSTS: set[str] = set()


def parse_repo(repository: str) -> tuple[str, str]:
    """Split a repository string into (registry_host, repo_path), Docker-style.

    The first segment is a host only if it contains "." or ":" or is "localhost"; otherwise
    it is Docker Hub, with un-namespaced official images under "library/"."""
    first, sep, _ = repository.partition("/")
    if sep and ("." in first or ":" in first or first == "localhost"):
        return first, repository[len(first) + 1 :]
    if not sep:
        return "docker.io", f"library/{repository}"
    return "docker.io", repository


def split_image_ref(ref: str) -> tuple[str, str | None, str | None]:
    """ "<repository>[:<tag>][@sha256:<digest>]" -> (repository, tag, digest), None for a missing part.

    A "host:port" colon is not a tag (a tag has no "/").
    """
    repo_and_tag, _, digest = ref.partition("@sha256:")
    repository, sep, tag = repo_and_tag.rpartition(":")
    if not sep or "/" in tag:
        return repo_and_tag, None, digest or None
    return repository, tag, digest or None


def _registry_request(
    registry_host: str, repo: str, path: str, accept: str | None, timeout: float | None
) -> tuple[str, dict[str, str]]:
    """(url, headers) for GET /v2/<repo>/<path> on registry_host's API host.

    Hosts in TOKEN_ENDPOINTS get their anonymous pull token up front; others
    get none, and _get_with_dynamic_auth answers their 401 challenge.
    """
    headers = {"Accept": accept} if accept else {}
    token_url_tmpl = TOKEN_ENDPOINTS.get(registry_host)
    if token_url_tmpl:
        headers["Authorization"] = f"Bearer {_read_token(_urlopen(token_url_tmpl.format(repo=repo), timeout=timeout))}"
    return f"https://{MANIFEST_HOSTS.get(registry_host, registry_host)}/v2/{repo}/{path}", headers


def _fetch_manifest_digest(
    url: str, repo: str, headers: dict[str, str], timeout: float | None, method: str
) -> tuple[bool, str | None]:
    """(exists, digest) from one manifest request; a 404 means (False, None), other errors propagate."""
    try:
        with _get_with_dynamic_auth(url, repo, headers, timeout=timeout, method=method) as resp:
            return True, resp.headers.get("Docker-Content-Digest")
    except HTTPError as error:
        if error.code == HTTPStatus.NOT_FOUND:
            return False, None
        raise


def registry_tag_exists(
    registry_host: str, repo: str, tag: str, timeout: float | None = None
) -> tuple[bool, str | None]:
    """Return (exists, digest) for <repo>:<tag>, with an anonymous pull token where needed.

    timeout (seconds) bounds every request; None waits indefinitely. Uses HEAD: only the
    Docker-Content-Digest header is read, and Docker Hub counts a manifest GET against the
    anonymous rate limit but not a HEAD. Falls back to GET only on 405."""
    url, headers = _registry_request(registry_host, repo, f"manifests/{tag}", MANIFEST_ACCEPT, timeout)
    try:
        return _fetch_manifest_digest(url, repo, headers, timeout, "HEAD")
    except HTTPError as error:
        if error.code != HTTPStatus.METHOD_NOT_ALLOWED:
            raise
        return _fetch_manifest_digest(url, repo, headers, timeout, "GET")


def check_repositories_at(repositories: Iterable[str], tag: str, known: Iterable[TagCheck] = ()) -> dict[str, TagCheck]:
    """{repository: TagCheck} of `tag`, one registry_tag_exists lookup per distinct image.

    An image with a check in `known` at the same tag is not looked up again.
    """
    lookups: dict[tuple[str, str, str], tuple[bool, str | None]] = {}
    for check in known:
        image = (check["host"], check["repo_path"], check["tag"])
        lookups[image] = (check["exists"], check["digest"])
    checks: dict[str, TagCheck] = {}
    for repository in repositories:
        if repository in checks:
            continue
        host, repo_path = parse_repo(repository)
        image = (host, repo_path, tag)
        if image not in lookups:
            lookups[image] = registry_tag_exists(host, repo_path, tag)
        exists, digest = lookups[image]
        checks[repository] = {
            "repository": repository,
            "host": host,
            "repo_path": repo_path,
            "tag": tag,
            "exists": exists,
            "digest": digest,
        }
    return checks


IMAGE_CONFIG_ACCEPT = "application/vnd.oci.image.config.v1+json,application/vnd.docker.container.image.v1+json"
# The node platform whose image variant is inspected in a multi-arch index.
NODE_PLATFORM = ("linux", "amd64")


def _registry_json(registry_host: str, repo: str, path: str, accept: str, timeout: float | None) -> YamlValue:
    """GET /v2/<repo>/<path> as JSON (see _registry_request)."""
    url, headers = _registry_request(registry_host, repo, path, accept, timeout)
    with _get_with_dynamic_auth(url, repo, headers, timeout=timeout) as resp:
        return _read_json(resp)


def _platform_manifest_digest(index: YamlValue) -> str:
    """The NODE_PLATFORM manifest's digest in a multi-arch index; URLError if it has none."""
    entries = get_path(index, "manifests")
    for entry in entries if isinstance(entries, list) else []:
        platform = (text_at(entry, "platform.os"), text_at(entry, "platform.architecture"))
        digest = text_at(entry, "digest")
        if platform == NODE_PLATFORM and digest:
            return digest
    msg = f"no {'/'.join(NODE_PLATFORM)} image in the index"
    raise URLError(msg)


def _config_blob_path(registry_host: str, repo: str, manifest: YamlValue, reference: str) -> str:
    """The "blobs/<digest>" path of `manifest`'s config; URLError if it has none."""
    config_digest = text_at(manifest, "config.digest")
    if not config_digest:
        msg = f"manifest of {registry_host}/{repo}:{reference} has no config"
        raise URLError(msg)
    return f"blobs/{config_digest}"


def image_config_user(registry_host: str, repo: str, reference: str, timeout: float | None = None) -> str:
    """The image's default user (its config "User"; "" means root), for a tag or digest `reference`.

    Reads the manifest and config blob only, no image pull. A multi-arch index
    uses its NODE_PLATFORM image. Raises URLError when the registry answers
    without a usable manifest or config.
    """
    manifest = _registry_json(registry_host, repo, f"manifests/{reference}", MANIFEST_ACCEPT, timeout)
    if get_path(manifest, "manifests") is not None:
        digest = _platform_manifest_digest(manifest)
        manifest = _registry_json(registry_host, repo, f"manifests/{digest}", MANIFEST_ACCEPT, timeout)
    blob = _config_blob_path(registry_host, repo, manifest, reference)
    config = _registry_json(registry_host, repo, blob, IMAGE_CONFIG_ACCEPT, timeout)
    return text_at(config, "config.User") or ""


HELM_CHART_CONFIG_ACCEPT = "application/vnd.cncf.helm.config.v1+json"


def chart_app_version(registry_host: str, repo: str, version: str, timeout: float | None = None) -> str | None:
    """An OCI Helm chart's appVersion, from its config blob (the chart's Chart.yaml metadata); None if unset.

    Raises URLError when the registry answers without a usable manifest or config.
    """
    manifest = _registry_json(registry_host, repo, f"manifests/{version}", MANIFEST_ACCEPT, timeout)
    blob = _config_blob_path(registry_host, repo, manifest, version)
    config = _registry_json(registry_host, repo, blob, HELM_CHART_CONFIG_ACCEPT, timeout)
    app_version = get_path(config, "appVersion")
    return None if app_version is None else str(app_version)


HISTORICAL_DIGEST_RE_TMPL = r'tag:\s*"?{version}@sha256:([0-9a-f]{{64}})'


def historical_digests_for_tag(values_path: Path, version: str) -> set[str]:
    """Every distinct digest git history of values_path has pinned for "tag: <version>@sha256:...".

    Two or more proves the tag drifted before; zero or one is inconclusive."""
    pattern = re.compile(HISTORICAL_DIGEST_RE_TMPL.format(version=re.escape(version)))
    result = run(
        ["git", "-C", str(values_path.parent), "log", "-p", "--", values_path.name], capture_output=True, text=True
    )
    if result.returncode != 0:
        return set()
    digests: set[str] = set()
    for line in result.stdout.splitlines():
        if line.startswith(("+++", "---")) or not line.startswith(("+", "-")):
            continue
        digest_match = pattern.search(line)
        if digest_match:
            digests.add(digest_match.group(1))
    return digests


LINK_NEXT_RE = re.compile(r'<([^>]+)>\s*;\s*rel="?next"?')
# Upper bound on followed "next" pages, so a registry that keeps answering with a
# next link can't loop forever; quay.io serves 100 tags per page. Reaching it is an
# error, not a partial list: on an oldest-first registry the unread pages hold the
# newest tags.
MAX_TAG_PAGES = 200


def _next_page_url(url: str, link_header: str | None) -> str | None:
    """The absolute URL of the Link header's rel="next" target, or None on the last page."""
    link_match = LINK_NEXT_RE.search(link_header or "")
    return urljoin(url, link_match.group(1)) if link_match else None


def list_tags(registry_host: str, repo: str):
    """All published tag names, via the generic OCI GET /v2/<repo>/tags/list endpoint.

    Follows the Link rel="next" pages (OCI distribution spec): quay.io serves
    100 tags per page, oldest first, so the first page alone misses every
    recent release. Raises URLError when a page repeats or MAX_TAG_PAGES is
    exceeded."""
    url, headers = _registry_request(registry_host, repo, "tags/list", None, None)
    tags: list[str] = []
    seen: set[str] = set()
    next_url: str | None = url
    while next_url is not None:
        if next_url in seen or len(seen) >= MAX_TAG_PAGES:
            reason = "a page repeats" if next_url in seen else f"more than {MAX_TAG_PAGES} pages"
            msg = f"tags/list of {repo} on {registry_host}: {reason}; the newest tags may be missing"
            raise URLError(msg)
        seen.add(next_url)
        page, next_url = _tags_page(next_url, repo, headers, urlsplit(url).netloc)
        tags.extend(page)
    return tags


def _tags_page(
    page_url: str,
    repo: str,
    headers: dict[str, str],
    netloc: str,
) -> tuple[list[str], str | None]:
    """(tag names, next page URL or None) of one tags/list page; URLError when it is not a list of names."""
    with _get_with_dynamic_auth(page_url, repo, headers) as resp:
        page = get_path(_read_json(resp), "tags") or []
        following = _next_page_url(page_url, resp.headers.get("Link"))
    if not isinstance(page, list) or not all(isinstance(tag, str) for tag in page):
        msg = f"tags/list response from {netloc} is not a list of tag names"
        raise URLError(msg)
    return [tag for tag in page if isinstance(tag, str)], following


def _split_tag(tag: str) -> tuple[str, str | None, str]:
    """("v", "3.14", "-slim") for "v3.14-slim": an optional "v", the leading dotted-digits
    run and everything after. ("", None, tag) if it doesn't start with a digit after the "v".

    The "v" is part of the variant: "v1.2" and "1.2" are different tag series."""
    tag_match = NUMERIC_PREFIX_RE.match(tag)
    if not tag_match:
        return "", None, tag
    return tag_match.group(1), tag_match.group(2), tag[tag_match.end() :]


def is_more_specific_tag(candidate: str, version: str):
    """True if candidate refines version, e.g. "3.14.7-slim" or "3.14-slim-trixie" for "3.14-slim".

    Not a string-prefix check: the numeric parts must match as whole dot components
    ("3.13" never refines "3.14"), and candidate's suffix must equal or extend version's."""
    cand_v, cand_num, cand_suffix = _split_tag(candidate)
    ver_v, ver_num, ver_suffix = _split_tag(version)
    if cand_num is None or ver_num is None or cand_v != ver_v:
        return False
    cand_parts, ver_parts = cand_num.split("."), ver_num.split(".")
    if cand_parts[: len(ver_parts)] != ver_parts:
        return False
    return cand_suffix == ver_suffix or cand_suffix.startswith(ver_suffix)


def find_newer_same_variant_tags(registry_host: str, repo: str, version: str) -> list[str]:
    """The highest published tag with version's "v" and suffix above version, one per major
    (see newest_per_major); [] if none or version isn't numeric.

    Unlike is_more_specific_tag, any newer same-variant release counts. Candidates must
    have as many dot components as version: frank-gateway publishes bare CI run-ID tags
    ("12294937630"), and (12294937630,) > (1, 1, 0) in tuple comparison."""
    ver_v, ver_num, ver_suffix = _split_tag(version)
    if ver_num is None:
        return []

    arity = len(ver_num.split("."))
    candidates: list[TagVersion] = []
    for tag in list_tags(registry_host, repo):
        tag_v, num, suffix = _split_tag(tag)
        same_variant = (tag_v, suffix) == (ver_v, ver_suffix)
        if num is not None and same_variant and len(num.split(".")) == arity:
            candidates.append((tag, dotted_numbers(num)))
    return newest_per_major(dotted_numbers(ver_num), candidates)


def find_more_specific_tag(registry_host: str, repo: str, version: str, live_digest: str):
    """A published tag more specific than version that currently has the same digest, or None.

    Evidence version is a rolling alias; reflects current registry state, not past drift."""
    candidates = sorted(
        tag for tag in list_tags(registry_host, repo) if tag != version and is_more_specific_tag(tag, version)
    )
    for tag in candidates:
        exists, digest = registry_tag_exists(registry_host, repo, tag)
        if exists and digest == live_digest:
            return tag
    return None


# Two digests in git history prove the tag has moved at least once.
_SLIDING_MIN_DIGESTS = 2


def is_sliding_tag(values_path: Path, registry_host: str, repo: str, version: str, live_digest: str):
    """True if this tag is expected to drift, so a digest mismatch is routine.

    Proof: >= 2 historical digests in git. Otherwise falls back to a more specific tag at the
    same live digest. A network error there counts as not sliding, so real mismatches are
    never downgraded."""
    if len(historical_digests_for_tag(values_path, version)) >= _SLIDING_MIN_DIGESTS:
        return True
    try:
        return find_more_specific_tag(registry_host, repo, version, live_digest) is not None
    except (URLError, OSError):
        return False
