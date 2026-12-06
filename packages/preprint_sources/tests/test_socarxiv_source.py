"""Tests for SocarxivSource identity, URLs, and taxonomy (no network)."""

from preprint_sources.socarxiv import SocarxivSource
from preprint_sources.taxonomies.socarxiv import (
    SOCARXIV_CATEGORY_TREE,
    SOCARXIV_LEAF_CODES,
)
from preprint_sources.taxonomies.socarxiv import label_for as socarxiv_label_for


def test_identity():
    src = SocarxivSource()
    assert src.name == "socarxiv"
    assert src.label == "SocArXiv"


def test_landing_url_is_versionless():
    assert SocarxivSource().landing_url("h5vp7") == "https://osf.io/preprints/socarxiv/h5vp7"


def test_taxonomy_comes_from_the_socarxiv_module():
    src = SocarxivSource()
    assert src.category_tree() is SOCARXIV_CATEGORY_TREE
    assert src.leaf_codes() is SOCARXIV_LEAF_CODES
    for code in (SOCARXIV_CATEGORY_TREE[0]["value"], "not a code"):
        assert src.label_for(code) == socarxiv_label_for(code)
