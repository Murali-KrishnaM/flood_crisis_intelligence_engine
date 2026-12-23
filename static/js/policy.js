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
  const explainMode = find('policy-mode-explain');
  const crossMode = find('policy-mode-crosscheck');
  const extended = find('policy-extended');
  const extendedControl = find('policy-extended-control');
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
  let mode = 'search';
  let searchNote = '';
  let primary;
  let quality;

  function generationMode() {
    return mode === 'explain' || mode === 'crosscheck';
  }

  function showCoverage() {
    const expanded = mode === 'search' && extended.checked;
    const index = expanded ? quality : primary;
    find('policy-coverage').textContent = index.documents + ' PDFs · ' +
      index.indexed.toLocaleString('en-US') + ' of ' + index.pages.toLocaleString('en-US') +
      ' pages indexed' + (expanded ? ' · ' + index.scanned + ' with reviewed scans' : '');
    extendedControl.hidden = mode !== 'search' || !quality;
    if (mode === 'search') {
      note.textContent = expanded
        ? 'Related wording can find more pages. Scans show selected text only. Check the original PDF.'
        : searchNote;
    }
  }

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
    block.append(heading);
    if (hit.match) block.append(originLabel(hit));
    block.append(passage, citation(hit));
    return block;
  }

  function originLabel(hit) {
    const origin = hit.kind === 'native' ? 'PDF text' : 'Reviewed OCR · ' + hit.kind + ' · search only';
    const lead = {literal: 'Direct match', expanded: 'Related wording', related: 'Partial match'}[hit.match];
    const omitted = hit.omitted.length ? ' · Missing “' + hit.omitted.join(', ') + '”' : '';
    const details = element('p', 'policy-origin', origin + ' · ' + lead + omitted);
    details.dataset.related = String(hit.match !== 'literal');
    return details;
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
      cite.append(element('code', '', (generationMode() ? 'Quote ID ' : 'Claim ID ') + hit.claim_id),
                  element('code', '', 'Quote SHA-256 ' + hit.quote_sha256),
                  element('code', '', 'Page SHA-256 ' + hit.page_sha256));
    }
    if (hit.reader) {
      cite.append(element('p', '', 'Second reader · pypdf characters ' + hit.reader.start + '–' + hit.reader.end),
                  element('code', '', 'Second reading SHA-256 ' + hit.reader.reader_page_sha256));
    }
    return cite;
  }

  function evidence(quote, open) {
    const block = element('details', 'explanation-evidence', '');
    block.open = open;
    block.append(element('summary', '', quote.title + ' · PDF p. ' + quote.page));
    if (quote.match) block.append(originLabel(quote));
    block.append(element('blockquote', 'answer-quote', quote.text), citation(quote));
    if (mode === 'crosscheck') {
      block.append(element('p', 'policy-origin', quote.reader
        ? 'Second reader matched the quotation' : 'Second reader could not confirm the quotation'));
    }
    return block;
  }

  function explanation(panel, data) {
    const reasons = {
      quantity: 'Number or unit mismatch',
      scope: 'Name, location or scope needs review',
      polarity: 'Negation changed',
      qualification: 'The wording changes a condition or qualification',
      direction: 'The direction of change needs review',
      roles: 'The actors may be reversed',
      unsafe: 'Outside document research',
      irrelevant: 'Does not address the question',
      overlap: 'Too little source overlap',
      model_review: 'The model could not confirm full support',
      reader_mismatch: 'The readers could not confirm the same quotation',
      second_review: 'The second model could not confirm full support',
      restatement: 'The draft repeats the topic without explaining the method or reason',
      incomplete: 'The draft did not fully answer the question'
    };
    if (data.status === 'conflict') {
      panel.append(element('p', 'explanation-title', 'Possible conflict · source text'));
      data.evidence.filter(quote => quote.role === 'alternative')
        .forEach(quote => panel.append(evidence(quote, true)));
      return;
    }
    if (!data.checks.length) return;
    panel.append(element('p', 'explanation-title',
      data.status === 'explained' ? 'AI explanation' : 'Draft withheld'));
    const shown = new Map();
    let number = 0;
    data.checks.forEach(check => {
      const quote = data.evidence.find(q => q.claim_id === check.evidence_id);
      const claim = data.claims.find(c => c.claim_id === check.claim_id);
      // Every citation passed its own review. Show repeated wording only once.
      if (claim && shown.has(claim.statement)) {
        shown.get(claim.statement).append(evidence(quote, true));
        return;
      }
      const item = element('article', 'explanation-claim', '');
      if (claim) shown.set(claim.statement, item);
      const badge = element('span', 'explanation-check', check.label + ' · automated');
      badge.dataset.supported = String(check.label === 'Supported');
      const line = element('div', 'answer-label', 'Claim ' + (++number));
      line.append(badge);
      item.append(line);
      if (claim) item.append(element('p', 'explanation-text', claim.statement));
      if (!claim && check.reason !== 'supported') {
        item.append(element('p', 'explanation-reason', reasons[check.reason] || 'Review the source'));
      }
      item.append(evidence(quote, Boolean(claim)));
      panel.append(item);
    });
    panel.append(element('p', 'explanation-limits', mode === 'crosscheck'
      ? 'Two local models checked the draft. These automated checks do not establish human approval or current applicability.'
      : 'The same model writes and reviews each draft. Check the place, time and conditions in the source. No live advice.'));
  }

  function exactQuotes(panel, claims) {
    const roles = {answer: 'Answer', context: 'Context', alternative: 'Possible conflict'};
    for (const claim of claims) {
      const item = element('article', 'answer-claim', '');
      const label = element('div', 'answer-label', roles[claim.role]);
      label.append(element('span', '', claim.label + ' · exact quote'));
      item.append(label, element('blockquote', 'answer-quote', claim.text),
                  element('p', 'answer-source', claim.title + ' · PDF p. ' + claim.page),
                  citation(claim));
      panel.append(item);
    }
  }

  function answer(data, question) {
    const panel = element('section', 'answer-panel', '');
    panel.append(element('p', 'answer-question', question));
    if (generationMode()) explanation(panel, data);
    else exactQuotes(panel, data.claims);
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
    if (data.reviewer) {
      receipt.append(element('p', '', 'Second review · ' + data.reviewer.model),
                     element('code', '', 'Reviewer SHA-256 ' + data.reviewer.digest));
    }
    if (generationMode()) {
      data.checks.forEach((check, i) => {
        receipt.append(element('p', '', 'Check ' + (i + 1) + ' · review ' + check.model_label +
                               ' · final ' + check.label),
                       element('code', '', 'Generated claim ID ' + check.claim_id),
                       element('code', '', 'Quote ID ' + check.evidence_id));
        if (data.reviewer) {
          receipt.append(element('p', '', 'Second review · ' + check.second_label +
            ' · ' + (check.complete ? 'Answers the question' : 'Incomplete answer') +
            ' · Other passages compared · ' + check.comparison_count));
        }
      });
      if (data.checks.length && !data.reviewer) receipt.append(element('p', '', 'The same local model drafted and reviewed each claim. Additional rules check wording and scope.'));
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

  function switchMode(next) {
    reset();
    mode = next;
    const asking = mode !== 'search';
    searchMode.setAttribute('aria-pressed', String(!asking));
    askMode.setAttribute('aria-pressed', String(mode === 'answer'));
    explainMode.setAttribute('aria-pressed', String(mode === 'explain'));
    crossMode.setAttribute('aria-pressed', String(mode === 'crosscheck'));
    input.placeholder = asking ? 'Ask about a policy document' : 'Search local documents';
    input.setAttribute('aria-label', input.placeholder);
    submit.textContent = {search: 'Search', answer: 'Ask', explain: 'Explain', crosscheck: 'Check'}[mode];
    note.textContent = asking
      ? 'Ask sends your question and excerpts to Ollama on this computer. Only exact quotes are shown. No live advice.'
      : searchNote;
    if (mode === 'explain') {
      note.textContent = 'Local AI explains archived passages. Drafts and checks are saved privately on this computer. Avoid personal data.';
    }
    if (mode === 'crosscheck') {
      note.textContent = 'Check PDF text with two local models and two PDF readers. Scans are excluded. Drafts stay on this computer. Avoid personal data.';
    }
    showCoverage();
    examples.forEach((button, i) => {
      button.textContent = (asking ? questions : topics)[i];
    });
    input.focus();
  }

  async function search(event) {
    event.preventDefault();
    reset();
    const current = requestNumber;
    const asking = mode !== 'search';
    const endpoint = !asking && extended.checked ? 'discover' : mode;
    const query = input.value.trim();
    if (!query) {
      feedback.textContent = asking ? 'Enter a policy question.' : 'Enter some search terms.';
      return;
    }
    feedback.textContent = {
      search: 'Searching local pages…',
      answer: 'Selecting and checking quotes locally…',
      explain: 'Drafting and checking each claim locally…',
      crosscheck: 'Checking the archive and comparing local model results. This can take a moment…'
    }[mode];
    results.setAttribute('aria-busy', 'true');
    submit.disabled = true;
    try {
      const response = await fetch('/api/policy-' + endpoint, {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(asking ? {question: query} : {query}),
        cache: 'no-store'
      });
      const data = await response.json();
      if (current !== requestNumber) return;
      if ((endpoint === 'discover' || endpoint === 'crosscheck') && data.status === 'unavailable' &&
          (!asking || data.reason === 'source_unavailable')) {
        feedback.textContent = 'Recheck the search supplement and original PDFs, then reload this page.';
        return;
      }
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
    primary = data.index;
    quality = data.quality_state === 'READY' ? data.quality_index : null;
    extended.checked = Boolean(quality);
    crossMode.hidden = !quality;
    if (data.quality_state === 'DEGRADED') searchNote += ' Extended search failed verification.';
    showCoverage();
    extended.addEventListener('change', () => { reset(); showCoverage(); });
    form.addEventListener('submit', search);
    input.addEventListener('input', reset);
    searchMode.addEventListener('click', () => switchMode('search'));
    askMode.addEventListener('click', () => switchMode('answer'));
    explainMode.addEventListener('click', () => switchMode('explain'));
    crossMode.addEventListener('click', () => switchMode('crosscheck'));
    examples.forEach(button => {
      button.addEventListener('click', () => {
        reset();
        input.value = button.textContent;
        if (mode !== 'search') input.focus();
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
