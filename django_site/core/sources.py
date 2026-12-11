"""Registry glue for the web app.

Views and templates need a little more than the raw :mod:`preprint_sources`
registry: a bridge from synchronous Django views into the sources' async API,
and a JSON-friendly description of what each enabled source and search
provider can do so the add-paper UI can render itself instead of hardcoding
arXiv.
"""

from __future__ import annotations

import asyncio
from typing import Dict, Iterator, List, Optional

from preprint_sources import (
    PreprintSource,
    SearchProvider,
    enabled_names,
    enabled_search_providers,
    enabled_sources,
    get_source,
)


def run_sync(coro):
    """Run a source coroutine from a synchronous view.

    Sync views have no running event loop of their own — under WSGI, or in
    the threadpool ASGI hands sync views to — so a fresh loop per call is
    both safe and the simplest thing that works.
    """
    return asyncio.run(coro)


def enabled_source(name: str) -> Optional[PreprintSource]:
    """Look up an *enabled* source by name, or ``None``.

    Unknown and disabled names both return ``None`` so a hand-crafted
    request cannot reach a source the deployment has turned off.
    """
    if not name or name not in enabled_names():
        return None
    return get_source(name)


def describe_sources() -> List[dict]:
    """Enabled sources, described for the add-paper templates and JS."""
    return [
        {
            "name": src.name,
            "label": src.label,
            "supports_add_by_id": src.supports_add_by_id(),
            "id_hint": src.id_hint,
            # Client-side pacing for the per-id add loop.
            "delay_ms": int(src.request_delay_seconds * 1000),
        }
        for src in enabled_sources()
    ]


def resolve_source(name: str, capability: str) -> Optional[PreprintSource]:
    """The source a request should act on, or ``None``.

    A named source is honoured only if it is enabled and actually supports
    *capability* (e.g. ``"supports_add_by_id"``).  With no name — the common
    case while a deployment runs a single source — the first enabled source
    with that capability is used.
    """
    if name:
        src = enabled_source(name)
        if src is None or not getattr(src, capability)():
            return None
        return src
    return next((s for s in enabled_sources() if getattr(s, capability)()), None)


def describe_search_providers() -> List[dict]:
    """Enabled search providers, described for the search tab.

    ``display_label`` names the enabled sources a provider searches when they
    differ from the provider itself, e.g. "Europe PMC (bioRxiv, medRxiv)".
    """
    enabled = set(enabled_names())
    described = []
    for p in enabled_search_providers():
        labels = [get_source(name).label for name in p.sources if name in enabled]
        display = p.label if labels == [p.label] else f"{p.label} ({', '.join(labels)})"
        described.append({"name": p.name, "label": p.label, "display_label": display})
    return described


def resolve_search_provider(name: str) -> Optional[SearchProvider]:
    """The search provider a request should use, or ``None``.

    A named provider is honoured only if it is enabled; with no name, the
    first enabled provider is used.
    """
    providers = enabled_search_providers()
    if name:
        return next((p for p in providers if p.name == name), None)
    return providers[0] if providers else None


def paper_source_context() -> dict:
    """Template context for the add-paper tabs.

    Each list is empty when nothing enabled offers the capability, which is
    how the templates decide whether to render that tab at all.
    """
    sources = describe_sources()
    return {
        "paper_sources": sources,
        "add_sources": [s for s in sources if s["supports_add_by_id"]],
        "search_providers": describe_search_providers(),
    }


# ── Categories ─────────────────────────────────────────────────────────


def _walk(nodes: List[dict]) -> Iterator[dict]:
    """Yield every node of a category tree, parents before children."""
    for node in nodes:
        yield node
        yield from _walk(node.get("children") or [])


def category_trees() -> List[dict]:
    """Per-source category trees for the picker, in registry order.

    Each entry is ``{"name", "label", "tree"}``. The picker renders one
    group per entry, so a single-source deployment gets a flat tree.
    """
    return [
        {"name": src.name, "label": src.label, "tree": src.category_tree()}
        for src in enabled_sources()
    ]


def leaf_codes_by_source() -> Dict[str, set]:
    """Selectable leaf codes per enabled source, for form validation."""
    return {src.name: src.leaf_codes() for src in enabled_sources()}


def code_to_label_by_source() -> Dict[str, Dict[str, str]]:
    """Category code to human label, nested per source."""
    return {
        src.name: {
            node["value"]: src.label_for(node["value"]) for node in _walk(src.category_tree())
        }
        for src in enabled_sources()
    }


def ancestors_by_source() -> Dict[str, Dict[str, frozenset]]:
    """Category code to the codes above it in its tree, nested per source.

    A (general) leaf repeats its parent's code one level down. The first entry
    for a code is kept, so a parent never counts as its own ancestor.
    """

    def walk(nodes, above, out):
        for node in nodes:
            out.setdefault(node["value"], above)
            walk(node.get("children") or [], above | {node["value"]}, out)
        return out

    return {src.name: walk(src.category_tree(), frozenset(), {}) for src in enabled_sources()}


def most_specific_codes(codes: List[str], ancestors: Dict[str, frozenset]) -> List[str]:
    """*codes* minus those implied by a more specific code in the same list.

    A paper's categories hold every subject on its paths, so that a parent's
    (general) leaf matches it. Its tags show only the last subject of each path,
    and those are the codes kept here: OSF stores a paper's subjects as one set
    and returns a path for each subject with nothing below it in the set, so a
    parent filed together with a subject below it has no path of its own.

    Order is kept, and a code not in the tree is kept as is.
    """
    implied = set().union(*(ancestors.get(code, ()) for code in codes))
    return [code for code in codes if code not in implied]


def multiple_sources_enabled() -> bool:
    """Whether more than one source is turned on."""
    return len(enabled_names()) > 1


def enabled_selections(selections: dict) -> dict:
    """The part of a profile's selections the UI shows: enabled sources only.

    The display-side counterpart of :func:`preserve_disabled_selections`.
    Codes for a source the deployment has turned off stay stored, so turning
    it back on restores them, but the profile pages hide them just as the
    picker does. Sources with no codes are dropped too, so a profile whose
    only selections are for disabled sources reads as having none.
    """
    enabled = set(enabled_names())
    return {
        name: list(codes) for name, codes in (selections or {}).items() if name in enabled and codes
    }


def preserve_disabled_selections(previous: dict, selected: dict) -> dict:
    """Carry over selections for sources that are no longer enabled.

    The picker only renders enabled sources, so a profile still tracking a
    source the deployment has turned off would silently lose those codes on
    its next save. They are merged back from the stored value rather than by
    widening form validation, so user input still cannot introduce a source
    that is not enabled.
    """
    enabled = set(enabled_names())
    merged = dict(selected)
    for name, codes in (previous or {}).items():
        if name not in enabled and codes:
            merged.setdefault(name, list(codes))
    return merged


def order_source_names(names) -> List[str]:
    """Source names in registry order, with unregistered ones last.

    Keeps every grouped-by-source list on the site in the same order, and still
    renders a source a profile references after it left the registry.
    """
    wanted = set(names)
    registry = [src.name for src in enabled_sources()]
    known = [n for n in registry if n in wanted]
    return known + sorted(wanted - set(registry))


def category_label(source_name: str, code: str) -> str:
    """Human label for *code* as that source names it, else the bare code."""
    src = enabled_source(source_name)
    return src.label_for(code) if src is not None else code


def source_label(name: str) -> str:
    """Human-facing label for a stored ``Paper.source`` value.

    Falls back to the raw value for sources that have since been removed
    from the registry, so old rows still render something meaningful.
    """
    if name == "user":
        return "User upload"
    try:
        return get_source(name).label
    except KeyError:
        return name or "Unknown"


def source_date_label(name: str) -> str:
    """What a stored ``Paper.source`` value's paper date means, e.g. ``Posted``.

    Falls back to a neutral label for uploads and removed sources.
    """
    try:
        return get_source(name).date_label
    except KeyError:
        return "Dated"
