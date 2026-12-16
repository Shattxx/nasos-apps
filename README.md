# Catalogue d'applications de Xavius NasOS

Ce dépôt publie, pour que chacun puisse les vérifier, les applications que
Xavius NasOS ajoute à son catalogue et les versions exactes des catalogues
tiers livrés avec le système.

*English version below.*

## Contenu

| Dossier / fichier | Rôle |
|---|---|
| `apps/` | Fiches des applications intégrées à Xavius NasOS (format Docker Compose) |
| `app-icons/` | Icônes de ces applications |
| `upstream.toml` | Catalogues tiers livrés dans l'image : dépôt, licence, version figée, empreinte SHA-256 de l'archive |

Ces fichiers sont copiés tels quels depuis le code de Xavius NasOS à chaque
version : ce qui est ici est exactement ce qu'installe le NAS.

## Applications intégrées

| Application | Image Docker (source officielle) | Licence de l'application |
|---|---|---|
| [Hermes Agent](https://github.com/NousResearch/hermes-agent) | `nousresearch/hermes-agent` (Docker Hub) | MIT, Nous Research |
| [OpenClaw](https://github.com/openclaw/openclaw) | `ghcr.io/openclaw/openclaw` (GitHub) | MIT, OpenClaw Foundation |

Pour chacune, la fiche indique précisément :

- l'image téléchargée, toujours depuis le dépôt officiel de son éditeur ;
- les ports ouverts et les dossiers du NAS auxquels elle accède (uniquement
  son propre dossier `/DATA/AppData/<application>`) ;
- les limites appliquées (mémoire, droits retirés) ;
- le secret propre à chaque NAS : `__NASOS_SECRET__` est remplacé à
  l'installation par une valeur aléatoire générée sur le NAS, jamais transmise.

Aucune application n'est lancée en mode privilégié ni n'a accès au socket
Docker ou au système du NAS. Avant l'installation, l'administrateur voit et
peut modifier tous ces réglages.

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
Les icônes restent la propriété de leurs projets respectifs, sous licence MIT,
et ne servent qu'à désigner chaque application.

---

# Xavius NasOS app catalog

This repository publishes, so anyone can check them, the applications that
Xavius NasOS adds to its catalog and the exact versions of the third-party
catalogs shipped with the system.

- `apps/`: definitions of the built-in applications (Docker Compose format);
- `app-icons/`: their icons;
- `upstream.toml`: third-party catalogs shipped in the image (repository,
  license, pinned version, SHA-256 of the archive).

These files are copied unchanged from the Xavius NasOS source at each
release: what is here is exactly what the NAS installs.

Built-in applications: [Hermes Agent](https://github.com/NousResearch/hermes-agent)
(`nousresearch/hermes-agent`, MIT) and [OpenClaw](https://github.com/openclaw/openclaw)
(`ghcr.io/openclaw/openclaw`, MIT). Each definition states the image (always
from its publisher's official registry), open ports, the NAS folders it can
reach (only its own `/DATA/AppData/<app>`), resource limits, and the per-NAS
secret: `__NASOS_SECRET__` is replaced at install time by a random value
generated on the NAS and never sent anywhere. No application runs privileged
or gets the Docker socket. The administrator sees and can change every
setting before installing.

Other applications come from public catalogs shipped unmodified
(LinuxServer.io, GPL-3.0, first; a community catalog, Apache-2.0, for the
rest). Each application keeps its authors' license, and the NAS downloads
images straight from their publishers.

Report a definition that grants too much, or an image that does not come
from its official source: open an issue or write to hiersoft@salade.io.

Definitions and this document: MIT License. Icons belong to their projects
(MIT) and are only used to identify each application.
