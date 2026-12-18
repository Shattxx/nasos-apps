# Catalogue d'applications de Xavius NasOS

Ce dépôt publie, pour que chacun puisse les vérifier, les applications que
Xavius NasOS ajoute à son catalogue et les versions exactes des catalogues
tiers livrés avec le système.

*English version below.*

## Contenu

| Dossier / fichier | Rôle |
|---|---|
| `apps/` | Fiches des applications Xavius (format Docker Compose) |
| `app-icons/` | Icônes de ces applications |
| `tools/build-catalog.py` | Vérification (politique de sécurité) et assemblage du catalogue |
| `.github/workflows/catalog.yml` | Vérification, signature et publication du catalogue |
| `upstream.toml` | Catalogues tiers livrés dans l'image : dépôt, licence, version figée, empreinte SHA-256 de l'archive |

Ce dépôt est la **source** des applications Xavius : ce qui est ici est exactement ce
qu'installe le NAS.

## Applications Xavius

| Application | Image Docker (source officielle) | Licence de l'application |
|---|---|---|
| [Claude Code](https://code.claude.com/docs) | `node` (Docker Hub, image officielle) ; Claude Code est installé au premier démarrage par l'installeur d'Anthropic | Conditions d'Anthropic |
| [Hermes Agent](https://github.com/NousResearch/hermes-agent) | `nousresearch/hermes-agent` (Docker Hub) | MIT, Nous Research |
| [Immich](https://github.com/immich-app/immich) | `ghcr.io/immich-app/*` (GitHub), Valkey, PostgreSQL d'Immich | AGPL-3.0, Immich |
| [n8n](https://github.com/n8n-io/n8n) | `n8nio/n8n` (Docker Hub) | Sustainable Use License, n8n |
| [OpenClaw](https://github.com/openclaw/openclaw) | `ghcr.io/openclaw/openclaw` (GitHub) | MIT, OpenClaw Foundation |

Pour chacune, la fiche indique précisément l'image téléchargée (toujours depuis le
dépôt officiel de son éditeur), les ports ouverts, les dossiers du NAS auxquels elle
accède, les limites appliquées et le secret propre à chaque NAS :
`__NASOS_SECRET__` est remplacé à l'installation par une valeur aléatoire générée sur
le NAS, jamais transmise. Avant l'installation, l'administrateur voit et peut modifier
tous ces réglages.

## Sécurité

**Politique des fiches.** Vérifiée ici à chaque modification, puis de nouveau par
chaque NAS, qui reste l'autorité. C'est une liste blanche : toute clé Compose non
prévue est refusée. Aucun conteneur privilégié, aucun accès au réseau, aux processus
ou au socket Docker de l'hôte ni aux autres applications, aucune capacité au-delà de
celles que Docker donne par défaut, aucun dossier hors de `/DATA`, aucun périphérique
hors de l'accélération graphique (`/dev/dri`). Les fiches sont contrôlées telles que
Docker les lira : variables limitées à celles fournies par le NAS, ni clés de fusion
YAML ni étiquettes (`!override`…). Une seule fiche hors politique fait refuser tout le
catalogue.

**Catalogue signé.** À chaque modification de `main`, GitHub Actions vérifie les
fiches et assemble `catalog.json` sans aucun secret. Une seconde tâche, qui n'exécute
aucun code du dépôt, le signe avec une clé Ed25519 dédiée (distincte de celle des
mises à jour du système), conservée uniquement dans les secrets de l'environnement
protégé `catalog`. La release publie `xavius-apps.cat` : la signature (64 octets) du
préfixe `nasos-apps/1` suivi de `catalog.json`, puis `catalog.json`.

**Sur le NAS.** Le catalogue n'est lu qu'après vérification de la signature avec la
clé publique intégrée au système ; sa version doit être plus récente que celle en
service (un ancien catalogue rejoué est refusé). Les icônes sont limitées aux images
(SVG sans script ni ressource externe, PNG, WebP) et servies sans possibilité
d'exécution. En cas d'échec, le NAS garde la copie intégrée à sa version du système.

**Contributions.** Les propositions (*pull requests*) sont vérifiées sans aucun secret ;
seul un commit sur `main`, fusionné par Hiersoft, est signé et publié.

## Catalogues tiers

Les autres applications proviennent de catalogues publics, livrés sans
modification (voir `upstream.toml`) :

- **LinuxServer.io** (prioritaire), GPL-3.0 ;
- **catalogue communautaire**, Apache-2.0, pour les applications absentes
  du premier.

Chaque application garde la licence choisie par ses auteurs. Le NAS
télécharge les images Docker directement chez leurs éditeurs : rien ne
transite par Hiersoft.

## Signaler un problème

Une fiche vous semble accorder trop de droits, ou une image ne vient pas de
sa source officielle ? Ouvrez une *issue* sur ce dépôt ou écrivez à
hiersoft@salade.io.

## Licence

Les fiches et ce document sont publiés sous licence MIT (voir `LICENSE`).
Les icônes et les noms restent la propriété de leurs projets et de leurs marques
respectifs, et ne servent qu'à désigner chaque application. Les icônes d'Immich et de
n8n sont chargées depuis leurs sources d'origine, sans copie dans ce dépôt.

---

# Xavius NasOS app catalog

This repository is the **source** of the Xavius applications of Xavius NasOS, and
publishes the exact versions of the third-party catalogs shipped with the system.

- `apps/`: application definitions (Docker Compose format);
- `app-icons/`: their icons;
- `tools/build-catalog.py`: security policy check and catalog build;
- `.github/workflows/catalog.yml`: check, signing and publication of the catalog;
- `upstream.toml`: third-party catalogs shipped in the image (repository,
  license, pinned version, SHA-256 of the archive).

Xavius applications: Claude Code (official `node` image; Claude Code itself is
installed on first start by Anthropic's installer), Hermes Agent
(`nousresearch/hermes-agent`, MIT), Immich (`ghcr.io/immich-app/*`, AGPL-3.0), n8n
(`n8nio/n8n`, Sustainable Use License) and OpenClaw (`ghcr.io/openclaw/openclaw`,
MIT). Each definition states the image (always from its publisher's official
registry), open ports, the NAS folders it can reach, resource limits and the per-NAS
secret: `__NASOS_SECRET__` is replaced at install time by a random value generated
on the NAS and never sent anywhere.

Security: every definition follows an allowlist policy checked here and again by each
NAS, on the file as Docker will read it (no privileged container, no host network,
processes or Docker socket, no access to other apps, no capability beyond Docker's
defaults, no folder outside `/DATA`, no device other than `/dev/dri`, no YAML merge
keys or tags, only NAS-provided variables). On each change to `main`, GitHub Actions
checks the definitions and builds `catalog.json` without secrets; a separate job that
runs no repository code signs it with a dedicated Ed25519 key kept only in the
protected `catalog` environment; the
release publishes `xavius-apps.cat` (64-byte signature of the `nasos-apps/1` prefix
followed by `catalog.json`, then `catalog.json`). The NAS reads the catalog only
after checking the signature against the public key built into the system, refuses
any version not newer than the one in use, accepts image-only icons served without
any script, and otherwise keeps the copy built into its system version. Pull
requests are checked without any secret; only commits merged into `main` by
Hiersoft are signed and published.

Other applications come from public catalogs shipped unmodified
(LinuxServer.io, GPL-3.0, first; a community catalog, Apache-2.0, for the
rest). Each application keeps its authors' license, and the NAS downloads
images straight from their publishers.

Report a definition that grants too much, or an image that does not come
from its official source: open an issue or write to hiersoft@salade.io.

Definitions and this document: MIT License. Icons and names belong to their
projects and trademark owners and are only used to identify each application;
the Immich and n8n icons are loaded from their original sources, not copied here.
