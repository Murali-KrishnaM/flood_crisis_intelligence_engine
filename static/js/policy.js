// Policy excerpts are untrusted document text. Never use them as markup or instructions.
async function loadPolicy() {
  const find = id => document.getElementById(id);
  const chip = find('policy-chip');
  const form = find('policy-search');
  const input = find('policy-query');
  const feedback = find('policy-feedback');
  const results = find('policy-results');
  const note = find('policy-note');
  let requestNumber = 0;

  function element(tag, className, text) {
    const node = document.createElement(tag);
    node.className = className;
    node.textContent = text;
    return node;
  }

  function result(hit, index) {
    const block = element('details', 'policy-hit', '');
    block.open = index === 0;
    const heading = element('summary', '', '');
    heading.append(element('span', 'policy-title', hit.title),
                   element('span', 'policy-page', 'PDF p. ' + hit.page));
    const passage = element('blockquote', 'policy-passage', hit.excerpt);
    const cite = element('details', 'policy-citation', '');
    cite.append(element('summary', '', 'Citation details'),
                element('p', '', hit.filename + ' · PDF page ' + hit.page),
                element('p', '', 'Source ' + hit.source + ' · Characters ' + hit.start + '–' + hit.end),
                element('code', '', 'Chunk ID ' + hit.chunk_id),
                element('code', '', 'Excerpt SHA-256 ' + hit.content_sha256),
                element('code', '', 'PDF SHA-256 ' + hit.document_sha256));
    block.append(heading, passage, cite);
    return block;
  }

  function reset() {
    requestNumber += 1;
    results.replaceChildren();
    feedback.textContent = '';
    results.removeAttribute('aria-busy');
  }

  async function search(event) {
    event.preventDefault();
    reset();
    const current = requestNumber;
    const query = input.value.trim();
    if (!query) {
      feedback.textContent = 'Enter some search terms.';
      return;
    }
    feedback.textContent = 'Searching local pages…';
    results.setAttribute('aria-busy', 'true');
    try {
      const response = await fetch('/api/policy-search', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({query}),
        cache: 'no-store'
      });
      const data = await response.json();
      if (current !== requestNumber) return;
      if (!response.ok || data.status !== 'matched') {
        feedback.textContent = data.error || data.notice || 'Policy search unavailable.';
        if (data.status === 'unavailable') {
          chip.textContent = 'RECHECK';
          chip.dataset.state = 'DEGRADED';
        }
        return;
      }
      const count = data.hits.length;
      feedback.textContent = count + (count === 1 ? ' matching page' : ' matching pages') + ' shown';
      chip.textContent = 'READY';
      chip.dataset.state = 'READY';
      results.replaceChildren(...data.hits.map(result));
    } catch {
      if (current === requestNumber) feedback.textContent = 'Search unavailable. Check the local server.';
    } finally {
      if (current === requestNumber) results.removeAttribute('aria-busy');
    }
  }

  try {
    const response = await fetch('/api/policy-status', {cache: 'no-store'});
    if (!response.ok) throw new Error('Policy status unavailable');
    const data = await response.json();
    chip.textContent = data.retrieval_state;
    chip.dataset.state = data.retrieval_state;
    note.textContent = data.notice;
    const docs = data.documents || [];
    if (docs.length) {
      const inventory = find('policy-documents');
      inventory.querySelector('summary').textContent = 'Local files (' + docs.length + ')';
      find('policy-files').replaceChildren(...docs.map(doc => element('div', 'policy-file', doc.name)));
      inventory.hidden = false;
    }
    if (data.retrieval_state !== 'READY' || !data.index) return;
    const index = data.index;
    find('policy-coverage').textContent = index.documents + ' PDFs · ' +
      index.indexed.toLocaleString('en-US') + ' of ' + index.pages.toLocaleString('en-US') + ' pages indexed';
    form.addEventListener('submit', search);
    input.addEventListener('input', reset);
    form.querySelectorAll('button[type=button]').forEach(button => {
      button.addEventListener('click', () => {
        input.value = button.textContent;
        form.requestSubmit();
      });
    });
    form.hidden = false;
  } catch {
    chip.textContent = 'DEGRADED';
    chip.dataset.state = 'DEGRADED';
    note.textContent = 'Policy search unavailable. Check the local server.';
  }
}
