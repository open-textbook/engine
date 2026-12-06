"""Cross-repository references declared by a site's ``collection.yaml``.

A site that publishes one part of the collection still needs the shared proof
registry and the map of problem classes, which live in another repository. The
site declares where they are:

    external_refs:
      proofs:
        base_url: https://maths.open-textbook.org/proofs/
        manifest: https://maths.open-textbook.org/proofs.yaml
      classes:
        base_url: https://maths.open-textbook.org/numerical-methods/

The local book wins when it is present. The manifest may be an HTTP(S) URL, a
``file:`` URL or a path relative to the site root, so a build can be reproduced
offline.
"""

from __future__ import annotations

import sys
import urllib.error
import urllib.parse
import urllib.request
from functools import lru_cache
from pathlib import Path

from . import book as books
from . import yamlio


def section(name: str) -> dict:
    refs = books.load_collection().get("external_refs") or {}
    value = refs.get(name) if isinstance(refs, dict) else None
    return value if isinstance(value, dict) else {}


def proofs() -> dict:
    return section("proofs")


def classes() -> dict:
    return section("classes")


def _base(raw: object) -> str:
    return str(raw or "").strip()


def proofs_base_url() -> str:
    return _base(proofs().get("base_url")).rstrip("/")


def classes_base_url() -> str:
    return _base(classes().get("base_url")).rstrip("/")


def proofs_manifest() -> str:
    return _base(proofs().get("manifest"))


@lru_cache(maxsize=None)
def _manifest_data(source: str) -> dict:
    parsed = urllib.parse.urlparse(source)
    if parsed.scheme in ("http", "https"):
        try:
            request = urllib.request.Request(
                source,
                headers={
                    # Cloudflare answers 403 to the agent urllib sends by
                    # default, so a manifest behind the CDN looked unreachable
                    # from CI while it answered from a shell.
                    "User-Agent": "open-textbook-engine (+https://open-textbook.org)",
                    "Accept": "application/yaml,text/yaml,*/*",
                },
            )
            with urllib.request.urlopen(request, timeout=20) as response:  # noqa: S310
                return yamlio.load(response.read().decode("utf-8")) or {}
        except (urllib.error.URLError, OSError, ValueError) as error:
            # A manifest that is not deployed yet must not stop a build: the
            # reference still renders as a link to its base URL, without titles.
            print(
                f"warning: {source} is unreachable ({error}); "
                "cross-site references will link by base URL only",
                file=sys.stderr,
            )
            return {}
    if parsed.scheme == "file":
        path = Path(urllib.request.url2pathname(parsed.path))
    else:
        path = Path(source)
        if not path.is_absolute():
            path = books.repo_root() / path
    return yamlio.load_file(path) or {}


def proof_manifest() -> dict:
    source = proofs_manifest()
    return _manifest_data(source) if source else {}
