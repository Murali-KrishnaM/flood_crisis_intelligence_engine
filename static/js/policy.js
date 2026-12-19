// Policy excerpts are untrusted document text. Never use them as markup or instructions.
async function loadPolicy() {
  const find = id => document.getElementById(id);
  const chip = find('policy-chip');
  const form = find('policy-search');
  const input = find('policy-query');
  const feedback = find('policy-feedback');
  const results = find('policy-results');
  const note = find('policy-note');
  const modes = find('policy-modes');
  const askMode = find('policy-mode-answer');
  const searchMode = find('policy-mode-search');
  const submit = form.querySelector('button[type=submit]');
  const examples = Array.from(form.querySelectorAll('.policy-examples button'));
  const topics = examples.map(button => button.textContent);
  const questions = [
    'How do rain gardens capture runoff from impervious areas?',
    'What is the basic concept of flood plain zoning and land use?',
    'How do detention ponds reduce peak flows?'
  ];
  let requestNumber = 0;
  let asking = false;
  let searchNote = '';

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
    block.append(heading, passage, citation(hit));
    return block;
  }

  function citation(hit) {
    const cite = element('details', 'policy-citation', '');
    cite.append(element('summary', '', 'Citation details'),
                element('p', '', hit.filename + ' · PDF page ' + hit.page),
                element('p', '', 'Source ' + hit.source + ' · Characters ' + hit.start + '–' + hit.end),
                element('code', '', 'Chunk ID ' + hit.chunk_id),
                element('code', '', 'Excerpt SHA-256 ' + hit.content_sha256),
                element('code', '', 'PDF SHA-256 ' + hit.document_sha256));
    if (hit.claim_id) {
      cite.append(element('code', '', 'Claim ID ' + hit.claim_id),
                  element('code', '', 'Quote SHA-256 ' + hit.quote_sha256));
    }
    return cite;
  }

  function answer(data, question) {
    const roles = {answer: 'Answer', context: 'Context', alternative: 'Possible conflict'};
    const panel = element('section', 'answer-panel', '');
    panel.append(element('p', 'answer-question', question));
    for (const claim of data.claims) {
      const item = element('article', 'answer-claim', '');
      const label = element('div', 'answer-label', roles[claim.role]);
      label.append(element('span', '', claim.label + ' · exact quote'));
      item.append(label, element('blockquote', 'answer-quote', claim.text),
                  element('p', 'answer-source', claim.title + ' · PDF p. ' + claim.page),
                  citation(claim));
      panel.append(item);
    }
    const receipt = element('details', 'policy-citation answer-receipt', '');
    receipt.append(element('summary', '', 'Verification record'),
                   element('p', '', 'Checked ' + data.checked_at),
                   element('p', '', 'Applicability · ' + data.applicability),
                   element('code', '', 'Audit ID ' + data.audit_id),
                   element('code', '', 'Snapshot ' + data.generation));
    if (data.model) {
      receipt.append(element('p', '', 'Ollama ' + data.model.version + ' · ' + data.model.model),
                     element('code', '', 'Model SHA-256 ' + data.model.digest));
    } else {
      receipt.append(element('p', '', 'No model call was needed.'));
    }
    panel.append(receipt);
    results.replaceChildren(panel);
  }

  function reset() {
    requestNumber += 1;
    results.replaceChildren();
    feedback.textContent = '';
    results.removeAttribute('aria-busy');
    submit.disabled = false;
  }

  function switchMode(useModel) {
    reset();
    asking = useModel;
    searchMode.setAttribute('aria-pressed', String(!asking));
    askMode.setAttribute('aria-pressed', String(asking));
    input.placeholder = asking ? 'Ask about a policy document' : 'Search local documents';
    input.setAttribute('aria-label', input.placeholder);
    submit.textContent = asking ? 'Ask' : 'Search';
    note.textContent = asking
      ? 'Ask sends your question and excerpts to Ollama on this computer. Only exact quotes are shown. No live advice.'
      : searchNote;
    examples.forEach((button, i) => {
      button.textContent = (asking ? questions : topics)[i];
    });
    input.focus();
  }

  async function search(event) {
    event.preventDefault();
    reset();
    const current = requestNumber;
    const query = input.value.trim();
    if (!query) {
      feedback.textContent = asking ? 'Enter a policy question.' : 'Enter some search terms.';
      return;
    }
    feedback.textContent = asking ? 'Selecting and checking quotes locally…' : 'Searching local pages…';
    results.setAttribute('aria-busy', 'true');
    submit.disabled = true;
    try {
      const response = await fetch(asking ? '/api/policy-answer' : '/api/policy-search', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(asking ? {question: query} : {query}),
        cache: 'no-store'
      });
      const data = await response.json();
      if (current !== requestNumber) return;
      // This chip tracks the source snapshot, independently of model availability.
      if (data.status === 'unavailable' && (!asking || data.reason === 'source_unavailable')) {
        chip.textContent = 'RECHECK';
        chip.dataset.state = 'DEGRADED';
      } else if (response.ok && data.generation) {
        chip.textContent = 'READY';
        chip.dataset.state = 'READY';
      }
      if (asking) {
        feedback.textContent = data.error || data.notice || 'Answer unavailable. Try searching pages.';
        if (response.ok && data.audit_id) answer(data, query);
        return;
      }
      if (!response.ok || data.status !== 'matched') {
        feedback.textContent = data.error || data.notice || 'Policy search unavailable.';
        return;
      }
      const count = data.hits.length;
      feedback.textContent = count + (count === 1 ? ' matching page' : ' matching pages') + ' shown';
      results.replaceChildren(...data.hits.map(result));
    } catch {
      if (current === requestNumber) feedback.textContent = 'Request failed. Check the local server.';
    } finally {
      if (current === requestNumber) {
        results.removeAttribute('aria-busy');
        submit.disabled = false;
      }
    }
  }

  try {
    const response = await fetch('/api/policy-status', {cache: 'no-store'});
    if (!response.ok) throw new Error('Policy status unavailable');
    const data = await response.json();
    chip.textContent = data.retrieval_state;
    chip.dataset.state = data.retrieval_state;
    searchNote = data.notice;
    note.textContent = searchNote;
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
    searchMode.addEventListener('click', () => switchMode(false));
    askMode.addEventListener('click', () => switchMode(true));
    examples.forEach(button => {
      button.addEventListener('click', () => {
        reset();
        input.value = button.textContent;
        if (asking) input.focus();
        else form.requestSubmit();
      });
    });
    modes.hidden = false;
    form.hidden = false;
  } catch {
    chip.textContent = 'DEGRADED';
    chip.dataset.state = 'DEGRADED';
    note.textContent = 'Policy search unavailable. Check the local server.';
  }
}
