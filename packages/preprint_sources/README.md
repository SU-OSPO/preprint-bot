# preprint-sources

Light, shared package of **preprint-server source adapters** for Preprint Bot.

Each supported server implements the `PreprintSource` interface: fetching new
papers, its category taxonomy, and source-aware landing/PDF URLs. Title/author
search is a separate `SearchProvider` interface, because one search service can
cover several servers (e.g. OSF's index spans every server OSF hosts). The package
is deliberately dependency-lean so that **both** the heavy pipeline package
(`preprint_bot`) and the lean Django web app can depend on it without either
pulling in the other's dependencies.

## Layout

```
src/preprint_sources/
  base.py            # PaperEntry, PreprintSource (the interface)
  search.py          # SearchProvider (the search interface)
  arxiv.py           # ArxivSource, ArxivSearchProvider
  rxiv.py            # RxivSource, shared by bioRxiv and medRxiv
  biorxiv.py         # BiorxivSource
  medrxiv.py         # MedrxivSource
  osf_preprints.py   # OsfPreprintSource, shared by OSF-hosted servers
  socarxiv.py        # SocarxivSource
  europepmc.py       # EuropePmcSearchProvider (bioRxiv and medRxiv)
  demo.py            # DemoSource (development only; see below)
  taxonomies/        # per-source category trees (arxiv.py, biorxiv.py, medrxiv.py, socarxiv.py)
  registry.py        # name -> class, enabled_sources(), enabled_search_providers()
  settings.py        # USER_AGENT (env-overridable)
```

## Usage

```python
from preprint_sources import get_source, enabled_sources, enabled_search_providers

src = get_source("arxiv")
src.name            # "arxiv"
src.label           # "arXiv"
src.date_label      # "Announced" (what a paper's date means; default "Posted")
src.landing_url("2401.12345")   # https://arxiv.org/abs/2401.12345
src.category_tree()             # nested tree for the picker UI
papers = await src.fetch_latest(["cs.AI", "cs.LG"])

# Which sources are on:
#   PREPRINT_ENABLED_SOURCES="arxiv,biorxiv"
for source in enabled_sources():
    ...

# Search providers covering at least one enabled source; each result's
# ``source`` names the server it belongs to.
for provider in enabled_search_providers():
    results = await provider.search(title="attention", author="Vaswani")
```

## Adding a source

1. Implement `PreprintSource` in a new module (e.g., `biorxiv.py`).
2. Register it in `registry.py` `_CLASSES`.
3. Generate a migration from `django_site/`:
   ```bash
   python manage.py makemigrations core
   ```
   Registering a source adds a choice to `Paper.source`, so Django needs a
   choices-only `AlterField` (see `0016_alter_paper_source`). It changes no
   SQL, but without it `makemigrations --check` fails and the next unrelated
   migration picks up the change. Until
   [#173](https://github.com/SU-OSPO/preprint-bot/issues/173) is fixed, the
   generated file also contains an unrelated `sent_in_email` `AlterField`;
   delete that operation before committing.
4. Add its name to `PREPRINT_ENABLED_SOURCES` for both the web app and the
   pipeline, and reinstall this package into both environments (see the root
   README's "Enabling Preprint Sources").

## Adding a search provider

1. Implement `SearchProvider` (in `search.py`) in the module of the service it
   queries. `sources` lists the source names its results can carry, and every
   `PaperEntry` it returns sets `source` to one of them.
2. Register it in `registry.py` `_SEARCH_CLASSES`.

A provider needs no setting of its own: it is enabled whenever at least one of
its `sources` is enabled. Callers pass the enabled ones as `search(sources=...)`
so a provider can leave the rest out of its query, and still drop results from
disabled sources.
Results can only be added to a profile through a source that supports
add-by-id.

## The `demo` source (development only)

`demo.py` is a stand-in second server for exercising multi-source behaviour
before a real one exists — the category picker's per-source tabs, per-source
validation, grouped paper badges, and the add-paper tabs hiding a capability a
source lacks (`demo` has no add-by-id, and no search provider covers it).

It is registered **only** when named in `PREPRINT_ENABLED_SOURCES`, so by
default it is absent from `all_source_names()`, `Paper.SOURCE_CHOICES`, the
admin, and the picker — not merely disabled. `fetch_latest` returns nothing, so
enabling it cannot put fabricated papers in the database.

```bash
# Two-source UI, from django_site/
PREPRINT_ENABLED_SOURCES=arxiv,demo python manage.py runserver
```

Then open a profile's edit page: the picker shows an **arXiv** tab, a **Demo
Server** tab, and the source-add control. Note that `demo` adds a value to
`Paper.source`'s `choices`, so `makemigrations` will report an unapplied model
change while it is on; that is cosmetic (choices carry no SQL) and goes away
when you unset the variable. Do not commit a migration generated in this mode.

## Development

From `packages/preprint_sources/`:

```bash
pip install -e ".[test]"
pytest
```
