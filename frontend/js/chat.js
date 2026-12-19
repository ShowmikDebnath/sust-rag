const form = document.getElementById("ask-form");
const input = document.getElementById("question");
const button = document.getElementById("ask-button");
const result = document.getElementById("result");
const examples = document.getElementById("examples");

// Clickable example questions, in both languages.
const EXAMPLES = [
  "When is the Cloud Computing exam?",
  "মেশিন লার্নিং পরীক্ষা কবে হবে?",
  "What is the late fee penalty?",
  "রকেটের মাধ্যমে ফি কীভাবে জমা দিতে হয়?",
];
for (const text of EXAMPLES) {
  examples.append(
    el("button", { type: "button", class: "chip", onclick: () => ask(text) }, text)
  );
}

form.addEventListener("submit", (event) => {
  event.preventDefault(); // stop the browser from reloading the page
  ask(input.value.trim());
});

async function ask(question) {
  if (!question) return;
  input.value = question;
  button.disabled = true;
  result.replaceChildren(
    el("p", { class: "muted" }, "Searching the notices… (the first question can take a minute while the model loads)")
  );
  try {
    const data = await sendJson("POST", "/ask", { question });
    render(data);
  } catch (error) {
    result.replaceChildren(el("p", { class: "error" }, error.message));
  } finally {
    button.disabled = false;
  }
}

// Turn the answer text into page elements:
//   [2]        becomes a button that jumps to source 2
//   **bold**   becomes bold text
// Everything else stays plain text.
function renderAnswerText(text) {
  const parts = text.split(/(\[\d+\]|\*\*[^*]+\*\*)/g);
  return parts.map((part) => {
    const cite = part.match(/^\[(\d+)\]$/);
    if (cite) {
      return el("button", { type: "button", class: "cite",
                            onclick: () => showSource(cite[1]) }, part);
    }
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return el("strong", {}, part.slice(2, -2));
    }
    return part;
  });
}

// Open and highlight one source card.
function showSource(number) {
  const card = document.getElementById("source-" + number);
  if (!card) return;
  card.open = true;
  card.scrollIntoView({ behavior: "smooth", block: "center" });
  card.classList.add("flash");
  setTimeout(() => card.classList.remove("flash"), 1500);
}

const REASONS = {
  low_score: "No approved notice matched this question closely enough.",
  model_not_found: "Related notices were found, but they do not contain the answer.",
};

function render(data) {
  const answerCard = el(
    "div",
    { class: "card " + (data.abstained ? "abstained" : "answered") },
    el("div", { class: "badge " + (data.abstained ? "superseded" : "approved") },
       data.abstained ? "Not found" : "Answer"),
    el("p", { class: "answer" }, renderAnswerText(data.answer)),
    data.abstained && REASONS[data.abstain_reason]
      ? el("p", { class: "muted" }, REASONS[data.abstain_reason]) : null,
    data.top_score !== null
      ? el("p", { class: "muted small" }, `Best match score: ${data.top_score}`) : null,
  );

  const sourceCards = data.sources.map((s) =>
    el("details", { class: "source", id: "source-" + s.number },
      el("summary", {},
        `[${s.number}] ${s.title}`,
        el("span", { class: "muted small" },
           ` · version ${s.version_number}` +
           (s.notice_date ? ` · notice date ${s.notice_date}` : "") +
           ` · score ${s.score}`)),
      el("pre", {}, s.text))
  );

  result.replaceChildren(
    answerCard,
    sourceCards.length ? el("h2", {}, "Sources") : null,
    ...sourceCards
  );
}


