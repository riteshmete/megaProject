// ---------- 1. Find the elements we need on the page ----------
const uploadForm = document.getElementById("uploadForm");
const analyzeBtn = document.getElementById("analyzeBtn");
const errorBox = document.getElementById("errorBox");     // for upload problems, at the top
const askError = document.getElementById("askError");     // for question problems, under the question box
const cutNote = document.getElementById("cutNote");
const results = document.getElementById("results");
const askForm = document.getElementById("askForm");
const askBtn = document.getElementById("askBtn");
const questionInput = document.getElementById("questionInput");
const answers = document.getElementById("answers");

// The document's text, kept here so we can send it along with each question
let documentText = "";

function showError(box, message) {
    box.textContent = message;
    box.hidden = false;
}

function clearError(box) {
    box.hidden = true;
}

// ---------- 2. Small helpers to put text on the page ----------
// We always use textContent (never innerHTML), so text from the AI can't run as code.

function makeElement(tag, text, className) {
    const element = document.createElement(tag);
    if (text) element.textContent = text;
    if (className) element.className = className;
    return element;
}

// Fill a <ul> with one <li> per item
function fillList(id, items) {
    const list = document.getElementById(id);
    list.innerHTML = "";
    if (!items || items.length === 0) {
        items = ["Not specified in the document."];
    }
    items.forEach(function (item) {
        list.appendChild(makeElement("li", String(item)));
    });
}

// ---------- 3. Show the AI's explanation ----------
function showResults(data) {
    cutNote.hidden = !data.was_cut;
    document.getElementById("docType").textContent = data.document_type || "Legal document";
    document.getElementById("summary").textContent = data.summary || "";
    document.getElementById("simpleExplanation").textContent = data.simple_explanation || "";

    fillList("parties", data.parties);
    fillList("dates", data.important_dates);
    fillList("money", data.money);
    fillList("keyPoints", data.key_points);

    // Warnings, each with a coloured Low / Medium / High label
    const warnings = document.getElementById("warnings");
    warnings.innerHTML = "";
    (data.warnings || []).forEach(function (warning) {
        const level = String(warning.level || "Medium");
        const item = makeElement("div", "", "item");
        const title = makeElement("strong", warning.title);
        title.appendChild(makeElement("span", level, "level level-" + level.toLowerCase()));
        item.appendChild(title);
        item.appendChild(makeElement("div", warning.explanation));
        warnings.appendChild(item);
    });
    if (warnings.children.length === 0) {
        warnings.textContent = "Nothing special found.";
    }

    const fairness = data.fairness || {};
    document.getElementById("favoredParty").textContent = fairness.favored_party || "Balanced";
    fillList("fairnessReasons", fairness.reasons);

    // Clauses: the document's own words, then the simple explanation
    const clauses = document.getElementById("clauses");
    clauses.innerHTML = "";
    (data.clauses || []).forEach(function (clause) {
        const item = makeElement("div", "", "item");
        item.appendChild(makeElement("strong", clause.title));
        item.appendChild(makeElement("p", clause.original_text, "quote"));
        item.appendChild(makeElement("div", clause.explanation));
        clauses.appendChild(item);
    });

    // Laws: the name links to the official text. The link always comes from our
    // checked list on the server (services/laws.py), never from the AI.
    const relatedLaws = document.getElementById("relatedLaws");
    relatedLaws.innerHTML = "";
    (data.related_laws || []).forEach(function (law) {
        const item = makeElement("div", "", "item");
        const link = makeElement("a", law.name);
        link.href = law.url;
        link.target = "_blank";     // open in a new tab
        link.rel = "noopener";
        const title = makeElement("strong");
        title.appendChild(link);
        item.appendChild(title);
        if (law.clause) item.appendChild(makeElement("div", "About: " + law.clause, "small-note"));
        item.appendChild(makeElement("div", law.why));
        relatedLaws.appendChild(item);
    });
    if (relatedLaws.children.length === 0) {
        relatedLaws.textContent = "No laws from our list clearly match this document.";
    }

    answers.innerHTML = "";   // old answers belong to the old document
    clearError(askError);
    results.hidden = false;
}

// ---------- 4. Upload the PDF and get the explanation ----------
uploadForm.addEventListener("submit", async function (event) {
    event.preventDefault();   // stop the browser's normal page reload

    clearError(errorBox);
    results.hidden = true;
    analyzeBtn.disabled = true;
    analyzeBtn.textContent = "Reading the document... (up to a minute)";

    try {
        // FormData collects the file input (name="file") - the same field FastAPI reads
        const response = await fetch("/analyze", { method: "POST", body: new FormData(uploadForm) });

        if (!response.ok) {
            showError(errorBox, await response.text());   // the backend's error message
            return;
        }

        const data = await response.json();
        documentText = data.document_text;
        showResults(data);
    } catch (error) {
        showError(errorBox, "Could not reach the server: " + error.message);
    } finally {
        analyzeBtn.disabled = false;
        analyzeBtn.textContent = "Explain this document";
    }
});

// ---------- 5. Ask a question about the document ----------
askForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    const question = questionInput.value.trim();
    if (!question) return;

    clearError(askError);
    askBtn.disabled = true;
    askBtn.textContent = "Thinking...";

    try {
        const response = await fetch("/ask", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ document_text: documentText, question: question }),
        });

        if (!response.ok) {
            showError(askError, await response.text());
            return;
        }

        const data = await response.json();

        // Newest answer on top
        const item = makeElement("div", "", "item");
        item.appendChild(makeElement("strong", "Q: " + question));
        item.appendChild(makeElement("p", data.answer));
        answers.prepend(item);
        questionInput.value = "";
    } catch (error) {
        showError(askError, "Could not reach the server: " + error.message);
    } finally {
        askBtn.disabled = false;
        askBtn.textContent = "Ask";
    }
});
