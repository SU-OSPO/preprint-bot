const SCRIPT_PREFIX = (window.PAPER_MANAGER && window.PAPER_MANAGER.scriptPrefix) || '';
const LOGIN_URL = (window.PAPER_MANAGER && window.PAPER_MANAGER.loginUrl) || '';
const SESSION_EXPIRED = 'Your session has expired. Please log in again.';

/* Parse a JSON response. An expired login is redirected to the login page,
   and an error page is HTML, so report those instead of a JSON parse error. */
function readJson(r) {
  if (LOGIN_URL && r.redirected
      && new URL(r.url).pathname === new URL(LOGIN_URL, location.href).pathname) {
    return Promise.reject(new Error(SESSION_EXPIRED));
  }
  if (!(r.headers.get('Content-Type') || '').includes('application/json')) {
    return Promise.reject(new Error('Request failed (HTTP ' + r.status + ').'));
  }
  return r.json();
}

function errorText(err) {
  return (err && err.message) || String(err);
}
/* ── Tab switching ──────────────────────────────────── */
document.querySelectorAll('.tab-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    const tabs = btn.closest('.paper-tabs');
    tabs.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    tabs.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById(btn.dataset.tab).classList.add('active');
  });
});

/* ── Source search ───────────────────────────────────── */
const PER_PAGE = (window.PAPER_MANAGER && window.PAPER_MANAGER.perPage) || 10;
const SOURCES = (window.PAPER_MANAGER && window.PAPER_MANAGER.sources) || {};

/* Each source publishes its own request spacing; default to no delay. */
function sourceDelayMs(name) {
  const s = SOURCES[name];
  return s && s.delayMs ? s.delayMs : 0;
}

function sourceLabel(name) {
  const s = SOURCES[name];
  return (s && s.label) || name || 'source';
}

/* Whether a source accepts add-by-ID posts. */
function sourceCanAdd(name) {
  const s = SOURCES[name];
  return s ? !!s.canAdd : true;
}

/* Selected search provider in a panel, or '' to let the server pick the only one. */
function panelProvider(panel) {
  const el = panel && panel.querySelector('.search-provider');
  return el ? el.value : '';
}

/* A provider can cover several sources, so results are keyed by source and id. */
function resultKey(r) {
  return r.source + ':' + r.source_id;
}

function splitResultKey(key) {
  const i = key.indexOf(':');
  return { source: key.slice(0, i), id: key.slice(i + 1) };
}

/* New results that can still be added: their source accepts add-by-ID. */
function addableCount(box) {
  const addedIds = box._addedIds || new Set();
  return (box._newResults || [])
    .filter(r => sourceCanAdd(r.source) && !addedIds.has(resultKey(r))).length;
}

document.querySelectorAll('.search-btn').forEach(btn => {
  btn.addEventListener('click', () => doSearch(btn));
});

/* Multi-source deployments: the ID examples belong to the chosen source. */
document.querySelectorAll('select.add-source').forEach(sel => {
  sel.addEventListener('change', () => {
    const form = sel.closest('form');
    const textarea = form && form.querySelector('textarea[name="source_ids"]');
    const opt = sel.options[sel.selectedIndex];
    if (textarea && opt) textarea.placeholder = opt.dataset.hint || '';
  });
});

document.querySelectorAll('.search-title, .search-author').forEach(input => {
  input.addEventListener('keydown', e => {
    if (e.key === 'Enter') {
      e.preventDefault();
      doSearch(input.closest('.tab-panel').querySelector('.search-btn'));
    }
  });
});

function doSearch(btn) {
  if (btn.disabled) return;
  const panel   = btn.closest('.tab-panel');
  const title   = panel.querySelector('.search-title').value.trim();
  const author  = panel.querySelector('.search-author').value.trim();
  const spinner = panel.querySelector('.search-spinner');
  const box     = panel.querySelector('.search-results');

  if (!title && !author) { box.innerHTML = '<p class="text-dim">Enter a title or author.</p>'; return; }

  spinner.style.display = '';
  box.innerHTML = '';
  btn.disabled = true;

  const url = btn.dataset.url
    + '?title=' + encodeURIComponent(title)
    + '&author=' + encodeURIComponent(author)
    + '&provider=' + encodeURIComponent(panelProvider(panel));

  fetch(url, { headers: { 'X-Requested-With': 'XMLHttpRequest' } })
    .then(r => {
      if (!r.ok && r.status === 429) {
        return readJson(r).then(d => { throw new Error(d.error || 'Rate limited. Please wait and try again.'); });
      }
      if (!r.ok) {
        return readJson(r).then(d => { throw new Error(d.error || 'Search failed.'); });
      }
      return readJson(r);
    })
    .then(data => {
      spinner.style.display = 'none';
      btn.disabled = false;

      if (data.error) {
        box.innerHTML = '<p style="color:var(--danger);">' + esc(data.error) + '</p>';
        return;
      }
      if (!data.results || data.results.length === 0) {
        box.innerHTML = '<p class="text-dim">No papers found.</p>';
        return;
      }

      /* split into new and already-added */
      const newResults = data.results.filter(r => !r.already_added);
      const addedResults = data.results.filter(r => r.already_added);

      /* store results on the box element for pagination */
      box._newResults = newResults;
      box._addedResults = addedResults;
      box._page = 1;
      box._selectedIds = new Set();  /* persistent selection across pages */
      box._addedIds = new Set();  /* papers added during this session */
      box._multiSource = new Set(data.results.map(r => r.source)).size > 1;
      const addForm = btn.closest('.paper-tabs').querySelector('[action*="add-by-id"]');
      box._addUrl = addForm && newResults.some(r => sourceCanAdd(r.source)) ? addForm.action : '';

      renderSearchResults(box);
    })
    .catch(err => {
      spinner.style.display = 'none';
      btn.disabled = false;
      box.innerHTML = '<p style="color:var(--danger);">' + esc(errorText(err)) + '</p>';
    });
}

function renderSearchResults(box) {
  const newResults = box._newResults;
  const addedResults = box._addedResults;
  const page = box._page;
  const addUrl = box._addUrl;
  const totalNew = newResults.length;
  const totalPages = Math.max(1, Math.ceil(totalNew / PER_PAGE));
  const start = (page - 1) * PER_PAGE;
  const pageResults = newResults.slice(start, start + PER_PAGE);

  let html = '';

  /* header with counts */
  html += '<div class="flex-between mb-1">'
    + '<span class="text-sm text-dim">'
    + totalNew + ' new result' + (totalNew !== 1 ? 's' : '');
  if (addedResults.length > 0) {
    html += ' &middot; ' + addedResults.length + ' already in profile';
  }
  html += '<span class="sel-count"></span>';
  html += '</span>';
  /* Selection controls only when results can be added (see the add button below) */
  if (addUrl) {
    html += '<div style="display:flex;gap:.4rem;">'
      + '<button type="button" class="btn btn-sm" onclick="togglePageCb(this,true)">Select Page</button>'
      + '<button type="button" class="btn btn-sm" onclick="toggleAllCb(this,true)" data-action="select-all">Select All ('
      + addableCount(box) + ')</button>'
      + '<button type="button" class="btn btn-sm" onclick="toggleAllCb(this,false)">Deselect All</button>'
      + '</div>';
  }
  html += '</div>';

  /* main results form */
  const profileId = box.closest('.paper-tabs').dataset.profile;
  html += '<form method="post" action="' + esc(addUrl) + '" class="add-by-id-form"'
    + ' data-profile="' + profileId + '">'
    + '<input type="hidden" name="csrfmiddlewaretoken" value="' + getCSRF() + '">'
    + '<input type="hidden" name="source_ids" class="bulk-ids-field">'
    + '<div class="search-results-scroll">';

  if (pageResults.length === 0) {
    html += '<p class="text-dim">No new papers found.</p>';
  }
  const selectedIds = box._selectedIds || new Set();
  const addedIds = box._addedIds || new Set();
  pageResults.forEach(r => {
    const key = resultKey(r);
    html += renderPaperRow(r, false, selectedIds.has(key), addedIds.has(key), box._multiSource);
  });

  html += '</div>';  /* close .search-results-scroll */

  /* pagination */
  if (totalPages > 1) {
    html += '<div style="margin-top:.5rem; display:flex; gap:.3rem; align-items:center; flex-wrap:wrap;">'
      + '<span class="text-sm text-dim">Page ' + page + ' of ' + totalPages + '</span>';
    if (page > 1) {
      html += ' <button type="button" class="btn btn-sm" onclick="searchPage(this,' + (page - 1) + ')">&laquo; Prev</button>';
    }
    if (page < totalPages) {
      html += ' <button type="button" class="btn btn-sm" onclick="searchPage(this,' + (page + 1) + ')">Next &raquo;</button>';
    }
    html += '</div>';
  }

  /* A provider can return papers from sources without add-by-ID; with
     none addable there is nowhere to post the selection, so offer no add button. */
  if (addUrl) {
    html += '<button type="submit" class="btn btn-sm btn-primary" style="margin-top:.75rem;"'
      + ' onclick="return collectBulk(this);">Add Selected to Profile</button>';
  }
  html += '<div class="add-progress" style="display:none; margin-top:.5rem;"></div></form>';

  /* already-added papers in collapsible section */
  if (addedResults.length > 0) {
    html += '<details style="margin-top:.75rem;">'
      + '<summary class="text-sm text-dim" style="cursor:pointer;">'
      + addedResults.length + ' paper' + (addedResults.length !== 1 ? 's' : '') + ' already in profile'
      + '</summary><div class="search-results-scroll" style="margin-top:.25rem; opacity:0.7;">';
    addedResults.forEach(r => {
      html += renderPaperRow(r, true, false, false, box._multiSource);
    });
    html += '</div></details>';
  }

  box.innerHTML = html;

  /* wire up checkbox change events to sync with persistent selection */
  box.querySelectorAll('.paper-cb:not([disabled])').forEach(cb => {
    cb.addEventListener('change', () => {
      if (cb.checked) {
        box._selectedIds.add(cb.value);
      } else {
        box._selectedIds.delete(cb.value);
      }
      updateSelectionCount(box);
    });
  });
  updateSelectionCount(box);  /* populate count from persistent selection */
}

function updateSelectionCount(box) {
  const count = box._selectedIds ? box._selectedIds.size : 0;
  /* update the counter in the header */
  const countSpan = box.querySelector('.sel-count');
  if (countSpan) {
    countSpan.innerHTML = count > 0 ? ' &middot; <strong>' + count + ' selected</strong>' : '';
  }
  /* update the submit button text */
  const btn = box.querySelector('button[type="submit"]');
  if (btn) {
    btn.textContent = 'Add Selected' + (count > 0 ? ' (' + count + ')' : '') + ' to Profile';
  }
  /* update the "Select All" button count */
  const selectAllBtn = box.querySelector('[data-action="select-all"]');
  if (selectAllBtn) {
    selectAllBtn.textContent = 'Select All (' + addableCount(box) + ')';
  }
}

function renderPaperRow(r, isAdded, isSelected, isDisabled, showSource) {
  let html = '<div style="padding:.5rem 0; border-bottom:1px solid var(--border);'
    + ' display:flex; gap:.6rem; align-items:flex-start;">';
  if (!isAdded && sourceCanAdd(r.source)) {
    html += '<input type="checkbox" class="paper-cb" value="' + esc(resultKey(r)) + '"'
      + (isSelected || isDisabled ? ' checked' : '')
      + (isDisabled ? ' disabled' : '')
      + ' style="margin-top:.35rem;">';
  }
  html += '<div style="flex:1;">'
    + '<a href="' + esc(r.landing_url || '#')
    + '" target="_blank" rel="noopener noreferrer" style="font-weight:600;">' + esc(r.title) + '</a>'
    + '<div class="text-sm text-dim" style="margin-top:.15rem;">' + esc(r.authors) + '</div>'
    + '<div class="text-sm text-dim">Published ' + esc(r.published)
    + ' &middot; ' + (showSource ? esc(r.source_label || sourceLabel(r.source)) + ': ' : '')
    + esc(r.source_id) + '</div>'
    + '</div></div>';
  return html;
}

function searchPage(btn, page) {
  const box = btn.closest('.search-results');
  box._page = page;
  renderSearchResults(box);
  box.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

/* ── AJAX add by ID ────────────────────────────────── */

/* Intercept "Add by ID" form submissions */
document.addEventListener('submit', e => {
  const form = e.target.closest('.add-by-id-form');
  if (!form) return;
  e.preventDefault();

  /* collect {source, id} items: from persistent selection set (search) or textarea (Tab 2) */
  const textarea = form.querySelector('textarea[name="source_ids"]');
  let items;
  if (textarea) {
    /* Tab 2: parse IDs from the textarea; they all belong to the chosen source */
    const sourceEl = form.querySelector('[name="source"]');
    const source = sourceEl ? sourceEl.value : '';
    items = textarea.value.split(/[,\n]+/).map(s => s.trim()).filter(Boolean)
                    .map(id => ({ source, id }));
    if (items.length === 0) {
      alert('Enter at least one ' + sourceLabel(source) + ' ID.');
      return;
    }
  } else {
    /* search results: use the persistent selection set */
    const box = form.closest('.search-results');
    const selectedIds = box ? box._selectedIds : null;
    let keys;
    if (selectedIds && selectedIds.size > 0) {
      keys = Array.from(selectedIds);
    } else {
      keys = Array.from(form.querySelectorAll('.paper-cb:checked:not([disabled])'))
                  .map(cb => cb.value);
    }
    items = keys.map(splitResultKey);
    if (items.length === 0) {
      alert('Select at least one paper.');
      return;
    }
  }

  const addUrl = form.action;
  const profileId = form.dataset.profile;
  const progressEl = form.querySelector('.add-progress');
  const submitBtn = form.querySelector('button[type="submit"]');

  addPapersById(items, addUrl, profileId, progressEl, submitBtn, form);
});

async function addPapersById(items, addUrl, profileId, progressEl, submitBtn, form) {
  const total = items.length;
  let successCount = 0;
  let errors = new Set();
  let expired = false;

  /* get persistent state refs for search-tab checkbox updates */
  const textarea = form.querySelector('textarea[name="source_ids"]');
  const box = !textarea ? form.closest('.search-results') : null;
  const selectedIds = box ? box._selectedIds : null;
  const addedIds = box ? box._addedIds : null;

  /* disable submit button */
  if (submitBtn) submitBtn.disabled = true;

  /* show progress */
  progressEl.style.display = '';
  progressEl.innerHTML =
    '<div class="text-sm" style="margin-bottom:.25rem;">'
    + '<span class="add-progress-text">Starting...</span></div>'
    + '<div style="background:var(--border); border-radius:4px; height:6px; overflow:hidden;">'
    + '<div class="add-progress-fill" style="background:var(--accent); height:100%; width:0%; '
    + 'transition:width .3s ease;"></div></div>'
    + '<div class="add-progress-log text-sm text-dim" style="margin-top:.25rem; max-height:8rem; overflow-y:auto;"></div>';

  const textEl = progressEl.querySelector('.add-progress-text');
  const fillEl = progressEl.querySelector('.add-progress-fill');
  const logEl  = progressEl.querySelector('.add-progress-log');

  for (let i = 0; i < total; i++) {
    const { source, id: aid } = items[i];
    const key = source + ':' + aid;
    textEl.textContent = 'Adding ' + (i + 1) + ' of ' + total + ': ' + aid + '...';

    try {
      const r = await fetch(addUrl, {
        method: 'POST',
        headers: {
          'X-Requested-With': 'XMLHttpRequest',
          'X-CSRFToken': getCSRF(),
          'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: 'source_ids=' + encodeURIComponent(aid)
              + '&source=' + encodeURIComponent(source),
      });
      const data = await readJson(r);
      if (data.ok && data.paper) {
        successCount++;
        addPaperToList(profileId, data.paper);
        logEl.innerHTML += '<div style="color:var(--success);">&#10003; ' + esc(data.paper.title || aid) + '</div>';
        logEl.scrollTop = logEl.scrollHeight;  /* auto-scroll to latest */
        /* immediately disable checkbox and update selection state */
        if (selectedIds) selectedIds.delete(key);
        if (addedIds) addedIds.add(key);
        const cb = form.querySelector('.paper-cb[value="' + CSS.escape(key) + '"]');
        if (cb) { cb.checked = true; cb.disabled = true; }
        if (box) updateSelectionCount(box);
      } else {
        errors.add(key);
        /* a refused download comes with its PDF link, for the user to fetch and upload */
        const pdfLink = /^https?:\/\//.test(data.pdf_url || '')
          ? ' <a href="' + esc(data.pdf_url).replace(/"/g, '&quot;') + '" target="_blank" rel="noopener">Open PDF</a>'
          : '';
        logEl.innerHTML += '<div style="color:var(--danger);">&#10007; ' + esc(aid) + ': ' + esc(data.error || 'Unknown error') + pdfLink + '</div>';
        logEl.scrollTop = logEl.scrollHeight;  /* auto-scroll to latest */
      }
    } catch (err) {
      errors.add(key);
      logEl.innerHTML += '<div style="color:var(--danger);">&#10007; ' + esc(aid) + ': ' + esc(errorText(err)) + '</div>';
      logEl.scrollTop = logEl.scrollHeight;  /* auto-scroll to latest */
      /* every later request would be redirected to the login page too */
      if (err.message === SESSION_EXPIRED) { expired = true; break; }
    }

    /* update progress bar */
    fillEl.style.width = ((i + 1) / total * 100) + '%';

    /* wait between requests to respect the source's rate limit */
    const delayMs = sourceDelayMs(source);
    if (i < total - 1 && delayMs) {
      textEl.textContent = 'Waiting for ' + sourceLabel(source) + ' rate limit ('
        + (i + 2) + ' of ' + total + ' next)...';
      await new Promise(resolve => setTimeout(resolve, delayMs));
    }
  }

  /* summary */
  let summary = successCount + ' of ' + total + ' paper(s) added.';
  if (errors.size > 0) {
    summary += ' ' + errors.size + ' failed.';
  }
  if (expired) summary += ' ' + SESSION_EXPIRED;
  textEl.innerHTML = '<strong>' + summary + '</strong>';

  /* re-enable submit */
  if (submitBtn) submitBtn.disabled = false;

  /* clear textarea if present (Tab 2) */
  if (textarea && successCount > 0) textarea.value = '';
}

function addPaperToList(profileId, paper) {
  /* find the paper list scroll div for this profile (not the search results) */
  const tabs = document.querySelector('.paper-tabs[data-profile="' + profileId + '"]');
  if (!tabs) return;
  const details = tabs.closest('.card').querySelector('details.paper-list');
  if (!details) return;
  const scroll = details.querySelector('.search-results-scroll');
  if (!scroll) return;

  /* remove "No papers added yet" message if present */
  const empty = scroll.querySelector('p.text-dim');
  if (empty) empty.remove();

  /* build paper row HTML */
  const viewUrl = SCRIPT_PREFIX + '/profiles/' + profileId + '/papers/' + paper.id + '/';
  const deleteUrl = viewUrl + 'delete/';

  /* Source badge: the server hands us the label and the landing URL. */
  const label = esc(paper.source_label || sourceLabel(paper.source));
  const sourceHtml = paper.landing_url
    ? label + ': <a href="' + esc(paper.landing_url)
      + '" target="_blank" rel="noopener noreferrer">' + esc(paper.source_id) + '</a>'
    : label;

  const title = paper.title || ('paper_' + paper.id);
  const truncTitle = title.length > 80 ? title.substring(0, 77) + '...' : title;

  const row = document.createElement('div');
  row.className = 'flex-between paper-row';
  row.style.cssText = 'padding:.35rem 0; border-bottom:1px solid var(--border);';
  row.innerHTML =
    '<div style="flex:1; min-width:0;">'
    + '<a href="' + esc(viewUrl) + '" target="_blank" rel="noopener noreferrer"'
    + ' class="text-sm" style="font-weight:600;">' + esc(truncTitle) + '</a>'
    + '<div class="text-sm text-dim">' + sourceHtml + '</div>'
    + '</div>'
    + '<button type="button" class="btn btn-sm btn-danger" aria-label="Remove paper"'
    + ' onclick="deletePaper(this, \'' + esc(deleteUrl) + '\')">&#128465;</button>';

  scroll.prepend(row);

  /* update paper count in <summary> */
  const summary = details.querySelector('summary');
  const match = summary.textContent.match(/(\d+)/);
  if (match) {
    const newCount = parseInt(match[1]) + 1;
    summary.textContent = summary.textContent.replace(/\d+/, newCount);
  }
}

/* ── Helpers ────────────────────────────────────────── */
function deletePaper(btn, url) {
  if (!confirm('Remove this paper from the profile?')) return;

  const row = btn.closest('.flex-between');
  btn.disabled = true;

  fetch(url, {
    method: 'POST',
    headers: {
      'X-Requested-With': 'XMLHttpRequest',
      'X-CSRFToken': getCSRF(),
    },
  })
    .then(r => {
      if (!r.ok) throw new Error('Delete failed');
      return readJson(r);
    })
    .then(() => {
      /* capture references before removing from DOM */
      const details = row.closest('details');

      /* remove the row */
      row.remove();
      if (details) {
        const summary = details.querySelector('summary');
        const match = summary.textContent.match(/(\d+)/);
        if (match) {
          const newCount = Math.max(0, parseInt(match[1]) - 1);
          summary.textContent = summary.textContent.replace(/\d+/, newCount);
        }

        /* show empty message if no papers left */
        const scroll = details.querySelector('.search-results-scroll');
        if (scroll && scroll.querySelectorAll('.paper-row').length === 0) {
          scroll.innerHTML = '<p class="text-sm text-dim">No papers added yet.</p>';
        }
      }
    })
    .catch(err => {
      btn.disabled = false;
      alert(err.message === SESSION_EXPIRED ? SESSION_EXPIRED : 'Failed to remove paper. Please try again.');
    });
}

function esc(s) {
  const d = document.createElement('div');
  d.textContent = s;
  return d.innerHTML;
}

function getCSRF() {
  const el = document.querySelector('[name=csrfmiddlewaretoken]');
  return el ? el.value : '';
}

function togglePageCb(btn, checked) {
  const box = btn.closest('.search-results');
  const selectedIds = box._selectedIds;
  /* only toggle visible checkboxes on this page (skip already-added) */
  box.querySelectorAll('.paper-cb:not([disabled])').forEach(cb => {
    cb.checked = checked;
    if (checked) {
      selectedIds.add(cb.value);
    } else {
      selectedIds.delete(cb.value);
    }
  });
  updateSelectionCount(box);
}

function toggleAllCb(btn, checked) {
  const box = btn.closest('.search-results');
  const selectedIds = box._selectedIds;
  const addedIds = box._addedIds || new Set();
  if (checked) {
    /* select all results across all pages, skipping already-added and unaddable */
    (box._newResults || []).forEach(r => {
      const key = resultKey(r);
      if (sourceCanAdd(r.source) && !addedIds.has(key)) selectedIds.add(key);
    });
  } else {
    selectedIds.clear();
  }
  /* update visible checkboxes on this page */
  box.querySelectorAll('.paper-cb:not([disabled])')
     .forEach(cb => cb.checked = checked);
  updateSelectionCount(box);
}

/* collectBulk validates selection count before the form submit handler fires */
function collectBulk(btn) {
  const box = btn.closest('.search-results');
  const selectedIds = box ? box._selectedIds : null;
  if (!selectedIds || selectedIds.size === 0) {
    /* fall back to checking visible checkboxes (Tab 2 textarea path) */
    const form = btn.closest('form');
    const ids = Array.from(form.querySelectorAll('.paper-cb:checked:not([disabled])'))
                     .map(cb => cb.value);
    if (ids.length === 0) { alert('Select at least one paper.'); return false; }
  }
  return true;
}

/* ── Copy from existing profile ─────────────────────── */
/* Mirrors the source search above name for name, with an "Existing" suffix
   (doSearch -> doSearchExisting, renderSearchResults -> renderExistingResults,
   ...), so a fix in one is easy to find in the other. It differs only where
   the endpoint forces it: title-only rows keyed by paper id, one add URL per
   paper, no rate-limit delay, and the `added` flag. */

document.querySelectorAll('.existing-search-btn').forEach(btn => {
  btn.addEventListener('click', () => doSearchExisting(btn));
});

document.querySelectorAll('.existing-search-input').forEach(input => {
  input.addEventListener('keydown', e => {
    if (e.key === 'Enter') {
      e.preventDefault();
      doSearchExisting(input.closest('.tab-panel').querySelector('.existing-search-btn'));
    }
  });
});

function doSearchExisting(btn) {
  if (btn.disabled) return;
  const panel = btn.closest('.tab-panel');
  const title = panel.querySelector('.existing-search-input').value.trim();
  const box = panel.querySelector('.existing-results');
  const spinner = panel.querySelector('.search-spinner');

  if (!title) { box.innerHTML = '<p class="text-dim">Enter a title.</p>'; return; }

  spinner.style.display = '';
  box.innerHTML = '';
  btn.disabled = true;

  fetch(btn.dataset.url + '?title=' + encodeURIComponent(title),
        { headers: { 'X-Requested-With': 'XMLHttpRequest' } })
    .then(readJson)
    .then(data => {
      spinner.style.display = 'none';
      btn.disabled = false;

      if (data.error) {
        box.innerHTML = '<p style="color:var(--danger);">' + esc(data.error) + '</p>';
        return;
      }
      if (!data.results || data.results.length === 0) {
        box.innerHTML = '<p class="text-dim">No papers found.</p>';
        return;
      }

      /* split into new and already-added */
      box._newResults = data.results.filter(r => !r.already_added);
      box._addedResults = data.results.filter(r => r.already_added);
      box._page = 1;
      box._selectedIds = new Set();  /* persistent selection across pages (paper ids as strings) */
      box._addedIds = new Set();  /* papers added during this session */

      renderExistingResults(box);
    })
    .catch(err => {
      spinner.style.display = 'none';
      btn.disabled = false;
      const msg = err.message === SESSION_EXPIRED ? SESSION_EXPIRED : 'Search failed.';
      box.innerHTML = '<p style="color:var(--danger);">' + esc(msg) + '</p>';
    });
}

function renderExistingResults(box) {
  const newResults = box._newResults;
  const addedResults = box._addedResults;
  const page = box._page;
  const totalNew = newResults.length;
  const totalPages = Math.max(1, Math.ceil(totalNew / PER_PAGE));
  const start = (page - 1) * PER_PAGE;
  const pageResults = newResults.slice(start, start + PER_PAGE);

  let html = '';

  /* header with counts */
  html += '<div class="flex-between mb-1">'
    + '<span class="text-sm text-dim">'
    + totalNew + ' new result' + (totalNew !== 1 ? 's' : '');
  if (addedResults.length > 0) {
    html += ' &middot; ' + addedResults.length + ' already in profile';
  }
  html += '<span class="sel-count"></span>';
  html += '</span>'
    + '<div style="display:flex;gap:.4rem;">'
    + '<button type="button" class="btn btn-sm" onclick="togglePageExistingCb(this,true)">Select Page</button>'
    + '<button type="button" class="btn btn-sm existing-select-all" onclick="toggleAllExistingCb(this,true)">Select All ('
    + (totalNew - box._addedIds.size) + ')</button>'
    + '<button type="button" class="btn btn-sm" onclick="toggleAllExistingCb(this,false)">Deselect All</button>'
    + '</div></div>';

  html += '<div class="search-results-scroll">';
  if (pageResults.length === 0) {
    html += '<p class="text-dim">No new papers found.</p>';
  }
  const selectedIds = box._selectedIds;
  const addedIds = box._addedIds;
  pageResults.forEach(r => {
    const id = String(r.id);
    const isDisabled = addedIds.has(id);
    /* title only, as a label: there is no landing page to link to */
    html += '<label style="display:flex; gap:.6rem; padding:.5rem 0; border-bottom:1px solid var(--border);">'
      + '<input type="checkbox" class="existing-cb" value="' + id + '"'
      + (selectedIds.has(id) || isDisabled ? ' checked' : '')
      + (isDisabled ? ' disabled' : '') + '>'
      + esc(r.title) + '</label>';
  });
  html += '</div>';  /* close .search-results-scroll */

  /* pagination */
  if (totalPages > 1) {
    html += '<div style="margin-top:.5rem; display:flex; gap:.3rem; align-items:center; flex-wrap:wrap;">'
      + '<span class="text-sm text-dim">Page ' + page + ' of ' + totalPages + '</span>';
    if (page > 1) {
      html += ' <button type="button" class="btn btn-sm" onclick="searchExistingPage(this,' + (page - 1) + ')">&laquo; Prev</button>';
    }
    if (page < totalPages) {
      html += ' <button type="button" class="btn btn-sm" onclick="searchExistingPage(this,' + (page + 1) + ')">Next &raquo;</button>';
    }
    html += '</div>';
  }

  html += '<button type="button" class="btn btn-sm btn-primary existing-add-btn" style="margin-top:.75rem;"'
    + ' onclick="addExistingPapers(this)">Add Selected to Profile</button>'
    + '<div class="add-progress" style="display:none; margin-top:.5rem;"></div>';

  /* already-added papers in collapsible section */
  if (addedResults.length > 0) {
    html += '<details style="margin-top:.75rem;">'
      + '<summary class="text-sm text-dim" style="cursor:pointer;">'
      + addedResults.length + ' paper' + (addedResults.length !== 1 ? 's' : '') + ' already in profile'
      + '</summary><div class="search-results-scroll" style="margin-top:.25rem; opacity:0.7;">';
    addedResults.forEach(r => {
      html += '<div style="padding:.5rem 0; border-bottom:1px solid var(--border);">' + esc(r.title) + '</div>';
    });
    html += '</div></details>';
  }

  box.innerHTML = html;

  /* wire up checkbox change events to sync with persistent selection */
  box.querySelectorAll('.existing-cb:not([disabled])').forEach(cb => {
    cb.addEventListener('change', () => {
      if (cb.checked) {
        box._selectedIds.add(cb.value);
      } else {
        box._selectedIds.delete(cb.value);
      }
      updateExistingSelectionCount(box);
    });
  });
  updateExistingSelectionCount(box);  /* populate count from persistent selection */
}

function updateExistingSelectionCount(box) {
  const count = box._selectedIds ? box._selectedIds.size : 0;
  /* update the counter in the header */
  const countSpan = box.querySelector('.sel-count');
  if (countSpan) {
    countSpan.innerHTML = count > 0 ? ' &middot; <strong>' + count + ' selected</strong>' : '';
  }
  /* update the add button text */
  const btn = box.querySelector('.existing-add-btn');
  if (btn) {
    btn.textContent = 'Add Selected' + (count > 0 ? ' (' + count + ')' : '') + ' to Profile';
  }
  /* update the "Select All" button count */
  const totalNew = (box._newResults || []).length;
  const addedCount = box._addedIds ? box._addedIds.size : 0;
  const selectAllBtn = box.querySelector('.existing-select-all');
  if (selectAllBtn) {
    selectAllBtn.textContent = 'Select All (' + (totalNew - addedCount) + ')';
  }
}

function togglePageExistingCb(btn, checked) {
  const box = btn.closest('.existing-results');
  const selectedIds = box._selectedIds;
  /* only toggle visible checkboxes on this page (skip already-added) */
  box.querySelectorAll('.existing-cb:not([disabled])').forEach(cb => {
    cb.checked = checked;
    if (checked) {
      selectedIds.add(cb.value);
    } else {
      selectedIds.delete(cb.value);
    }
  });
  updateExistingSelectionCount(box);
}

function toggleAllExistingCb(btn, checked) {
  const box = btn.closest('.existing-results');
  const selectedIds = box._selectedIds;
  const addedIds = box._addedIds || new Set();
  if (checked) {
    /* select all results across all pages, skipping already-added */
    (box._newResults || []).forEach(r => {
      const id = String(r.id);
      if (!addedIds.has(id)) selectedIds.add(id);
    });
  } else {
    selectedIds.clear();
  }
  /* update visible checkboxes on this page */
  box.querySelectorAll('.existing-cb:not([disabled])')
     .forEach(cb => cb.checked = checked);
  updateExistingSelectionCount(box);
}

function searchExistingPage(btn, page) {
  const box = btn.closest('.existing-results');
  box._page = page;
  renderExistingResults(box);
  box.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

/* Mirrors addPapersById minus the rate-limit wait: one POST per paper to the
   template's add URL, listing (and counting) only papers the server added. */
async function addExistingPapers(btn) {
  const box = btn.closest('.existing-results');
  const ids = Array.from(box._selectedIds || []);
  if (ids.length === 0) { alert('Select at least one paper.'); return; }

  const total = ids.length;
  let successCount = 0;
  let alreadyCount = 0;
  let errors = new Set();
  let expired = false;

  const profileId = box.closest('.paper-tabs').dataset.profile;
  const titles = new Map(box._newResults.map(r => [String(r.id), r.title]));
  const selectedIds = box._selectedIds;
  const addedIds = box._addedIds;

  /* disable submit button */
  btn.disabled = true;

  /* show progress */
  const progressEl = box.querySelector('.add-progress');
  progressEl.style.display = '';
  progressEl.innerHTML =
    '<div class="text-sm" style="margin-bottom:.25rem;">'
    + '<span class="add-progress-text">Starting...</span></div>'
    + '<div style="background:var(--border); border-radius:4px; height:6px; overflow:hidden;">'
    + '<div class="add-progress-fill" style="background:var(--accent); height:100%; width:0%; '
    + 'transition:width .3s ease;"></div></div>'
    + '<div class="add-progress-log text-sm text-dim" style="margin-top:.25rem; max-height:8rem; overflow-y:auto;"></div>';

  const textEl = progressEl.querySelector('.add-progress-text');
  const fillEl = progressEl.querySelector('.add-progress-fill');
  const logEl  = progressEl.querySelector('.add-progress-log');

  for (let i = 0; i < total; i++) {
    const id = ids[i];
    const title = titles.get(id) || id;
    textEl.textContent = 'Adding ' + (i + 1) + ' of ' + total + ': ' + title + '...';

    try {
      const r = await fetch(box.dataset.addUrl.replace(/\/0\/$/, '/' + id + '/'), {
        method: 'POST',
        headers: {
          'X-Requested-With': 'XMLHttpRequest',
          'X-CSRFToken': getCSRF(),
        },
      });
      /* unlike add-by-id, a refused paper comes back as a 404 page, not JSON */
      if (!r.ok) throw new Error('HTTP ' + r.status);
      const data = await readJson(r);
      if (!(data.ok && data.paper)) throw new Error(data.error || 'Unknown error');

      /* added:false means it was already in this profile: listing it again
         would duplicate the row, and counting it would overstate the summary */
      if (data.added) {
        successCount++;
        addPaperToList(profileId, data.paper);
      } else {
        alreadyCount++;
      }
      logEl.innerHTML += '<div style="color:var(--success);">&#10003; ' + esc(title)
        + (data.added ? '' : ' (already in profile)') + '</div>';
      logEl.scrollTop = logEl.scrollHeight;  /* auto-scroll to latest */
      /* immediately disable checkbox and update selection state */
      selectedIds.delete(id);
      addedIds.add(id);
      const cb = box.querySelector('.existing-cb[value="' + CSS.escape(id) + '"]');
      if (cb) { cb.checked = true; cb.disabled = true; }
      updateExistingSelectionCount(box);
    } catch (err) {
      errors.add(id);
      logEl.innerHTML += '<div style="color:var(--danger);">&#10007; ' + esc(title) + ': ' + esc(errorText(err)) + '</div>';
      logEl.scrollTop = logEl.scrollHeight;  /* auto-scroll to latest */
      /* every later request would be redirected to the login page too */
      if (err.message === SESSION_EXPIRED) { expired = true; break; }
    }

    /* update progress bar */
    fillEl.style.width = ((i + 1) / total * 100) + '%';
  }

  /* summary */
  let summary = successCount + ' of ' + total + ' paper(s) added.';
  if (alreadyCount > 0) {
    summary += ' ' + alreadyCount + ' already in profile.';
  }
  if (errors.size > 0) {
    summary += ' ' + errors.size + ' failed.';
  }
  if (expired) summary += ' ' + SESSION_EXPIRED;
  textEl.innerHTML = '<strong>' + summary + '</strong>';

  /* re-enable submit */
  btn.disabled = false;
}
