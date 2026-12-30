# PodiumD {version}

{Patch|Minor}release op {baseline}, uitgebracht op {datum} ([#{release PR}](https://github.com/Dimpact-Samenwerking/helm-charts/pull/{release PR})).

Wat gemeenten zelf moeten doen staat op de [releasepagina in de wiki](https://dimpact.atlassian.net/wiki/spaces/PCP/pages/7602191/Releases+PodiumD).

## In het kort

- {aantal} componenten bijgewerkt; grootste stap: {component en waarom}.
- {aanleiding van de release, als die er is, bijvoorbeeld een beveiligingsupdate}.
- Impact voor SSC: {klein|middel|groot}, {één zin waarom}.
- {waar en hoe getest}.

## Bijgewerkte componenten

| Component | Versie | Omvang | Impact helm-charts | Impact SSC |
| --- | --- | --- | --- | --- |
| {component} | {oud} → {nieuw} (chart {oud} → {nieuw}) | **{Klein|Middel|Groot}**: {reden} | {wat wij in de chart hebben aangepast} | {wat SSC moet doen, of: Nieuwe image mirroren} |

{Nieuwe digests voor dezelfde tags, als die er zijn.}

## Configuratiewijzigingen

| Wijziging | Impact helm-charts | Impact SSC |
| --- | --- | --- |
| {wijziging} ([{Jira}](https://dimpact.atlassian.net/browse/{Jira})) | {wat er in de chart verandert} | {actie, of: Geen} |

## Wat wij hebben gecontroleerd

- **{Live of deploytest}:** {omgeving, wat gecontroleerd, resultaat}.
- **Deploys op QA:** {n} deploys (rev {eerste}–{laatste}, {datum}–{datum}), waarvan {n} mislukt en opnieuw uitgevoerd; {n} PR's zijn op QA geweest.
- **Chartcontroles:** {welke `verify-podiumd`-checks}.
- **Niet getest:** {wat alleen met chartcontroles is gevalideerd, of uitgesteld}.
- **Bekende problemen buiten deze release:** {indien van toepassing}, zie
  [Bekende problemen](#bekende-problemen).

## Bekende problemen

<!-- Alleen als er bekende fouten in de applicaties zijn. Bron: de tabel in README.md van
     Dimpact-Samenwerking/PodiumD-Known-Issues (privé), zie "Bekende problemen" in SKILL.md. Noem alleen wat
     gemeenten of SSC merken; geen reproductiestappen. Security findings alleen als aantal
     per severity in de tabel hieronder. -->

| Severity | Probleem | Component | Gevolg | Oplossing |
| --- | --- | --- | --- | --- |
| {Kritiek, Hoog, Middel of Opgelost} | {wat er misgaat} | {component en versie} | {wat gemeenten of SSC merken} | {upstream-versie met de fix, onze PR of Jira-issue, workaround, of "Nog geen"} |

### Geaccepteerde risico's

<!-- Alleen als een open probleem een accepted:-regel voor deze release heeft
     (issue_counts.py, known_issues.accepted_risks). Ze blijven ook in de tabel
     hierboven en in de tellingen staan. -->

Voor deze release is besloten uit te brengen met deze open problemen. Het
besluit geldt alleen voor deze release.

| Severity | Probleem | Geaccepteerd door | Datum | Reden |
| --- | --- | --- | --- | --- |
| {Kritiek of Hoog} | {wat er misgaat, één regel} | {wie} | {datum} | {reden} |

### Security findings

Bevindingen met gevolgen voor de beveiliging noemen we alleen als aantal per
severity, net als de CVE's: de details maken we pas bekend nadat ze bij de
leveranciers zijn gemeld of opgelost.

| Severity | Aantal | Met oplossing of workaround |
| --- | --- | --- |
| Kritiek | {n} | {n: PR of Jira-issue, of "-"} |
| Hoog | {n} | {…} |
| Middel | {n} | {…} |
| Laag | {n} | {…} |

## Bevindingen in cijfers

Bron: het interne overzicht van bekende problemen (stand {datum}); nieuw en
opgelost sinds {baseline}. Een bevinding kan ouder zijn dan deze release.

| Herkomst | Open | Kritiek | Hoog | Middel | Laag en info | Nieuw | Opgelost |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Testbevindingen | {n} | {n} | {n} | {n} | {n} | {n} | {n} |
| Securityreviews | {n} | {n} | {n} | {n} | {n} | {n} | {n} |
| Image-scanner (CVE's boven laag) | {n} | {n} | {n} | {n} | {n} | {n} | {n} |
| Hostingstandaarden | {n} | {n} | {n} | {n} | {n} | {n} | {n} |
| Overig | {n} | {n} | {n} | {n} | {n} | {n} | {n} |
| **Totaal** | {n} | {n} | {n} | {n} | {n} | {n} | {n} |

De image-scanner meldde voor {version} in totaal {n} CVE-bevindingen: {n}
beoordeeld als laag (deels automatisch), {n} hoger dan laag, {n} nog te
beoordelen en {n} gesloten zonder beoordeling.

### Verloop per week

Bron: het interne overzicht van bekende problemen en de testsuite podiumd-tests, per week; de gestippelde lijnen
zijn de PodiumD-releases. "Opgelost" is hier: naar Fixed of "Fixed, not released" in die week, dus ook fixes die pas
in een latere release uitkomen.

![Open bekende problemen per herkomst, per week](img/{version}/known-issues-open.svg)

![Opgeloste bekende problemen per week](img/{version}/known-issues-resolved.svg)

![Testfuncties in podiumd-tests, per week](img/{version}/tests.svg)

{tabellen uit trend.md}

## Nog open voor {version}

<!-- Alleen zolang de release niet uit is. -->

Bron: [{Jira} "PodiumD {version} bouwen"](https://dimpact.atlassian.net/browse/{Jira})
(stand {datum}). Van de {n} subtaken zijn er {n} klaar, {n} in review,
{n} in uitvoering en {n} nog niet gestart. De PR-status komt uit GitHub.

### In review

| Jira | Onderwerp | PR |
| --- | --- | --- |
| [{Jira}](https://dimpact.atlassian.net/browse/{Jira}) | {onderwerp} | [#{PR}](https://github.com/Dimpact-Samenwerking/helm-charts/pull/{PR}) |

### In uitvoering

{zelfde tabel}

### Nog niet gestart

{zelfde tabel}

## Review en kwaliteit

Bron: GitHub, PR's naar `feature/podiumd-{version}` (stand {datum}).

- **{n} PR's**, waarvan {n} gemerged en {n} open; samen +{n} / −{n} regels.
- **{n} reviews**: {n} goedkeuringen en {n} keer "changes requested".
- **Reviewers:** {n} collega's naast de auteur.
- **Reviewdiscussies:** {n}, waarvan {n} opgelost. Nog open: {PR's}.
- **Doorlooptijd:** mediaan {n} dag van openen tot merge.
- **Zonder review gemerged:** {grote PR's met wat het testte; kleine alleen tellen}.
- **Release-PR:** {commits, bestanden, regels, reviews}.

## Werk buiten helm-charts

Bron: git, {baseline-datum} tot {datum}. Privérepositories alleen als aantal.

| Onderdeel | Commits | Bijdragers | Regels | Wat |
| --- | --- | --- | --- | --- |
| podiumd-tests (testset) | {n} | {n} | +{n} / −{n} | {n} tests toegevoegd, {n} verwijderd |
| podiumd-minikube (lokale testomgeving) | {n} | {n} | +{n} / −{n} | {wat} |
| Het interne overzicht van bekende problemen | {n} | {n} | +{n} / −{n} | {n} nieuwe meldingen |
| De QA-infrastructuur | {n} | {n} | +{n} / −{n} | {wat} |
| De reviewtooling | {n} | {n} | +{n} / −{n} | {n} lokale LLM-reviews van {n} PR's |
| De inrichting van de externe ontwikkelomgevingen | {n} | {n} | +{n} / −{n} | {n} PR's gemerged |
| Releasetooling in helm-charts (scripts, controles, skills, workflows) | {n} | {n} | +{n} / −{n} | {wat} |
| De monitoring-logging-chart | {n} | {n} | +{n} / −{n} | {wat} |

Testruns tegen {version}: {n} ({n} full, {n} core, {n} smoke), samen {n}
testresultaten waarvan {n} geslaagd.

## Documentatie voor SSC

- [Upgradehandleiding {baseline} → {version}](https://github.com/Dimpact-Samenwerking/helm-charts/blob/main/charts/podiumd/docs/_UPGRADE_PATHS/{baseline}-to-{version}-upgrade.md)
- [Values-wijzigingen](https://github.com/Dimpact-Samenwerking/helm-charts/blob/main/charts/podiumd/docs/_UPGRADE_PATHS/{baseline}-to-{version}-values-deltas.md)
- [Gemeentespecifieke punten](https://github.com/Dimpact-Samenwerking/helm-charts/blob/main/charts/podiumd/docs/_UPGRADE_PATHS/{baseline}-to-{version}-gemeente-specific.md)
- [Images (`images-{version}.yaml`)](https://github.com/Dimpact-Samenwerking/helm-charts/blob/main/charts/podiumd/docs/images/images-{version}.yaml)
