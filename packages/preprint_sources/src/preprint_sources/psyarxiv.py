"""
PsyArXiv preprint source.
"""

from __future__ import annotations

from .osf_preprints import OsfPreprintSource
from .taxonomies.psyarxiv import (
    PSYARXIV_CATEGORY_TREE,
    PSYARXIV_LEAF_CODES,
    label_for as _psyarxiv_label_for,
)


class PsyarxivSource(OsfPreprintSource):
    """Fetch new papers via OSF API"""

    _provider = "psyarxiv"

    @property
    def name(self) -> str:
        return "psyarxiv"

    @property
    def label(self) -> str:
        return "PsyArXiv"

    def category_tree(self) -> list:
        return PSYARXIV_CATEGORY_TREE

    def leaf_codes(self) -> set:
        return PSYARXIV_LEAF_CODES

    def label_for(self, code: str) -> str:
        return _psyarxiv_label_for(code)
