#!/usr/bin/env python3
"""Construit le catalogue des applications Xavius (dist/catalog.json) depuis apps/ et app-icons/.

Usage : build-catalog.py [--check] [--min-version N]
  --check        vérifie seulement les fiches (pull requests), n'écrit rien ;
  --min-version  version de la dernière publication : la nouvelle est strictement plus grande.

La politique reprend celle de nasd (nasd/src/xcatalog.rs), qui reste l'autorité : un
catalogue hors politique est de toute façon refusé par le NAS, même signé.
"""
import base64
import json
import pathlib
import re
import sys
import time

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
FORMAT = 1
# Politique en liste blanche, sur le fichier interpolé (voir nasd/src/xcatalog.rs).
VARS = {"AppID", "PUID", "PGID", "TZ"}
TOP_KEYS = {"name", "services", "volumes", "networks"}
SERVICE_KEYS = {
    "image", "container_name", "hostname", "restart", "init", "user", "working_dir", "environment", "command", "entrypoint", "ports", "expose", "volumes", "depends_on",
    "healthcheck", "deploy", "mem_limit", "mem_reservation", "cpus", "cpu_shares", "shm_size", "cap_drop", "cap_add", "security_opt", "group_add", "extra_hosts", "devices",
    "labels", "networks", "pids_limit", "tmpfs", "stop_grace_period", "stop_signal", "ulimits", "read_only", "tty", "stdin_open", "pull_policy", "network_mode",
}
CAPS_ALLOWED = {"CHOWN", "DAC_OVERRIDE", "FOWNER", "FSETID", "KILL", "SETGID", "SETUID", "SETPCAP", "NET_BIND_SERVICE", "NET_RAW", "SYS_CHROOT", "MKNOD", "AUDIT_WRITE", "SETFCAP"}
SECURITY_OPTS = {"no-new-privileges:true", "no-new-privileges=true", "no-new-privileges"}
HEALTH_KEYS = {"test", "interval", "timeout", "retries", "start_period", "start_interval", "disable"}
VOLUME_KEYS = {"type", "source", "target", "read_only", "tmpfs"}
RESOURCE_KEYS = {"memory", "cpus", "pids"}
ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,62}$")
ICON_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}\.(svg|png|webp)$")
VAR_RE = re.compile(r"\$(\$|\{([^}]*)\}|([A-Za-z0-9_]*))")


class PolicyError(Exception):
    pass


class StrictLoader(yaml.SafeLoader):
    """Refuse les clés de fusion (<<) et les étiquettes (!override, !reset…)."""


def _no_merge(loader, node):
    raise PolicyError("clé de fusion YAML (<<) interdite")


StrictLoader.add_constructor("tag:yaml.org,2002:merge", _no_merge)
StrictLoader.add_constructor(None, lambda loader, node: (_ for _ in ()).throw(PolicyError(f"étiquette YAML {node.tag} interdite")))


def interpolate(s, app_id):
    def sub(m):
        if m.group(1) == "$":
            return "$"
        inner = m.group(2) if m.group(2) is not None else m.group(3)
        if m.group(2) is not None and ":-" in inner:
            name, default = inner.split(":-", 1)
            if name == "WEBUI_PORT" and default.isdigit() and len(default) <= 5:
                return default
        elif inner in VARS:
            return {"AppID": app_id, "PUID": "1000", "PGID": "100"}.get(inner, "UTC")
        raise PolicyError(f"variable « {m.group(0)} » interdite")
    if "${" in s and s.count("${") != len(re.findall(r"\$\{[^}]*\}", s)):
        raise PolicyError("interpolation non fermée")
    return VAR_RE.sub(sub, s)


def resolve(v, app_id):
    if isinstance(v, str):
        return interpolate(v, app_id)
    if isinstance(v, list):
        return [resolve(x, app_id) for x in v]
    if isinstance(v, dict):
        out = {}
        for k, x in v.items():
            k = resolve(k, app_id) if isinstance(k, str) else k
            if k == "<<":
                raise PolicyError("clé de fusion YAML (<<) interdite")
            out[k] = resolve(x, app_id)
        return out
    return v


def sval(v):
    if isinstance(v, bool):
        return str(v).lower()
    return "" if v is None or isinstance(v, (dict, list)) else str(v)


def keys_in(v, allowed):
    if v is None:
        return
    if not isinstance(v, dict):
        raise PolicyError("bloc invalide")
    for k in v:
        if k not in allowed and not str(k).startswith("x-"):
            raise PolicyError(f"« {k} » interdit")


def seq(v):
    if v is None:
        return []
    if not isinstance(v, list):
        raise PolicyError("liste attendue")
    return v


def data_path_ok(p):
    if not p.startswith("/DATA/") or "\\" in p:
        return False
    rest = p[len("/DATA/"):].rstrip("/")
    return bool(rest) and all(c not in ("", ".", "..") for c in rest.split("/"))


def device_ok(p):
    return p == "/dev/dri" or bool(re.fullmatch(r"/dev/dri/(renderD|card)[0-9]+", p))


def volume_ok(v, volumes):
    if isinstance(v, dict):
        keys_in(v, VOLUME_KEYS)
        src, kind = sval(v.get("source")), v.get("type")
        if (kind == "bind" and data_path_ok(src)) or (kind == "volume" and (src == "" or src in volumes)) or (kind == "tmpfs" and src == ""):
            return
        raise PolicyError(f"montage {src} interdit")
    if isinstance(v, str):
        parts = v.split(":")
        if len(parts) == 1 and parts[0].startswith("/"):
            return
        if 2 <= len(parts) <= 3 and parts[1].startswith("/") and all(o in ("ro", "rw") for o in parts[2:]):
            src = parts[0]
            if (data_path_ok(src) if src.startswith("/") else src in volumes):
                return
        raise PolicyError(f"montage {v} interdit")
    raise PolicyError("montage invalide")


def service_ok(svc, volumes, networks):
    keys_in(svc, SERVICE_KEYS)
    if not sval(svc.get("image")):
        raise PolicyError("image absente")
    if "network_mode" in svc and sval(svc["network_mode"]) != "bridge":
        raise PolicyError("network_mode interdit")
    env = svc.get("environment")
    if isinstance(env, dict):
        if any(x is None or isinstance(x, (dict, list)) for x in env.values()):
            raise PolicyError("variable d'environnement sans valeur")
    elif isinstance(env, list):
        if any("=" not in sval(x) for x in env):
            raise PolicyError("variable d'environnement sans valeur")
    elif env is not None:
        raise PolicyError("environment invalide")
    for c in seq(svc.get("cap_add")):
        c = sval(c).upper().removeprefix("CAP_")
        if c not in CAPS_ALLOWED:
            raise PolicyError(f"capacité {c} interdite")
    for o in seq(svc.get("security_opt")):
        if sval(o) not in SECURITY_OPTS:
            raise PolicyError(f"security_opt {o} interdit")
    hosts = svc.get("extra_hosts")
    if hosts is not None:
        items = [sval(h) for h in hosts] if isinstance(hosts, list) else [f"{k}:{sval(x)}" for k, x in hosts.items()] if isinstance(hosts, dict) else ["?"]
        if any(h != "host.docker.internal:host-gateway" for h in items):
            raise PolicyError("extra_hosts interdit")
    for d in seq(svc.get("devices")):
        parts = d.split(":") if isinstance(d, str) else []
        if not parts or len(parts) > 3 or not device_ok(parts[0]) or (len(parts) > 1 and not device_ok(parts[1])):
            raise PolicyError(f"périphérique {d} interdit")
    if "healthcheck" in svc:
        keys_in(svc["healthcheck"], HEALTH_KEYS)
    if "deploy" in svc:
        # Docker Compose refuse pids_limit avec deploy.resources.limits (même sans pids) :
        # la limite de processus va dans deploy.resources.limits.pids.
        if "pids_limit" in svc and ((svc["deploy"] or {}).get("resources") or {}).get("limits") is not None:
            raise PolicyError("pids_limit avec deploy.resources.limits : utiliser deploy.resources.limits.pids")
        keys_in(svc["deploy"], {"resources"})
        res = (svc["deploy"] or {}).get("resources")
        keys_in(res, {"limits", "reservations"})
        for k in ("limits", "reservations"):
            keys_in((res or {}).get(k), RESOURCE_KEYS)
    nets = svc.get("networks")
    if isinstance(nets, list):
        for n in nets:
            if n not in networks:
                raise PolicyError(f"réseau {n} non déclaré")
    elif isinstance(nets, dict):
        for n, x in nets.items():
            if n not in networks:
                raise PolicyError(f"réseau {n} non déclaré")
            keys_in(x, {"aliases"})
    elif nets is not None:
        raise PolicyError("networks invalide")
    for v in seq(svc.get("volumes")):
        volume_ok(v, volumes)


def policy(text, app_id):
    try:
        doc = resolve(yaml.load(text, Loader=StrictLoader), app_id)
        keys_in(doc, TOP_KEYS)
        if doc.get("name") != app_id:
            raise PolicyError("nom de projet différent du nom du fichier")
        volumes = set()
        for k, x in (doc.get("volumes") or {}).items():
            if x not in (None, {}):
                raise PolicyError(f"volume {k} : options interdites")
            volumes.add(k)
        networks = {"default"}
        for k, x in (doc.get("networks") or {}).items():
            if not (x is None or (isinstance(x, dict) and all(a == "driver" and b == "bridge" for a, b in x.items()))):
                raise PolicyError(f"réseau {k} : options interdites")
            networks.add(k)
        services = doc.get("services") or {}
        if not services:
            raise PolicyError("aucun service")
        for name, svc in services.items():
            try:
                service_ok(svc, volumes, networks)
            except PolicyError as exc:
                raise PolicyError(f"service {name} : {exc}") from None
        return [], doc
    except (PolicyError, yaml.YAMLError) as exc:
        return [str(exc)], None


SVG_DENIED = ["<script", "javascript:", "vbscript:", "data:text", "<foreignobject", "<iframe", "<embed", "<object",
              "<!entity", "<!doctype", "@import", "<animate", "<set", "<handler", "<listener", "<?xml-stylesheet", "\\"]
# Liens admis : interne (#id) ou image matricielle intégrée (pas de SVG imbriqué).
LOCAL_REFS = ("#", "data:image/png;base64,", "data:image/jpeg;base64,", "data:image/webp;base64,")
MIME = {"svg": "image/svg+xml", "png": "image/png", "webp": "image/webp"}


def safe_svg(data):
    # Préfixes d'espace de noms retirés des éléments (<x:script> → <script>).
    s = re.sub(r"<(/?)[^\s>/]*:", r"<\1", data.decode("utf-8").lower())
    body = s.lstrip().lstrip("\ufeff")
    if body.startswith("<?xml"):
        body = body.split("?>", 1)[1].lstrip() if "?>" in body else ""
    if not body.startswith("<svg"):
        return "pas un SVG"
    for bad in SVG_DENIED:
        if bad in s:
            return f"contenu interdit ({bad})"
    if re.search(r"\son[a-z]+\s*=", s):
        return "attribut d'événement"
    for m in re.finditer(r"(href|src)\s*=\s*[\"']?([^\"'\s>]*)", s):
        if not m.group(2).startswith(LOCAL_REFS):
            return f"{m.group(1)} externe"
    for m in re.finditer(r"url\(\s*[\"']?([^\"')]*)", s):
        if not m.group(1).startswith("#"):
            return "url() externe"
    return None


def main():
    check = "--check" in sys.argv
    min_version = 0
    if "--min-version" in sys.argv:
        min_version = int(sys.argv[sys.argv.index("--min-version") + 1] or 0)
    errors, apps, icons = [], [], {}
    for f in sorted((ROOT / "apps").glob("*.yml")):
        app_id = f.stem
        text = f.read_text(encoding="utf-8").replace("\r\n", "\n")
        if not ID_RE.match(app_id):
            errors.append(f"{f.name} : nom de fichier invalide")
            continue
        errs, doc = policy(text, app_id)
        if errs:
            errors += [f"{f.name} : {m}" for m in errs]
            continue
        meta = doc.get("x-nasos") or {}
        apps.append({"id": app_id, "compose": text, "featured": bool(meta.get("featured", False)),
                     "min_nasd": str(meta.get("min_nasd", ""))})
    for f in sorted((ROOT / "app-icons").iterdir()):
        if not ICON_RE.match(f.name):
            errors.append(f"icône {f.name} : nom invalide")
            continue
        data = f.read_bytes()
        ext = f.suffix[1:]
        if not data or len(data) > 256 * 1024:
            errors.append(f"icône {f.name} : taille invalide")
        elif ext == "svg" and (why := safe_svg(data)):
            errors.append(f"icône {f.name} : {why}")
        elif ext == "png" and not data.startswith(b"\x89PNG\r\n\x1a\n"):
            errors.append(f"icône {f.name} : PNG invalide")
        icons[f.name] = {"mime": MIME[ext], "data": base64.b64encode(data).decode()}
    if not apps:
        errors.append("aucune application")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        sys.exit(1)
    print(f"{len(apps)} applications, {len(icons)} icônes : conformes")
    if check:
        return
    # Heure de l'assemblage (pas celle du commit, qu'on peut dater dans le futur),
    # toujours au-dessus de la dernière version publiée.
    version = max(int(time.time()), min_version + 1)
    out = ROOT / "dist"
    out.mkdir(exist_ok=True)
    catalog = {"format": FORMAT, "version": version, "apps": apps, "icons": icons}
    (out / "catalog.json").write_bytes(json.dumps(catalog, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode())
    (out / "version").write_text(f"{version}\n")
    print(f"version {version}")


if __name__ == "__main__":
    main()
