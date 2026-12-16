// OpenLaw page: choose a PDF, show the explanation, ask questions.
// All text from the AI is added with textContent, so it can never run as HTML.

const MAX_PDF_BYTES = 10 * 1024 * 1024;   // 10 MB, same as the server

let selectedFile = null;
let analysis = null;   // the analysis on the page now (it also holds the document's text)


// ---------- Small helpers ----------
const $ = (id) => document.getElementById(id);
const show = (id) => $(id).classList.remove('hidden');
const hide = (id) => $(id).classList.add('hidden');

// Makes an element, for example: make('p', 'clause-explanation-text', 'Hello')
function make(tag, className = '', text = '') {
    const element = document.createElement(tag);
    element.className = className;
    element.textContent = text;
    return element;
}

// A colored label. The color depends on the level: Low, Medium or High.
function makeBadge(text, level = 'Medium') {
    return make('span', `badge badge-${level.toLowerCase()}`, text.toUpperCase());
}

// Replaces what is inside a container, or shows a short note if there is nothing to show
function fill(id, elements, emptyText, emptyTag = 'p') {
    $(id).replaceChildren(...(elements.length ? elements : [make(emptyTag, 'text-muted', emptyText)]));
}

function showError(message) {
    $('error-message').textContent = message;
    show('error-banner');
}

// Sends a request and returns the answer. If it fails, throws an error with a message for the user.
async function callApi(url, options) {
    let response;
    try {
        response = await fetch(url, options);
    } catch {
        throw new Error('Could not reach the server. Please check your connection and try again.');
    }

    const data = await response.json().catch(() => ({}));   // the answer may not be JSON if the server crashed
    if (!response.ok) throw new Error(data.error || 'Something went wrong. Please try again.');
    return data;
}


// ---------- Choosing a file ----------
function chooseFile(file) {
    if (!file || $('analyze-btn').disabled) return;   // disabled = still analyzing the last file
    if (!file.name.toLowerCase().endsWith('.pdf')) return showError('Please select a PDF file (.pdf).');
    if (file.size > MAX_PDF_BYTES) return showError('The PDF is too large. Maximum size is 10 MB.');

    selectedFile = file;
    $('file-name').textContent = file.name;
    $('file-size').textContent = file.size < 1024 * 1024
        ? `${Math.ceil(file.size / 1024)} KB`
        : `${(file.size / 1024 / 1024).toFixed(1)} MB`;
    show('file-info');
    show('analyze-btn');
    hide('error-banner');
    hide('results-container');   // these results belong to the previous file
}

$('pdf-input').addEventListener('change', (event) => {
    chooseFile(event.target.files[0]);
    event.target.value = '';   // so the same file can be chosen again
});

$('change-file-btn').addEventListener('click', () => $('pdf-input').click());
$('close-error').addEventListener('click', () => hide('error-banner'));

const dropZone = $('drop-zone');
dropZone.addEventListener('dragover', (event) => {
    event.preventDefault();   // without this the browser doesn't allow dropping here
    dropZone.classList.add('dragover');
});
dropZone.addEventListener('dragleave', () => dropZone.classList.remove('dragover'));
dropZone.addEventListener('drop', (event) => {
    event.preventDefault();   // without this the browser opens the PDF instead
    dropZone.classList.remove('dragover');
    chooseFile(event.dataTransfer.files[0]);
});


// ---------- Analyzing ----------
$('analyze-btn').addEventListener('click', async () => {
    const button = $('analyze-btn');
    const form = new FormData();
    form.append('file', selectedFile);

    hide('error-banner');
    hide('results-container');
    button.disabled = true;
    button.replaceChildren(make('span', 'btn-spinner'), ' Analyzing with AI...');

    try {
        showAnalysis(await callApi('/analyze', { method: 'POST', body: form }));
    } catch (error) {
        showError(error.message);
    }

    button.disabled = false;
    button.textContent = 'Analyze Document';
});

$('try-demo-btn').addEventListener('click', async () => {
    try {
        showAnalysis(await callApi('/static/sample.json'));
    } catch (error) {
        showError(error.message);
    }
});


// ---------- Showing the analysis ----------
function showAnalysis(data) {
    analysis = data;

    $('doc-type').textContent = data.document_type;
    $('doc-summary').textContent = data.summary;
    $('doc-simple-explanation').textContent = data.simple_explanation;
    $('cut-notice').classList.toggle('hidden', !data.was_cut);

    const level = data.overall_attention_level;
    $('attention-badge-container').replaceChildren(makeBadge(`Attention: ${level}`, level));

    showList('parties-list', data.parties);
    showList('dates-list', data.important_dates);
    showList('financial-list', data.financial_obligations);
    showList('key-points-list', keyPoints(data));

    fill('clauses-container', data.important_clauses.map(makeClause), 'No key clauses highlighted.');
    fill('attention-container', data.attention_areas.map(makeAttentionArea), 'No specific attention areas identified.');
    showFavorability(data.favorability_analysis);

    // Remove the questions asked about the previous document
    $('ask-results').replaceChildren();
    hide('ask-error');

    show('results-container');
    $('results-container').scrollIntoView({ behavior: 'smooth' });
}

function keyPoints(data) {
    return [...data.key_points, ...data.rights, ...data.responsibilities, ...data.termination_conditions];
}

function showList(id, items) {
    fill(id, items.map(makeListItem), 'Not specified in the document.', 'li');
}

// "Monthly rent: ₹35,000" is shown as a bold label with the value under it
function makeListItem(text) {
    const colon = text.indexOf(': ');
    if (colon === -1) return make('li', '', text);

    const item = make('li');
    item.append(
        make('strong', 'right-label-badge', text.slice(0, colon)),
        make('div', 'right-item-text', text.slice(colon + 2)),
    );
    return item;
}

// 0 -> "01", 1 -> "02"
const makeNumber = (index) => make('span', 'clause-number', String(index + 1).padStart(2, '0'));

function makeClause(clause, index) {
    const left = make('div', 'clause-row-left');
    left.append(makeNumber(index), make('h3', 'clause-row-title', clause.clause));

    const original = make('div', 'original-text-quote hidden', `"${clause.original_text}"`);
    const toggle = make('button', 'btn-text', 'View Original Clause');
    toggle.addEventListener('click', () => {
        const isHidden = original.classList.toggle('hidden');
        toggle.textContent = isHidden ? 'View Original Clause' : 'Hide Original Clause';
    });

    const actions = make('div', 'clause-row-actions');
    actions.append(makeBadge(clause.importance, clause.importance));
    if (clause.original_text) actions.append(toggle);

    const header = make('div', 'clause-row-header');
    header.append(left, actions);

    const body = make('div', 'clause-body-content');
    body.append(make('p', 'clause-explanation-text', clause.simple_explanation), original);

    const row = make('div', 'clause-row-block');
    row.append(header, body);
    return row;
}

function makeAttentionArea(area, index) {
    const text = make('div');
    text.append(make('h3', 'attention-row-title', area.title), make('p', 'attention-row-desc', area.description));

    const left = make('div', 'attention-row-left');
    left.append(makeNumber(index), text);

    const row = make('div', 'attention-row-card');
    row.append(left, makeBadge(area.severity, area.severity));
    return row;
}

function showFavorability(favorability) {
    const scores = favorability.party_scores.map((party) => party.score);

    $('fav-party-name').textContent = favorability.favored_party;
    $('fav-score-display').textContent = scores.length ? `${Math.max(...scores)}/100` : '-';
    $('fav-confidence-container').replaceChildren(makeBadge(favorability.confidence, favorability.confidence));
    $('fav-verdict-display').textContent = favorability.verdict;
    $('fav-overall-assessment').textContent = favorability.overall_assessment;

    $('fav-party-scores-container').replaceChildren(...favorability.party_scores.map(makeScoreBar));
    fill('fav-reasons-list', favorability.reasons.map((reason) => make('li', '', reason)), 'No specific reasons given.', 'li');
    fill('fav-supporting-clauses', favorability.supporting_clauses.map(makeSupportingClause), 'No specific clauses highlighted.');
}

function makeScoreBar(party) {
    const label = make('div', 'party-score-label');
    label.append(make('span', '', party.party), make('strong', '', `${party.score}%`));

    const bar = make('div', 'party-score-bar-fill');
    bar.style.width = `${party.score}%`;
    const background = make('div', 'party-score-bar-bg');
    background.append(bar);

    const row = make('div', 'party-score-row');
    row.append(label, background);
    return row;
}

function makeSupportingClause(clause) {
    const header = make('div', 'fav-clause-header');
    header.append(make('span', 'fav-clause-title', clause.clause), makeBadge(clause.target_party));

    const card = make('div', 'fav-clause-card');
    card.append(header, make('p', 'fav-clause-explanation', clause.explanation));
    return card;
}


// ---------- Asking a question ----------
$('ask-form').addEventListener('submit', async (event) => {
    event.preventDefault();
    const question = $('ask-input').value.trim();
    if (!question) return;

    const button = $('ask-btn');
    const askedAbout = analysis;
    hide('ask-error');
    button.disabled = true;
    button.textContent = 'Thinking...';

    try {
        const data = await callApi('/ask', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ document_text: askedAbout.document_text, question }),
        });

        // Skip the answer if another document was opened while we waited
        if (analysis === askedAbout) {
            const bubble = make('div', 'qa-bubble');
            bubble.append(make('div', 'qa-question', `Q: ${question}`), make('div', 'qa-answer', data.answer));
            $('ask-results').prepend(bubble);
            $('ask-input').value = '';
        }
    } catch (error) {
        $('ask-error').textContent = error.message;
        show('ask-error');
    }

    button.disabled = false;
    button.textContent = 'Ask OpenLaw';
});


// ---------- Download and print ----------
$('print-pdf-btn').addEventListener('click', () => window.print());

$('download-txt-btn').addEventListener('click', () => {
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([makeReport(analysis)], { type: 'text/plain;charset=utf-8' }));
    // Keep letters of every language in the file name, and replace everything else with _
    link.download = `OpenLaw_${analysis.document_type.replace(/[^\p{L}\p{M}\p{N}]+/gu, '_')}.txt`;
    link.click();
    URL.revokeObjectURL(link.href);
});

function makeReport(data) {
    const favorability = data.favorability_analysis;
    const list = (items) => items.map((item) => `- ${item}`).join('\n') || 'Not specified in the document.';

    const sections = [
        ['SUMMARY', data.summary],
        ['SIMPLE EXPLANATION', data.simple_explanation],
        ['PARTIES', list(data.parties)],
        ['IMPORTANT DATES', list(data.important_dates)],
        ['FINANCIAL OBLIGATIONS', list(data.financial_obligations)],
        ['RIGHTS AND KEY POINTS', list(keyPoints(data))],
        ['IMPORTANT CLAUSES', list(data.important_clauses.map((clause) =>
            `${clause.clause} (${clause.importance})\n  Original: "${clause.original_text}"\n  Meaning: ${clause.simple_explanation}`))],
        ['AREAS REQUIRING ATTENTION', list(data.attention_areas.map((area) =>
            `${area.title} (${area.severity}): ${area.description}`))],
        ['WHO DOES IT FAVOR?', `${favorability.verdict}\n${favorability.overall_assessment}\n${list(favorability.reasons)}`],
        ['DISCLAIMER', 'This explanation is written by AI for information only. It is not legal advice.'],
    ];

    const notice = data.was_cut ? 'Note: this document is long, so only the first part of it was analyzed.\n\n' : '';
    return `OPENLAW REPORT: ${data.document_type}\nAttention level: ${data.overall_attention_level}\n\n`
        + notice
        + sections.map(([title, text]) => `${title}\n${'-'.repeat(title.length)}\n${text}`).join('\n\n');
}
