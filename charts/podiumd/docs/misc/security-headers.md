# Security response headers (IN-3162)

PodiumD's smoke tests (podiumd-tests `tests/smoke/test_web_security.py`) check
that every app root sends three protections on its HTML pages:

| Header | Protects against | Where it belongs |
| --- | --- | --- |
| `Strict-Transport-Security` (HSTS) | downgrade to plain HTTP, cookie theft over HTTP | the edge, where TLS terminates |
| `X-Content-Type-Options: nosniff` | the browser guessing a content type (MIME sniffing) | the app; the edge as a safety net |
| `X-Frame-Options` or CSP `frame-ancestors` | clickjacking (the page loaded in a hostile iframe) | only the app |

## What the edge does

Since 4.10.0 every route sets HSTS (`max-age=31536000`) and nosniff, with a
`ResponseHeaderModifier` on each HTTPRoute rule of NGINX Gateway Fabric.
`set` replaces a value the app sends itself, so a header is never sent twice.
Both headers have only one meaningful value for these apps, so the edge does
not weaken anything an app sends. The routes are deploy-side
(`ssl-gateway.yml` per environment), not in the podiumd chart; add the filter
with
[`migrate-gateway-security-headers.py`](../../scripts/migrate-gateway-security-headers.py),
see the [4.10.0 upgrade guide](../_UPGRADE_PATHS/4.9.5-to-4.10.0-upgrade.md#security-headers-at-the-edge-in-3162).

The `ResponseHeaderModifier` sets no `X-Frame-Options` and no CSP: some apps
are embedded in an iframe (Open Formulieren in Open Inwoner), and `set` would
replace the app's own policy. Only the app can decide whether it may be
framed.

## Header defaults where the app sends none

Since 4.11.0 every route also refers to the NGF `SnippetsFilter`
`security-header-defaults` (podiumd-chart-70 to -73). Unlike a
`ResponseHeaderModifier`, it adds a header only where the app sent none, with
an nginx `map` on the upstream's header, so an app's own policy always wins.
A `304 Not Modified` gets no default: an app such as Django leaves its policy
headers off a 304, and a browser applies a 304's headers to the cached 200, so
a default there would replace the app's own policy.

| Header | Default | Only when |
| --- | --- | --- |
| `Referrer-Policy` | `strict-origin-when-cross-origin` | the app sent none |
| `Permissions-Policy` | no accelerometer, camera, geolocation, gyroscope, magnetometer, microphone, payment or usb | the app sent neither `Permissions-Policy` nor `Feature-Policy` |
| `X-Frame-Options` | `SAMEORIGIN` | the app sent neither `X-Frame-Options` nor any CSP: an app with its own CSP decided about framing |
| `Content-Security-Policy` | `default-src 'none'; frame-ancestors 'self'` | the app sent none and the response is a `200` or `206` that is neither HTML nor JavaScript: files under `/static/` and `/media/`, which each app's nginx serves without the app's middleware. A Web or Service Worker takes its CSP from its script's response, so scripts get none |

It also hides `X-XSS-Protection`, which browsers no longer use; the nginx
configurations of the Open Zaak, Open Klant, ZAC and Zaakbrug charts still
send it.

With Open Inwoner chart 2.8.2 (#838, for PodiumD 4.10.4; 4.11.0 gets it
when it is rebased onto 4.10.4), Open Inwoner sends its own headers on
`/static` and `/media`: Content-Security-Policy, `X-Frame-Options: DENY`,
`Referrer-Policy: same-origin`, Permissions-Policy, nosniff and HSTS, set
under `openinwoner.nginx.config.securityHeaders`, and it removes
`X-XSS-Protection` on `/static`. Its `/media` CSP is stricter than the
default here (`sandbox`, `frame-ancestors 'none'`). From then on the filter
adds nothing there, because it only fills a header the app did not send; on
Open Inwoner's pages it still sets the defaults. Until that chart runs, this
filter's defaults cover Open Inwoner's files too. So podiumd-chart-70 is
closed for Open Inwoner once #838 is released, and for the other apps'
`/static/` and `/media/` by this filter.

nginx `map` variables are global to NGF's configuration. Two `map`s for the
same variable do not fail it: the last one silently wins, for every namespace
NGF serves. Keep `security-header-defaults` as the script writes it; a changed
copy in one namespace can change the defaults of all of them.

After applying, check on an app that sends no CSP of its own (PABC): reload a
page after the browser revalidated it (a `304` in the network tab), and the
page still shows. Also check the PDF preview of a document in ZAC and, where an
app has one, its service worker.

The route of the Office add-in refers to its own `SnippetsFilter`
`security-header-office-addin` instead (zgw-office-addin-7): Office on the web
frames its task pane, so a `SAMEORIGIN` default would break it inside Word. It
adds, each only where the add-in sent none:

| Header | Value |
| --- | --- |
| `Content-Security-Policy` | `frame-ancestors 'self'` and the Office on the web hosts (`*.officeapps.live.com`, `*.office.com`, `*.office365.com`, `*.cloud.microsoft`, `*.sharepoint.com`) |
| `Referrer-Policy` | `strict-origin-when-cross-origin` |
| `Permissions-Policy` | no camera, geolocation or microphone |

As with the defaults, a `304` gets none of them. It also hides
`X-Frame-Options`, which allows no other origin, and `X-XSS-Protection`. Microsoft
publishes no fixed list of the hosts that frame an add-in: when Word on the web
no longer loads the task pane, compare the parent origins in the browser's
developer tools with the list above.

[`migrate-gateway-security-headers.py`](../../scripts/migrate-gateway-security-headers.py)
adds the references and the `SnippetsFilter`s, in the routes' namespace (NGF
resolves an `ExtensionRef` there). NGF must run with snippets on:
`nginxGateway.snippets.enable: true` in its Helm values, `--snippets` in the
`nginx-gateway` container's args. Without it, NGF cannot resolve the
reference, and the Gateway API answers every rule that carries it with an
error (a 500). Apply the `SnippetsFilter` first and check that its status has
the condition `Accepted` before the routes. Where the gateway file has no
`SnippetsFilter` or `SnippetsPolicy` yet, SSC first runs the Haven pipeline
with `enableSnippetsFilter` on, once per cluster
([A1 of the 4.11.0 upgrade guide](../_UPGRADE_PATHS/4.10.5-to-4.11.0-upgrade.md#a1-ngf-snippets-on));
then check `--snippets` in the args, and only then run the script with
`--snippets-confirmed`. Without the flag the script changes nothing there, and
its error names `enableSnippetsFilter`. See the
[4.11.0 upgrade guide](../_UPGRADE_PATHS/4.10.5-to-4.11.0-upgrade.md#b1-hand-edits).

## What the apps send themselves

Measured on QA (4.10.0, 19 October 2026) inside the cluster, so without the
edge; OMC and Open Archiefbeheer from the check on 15 October.

| App | Vendor | nosniff | Frame protection | Needs a vendor fix |
| --- | --- | --- | --- | --- |
| PABC | Dimpact / ICATT (.NET) | no | no | nosniff and frame protection; **high**: an admin app that can be framed |
| ITA | ICATT (.NET) | no | n/a (login redirect) | nosniff |
| OMC (NotifyNL) | Worth Systems (.NET) | no | n/a (API) | nosniff |
| Open Archiefbeheer | Maykin | no (frontend) | yes | nosniff on the frontend |
| Open Beheer 0.9.1 | Maykin | no (frontend) | yes (`DENY`, `frame-ancestors 'none'`) | nosniff on the frontend |
| Open Formulieren | Maykin | yes | yes | none |

HSTS is not asked of vendors: it belongs at the edge, and Maykin leaves it to
the reverse proxy on purpose.

## Vendor ticket texts

Drafts to file with each vendor. They are not filed yet; whoever files one adds
the link to IN-3162.

### PABC (PodiumD Autorisatie Beheer Component)

> **Title:** Send `X-Content-Type-Options: nosniff` and frame protection
>
> PABC's web pages are sent without `X-Content-Type-Options` and without
> `X-Frame-Options` or a `Content-Security-Policy` `frame-ancestors`
> directive. Measured on PABC 2.1.0 (PodiumD 4.10.0): `GET /` with
> `Accept: text/html` returns `200` with only `Content-Type: text/html`.
>
> PABC is an administration application: it manages who may do what in
> ZAC and the other PodiumD apps. A page that any other site may load in an
> iframe allows clickjacking, where a user is tricked into clicking buttons
> in an invisible PABC page while logged in.
>
> Please add, to every response (for example with an ASP.NET Core
> middleware):
>
> - `X-Content-Type-Options: nosniff`
> - `Content-Security-Policy: frame-ancestors 'self'` (or `'none'` when PABC
>   is never framed), optionally also `X-Frame-Options: SAMEORIGIN` for old
>   browsers.
>
> HSTS is not needed in the application: the PodiumD edge sets it, and it
> also sets nosniff as a safety net. Frame protection cannot be set at the
> edge, because only the application knows whether it may be framed.

### ITA (Interne Taak Afhandeling)

> **Title:** Send `X-Content-Type-Options: nosniff`
>
> ITA's responses have no `X-Content-Type-Options` header (ITA in PodiumD
> 4.10.0). Without it, a browser may guess a response's content type
> (MIME sniffing) and, for example, run user-supplied content as script.
>
> Please add `X-Content-Type-Options: nosniff` to every response, for
> example with an ASP.NET Core middleware. The PodiumD edge sets it as a
> safety net and also sets HSTS, but each hosting party has to remember
> that; the application is the right place.

### OMC (NotifyNL Output Management Component)

> **Title:** Send `X-Content-Type-Options: nosniff`
>
> OMC's responses have no `X-Content-Type-Options` header (OMC 2.3.1 in
> PodiumD 4.10.0). Please add `X-Content-Type-Options: nosniff` to every
> response, for example with an ASP.NET Core middleware. It prevents a
> browser from guessing the content type of a response (MIME sniffing).
> The PodiumD edge sets it as a safety net, but each hosting party has to
> remember that.

### Open Archiefbeheer

> **Title:** Frontend: send `X-Content-Type-Options: nosniff`
>
> The Open Archiefbeheer frontend (the SPA served by its nginx) sends no
> `X-Content-Type-Options` header; the Django backend does. Please add to
> the frontend's nginx configuration:
>
> ```nginx
> add_header X-Content-Type-Options nosniff always;
> ```
>
> Frame protection is already there. HSTS is left to the reverse proxy, as
> before.

### Open Beheer

> **Title:** Frontend: send `X-Content-Type-Options: nosniff`
>
> The Open Beheer frontend (0.9.1) sends `X-Frame-Options: DENY` and a
> `Content-Security-Policy` with `frame-ancestors 'none'`, but no
> `X-Content-Type-Options`. Please add to the frontend's nginx
> configuration:
>
> ```nginx
> add_header X-Content-Type-Options nosniff always;
> ```
>
> HSTS is left to the reverse proxy, as before.

## Follow-up in podiumd-tests

Once every test environment has the edge headers, the non-strict xfails in
`test_web_security.py` go. One `strict=True` xfail stays for PABC's frame
protection, pointing to the PABC ticket, until PABC ships the fix.
