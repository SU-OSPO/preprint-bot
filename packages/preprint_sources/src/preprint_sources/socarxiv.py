"""
SocArXiv preprint source.
"""

from __future__ import annotations

from .osf_preprints import OsfPreprintSource
from .taxonomies.socarxiv import (
    SOCARXIV_CATEGORY_TREE,
    SOCARXIV_LEAF_CODES,
    label_for as _socarxiv_label_for,
)


class SocarxivSource(OsfPreprintSource):
    """Fetch new papers via OSF API"""

    _provider = "socarxiv"

    @property
    def name(self) -> str:
        return "socarxiv"

    @property
    def label(self) -> str:
        return "SocArXiv"

    def category_tree(self) -> list:
        return SOCARXIV_CATEGORY_TREE

    def leaf_codes(self) -> set:
        return SOCARXIV_LEAF_CODES

    def label_for(self, code: str) -> str:
        return _socarxiv_label_for(code)
