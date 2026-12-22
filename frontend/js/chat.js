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
    el("p", { class: "muted" },
       "Searching the notices… (the first question can take a minute while the model loads)")
  );
  try {
    const data = await sendJson("POST", "/ask", { question });
    render(data, question);
  } catch (error) {
    result.replaceChildren(el("p", { class: "error" }, error.message));
  } finally {
    button.disabled = false;
  }
}

// Turn the answer text into page elements:
//   [2]        becomes a button that jumps to source 2
//   **bold**   becomes bold text
// Everything else stays plain text (never parsed as HTML).
function renderAnswerText(text) {
  const parts = text.split(/(\[\d+\]|\*\*[^*]+\*\*)/g);
  return parts.map((part) => {
    const cite = part.match(/^\[(\d+)\]$/);
    if (cite) {
      return el("button", { type: "button", class: "cite",
                            "aria-label": "Source " + cite[1],
                            onclick: () => showSource(cite[1]) }, cite[1]);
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

function render(data, question) {
  const answered = !data.abstained;
  const count = data.sources.length;

  // Left side: the question, the answer and the trust line.
  const answerCard = el(
    "section",
    { class: "card " + (answered ? "answered" : "abstained") },
    el("span", { class: "badge " + (answered ? "approved" : "draft") },
       answered ? "Answer" : "Not found"),
    el("p", { class: "q" }, question),
    el("p", { class: "answer" }, renderAnswerText(data.answer)),
    !answered && REASONS[data.abstain_reason]
      ? el("p", { class: "muted" }, REASONS[data.abstain_reason]) : null,
    el("div", { class: "trust" },
      answered
        ? el("span", {}, el("b", {}, "Grounded"),
             ` in ${count} approved ${count === 1 ? "source" : "sources"}`)
        : null,
      data.top_score !== null
        ? el("span", {}, "Best match ", el("b", {}, String(data.top_score)))
        : null)
  );

  // Right side: one card per source, open by default.
  const sourceCards = data.sources.map((s) =>
    el("details", { class: "source", id: "source-" + s.number, open: true },
      el("summary", {}, el("span", { class: "n" }, s.number), s.title),
      el("p", { class: "muted small" },
         `Version ${s.version_number}` +
         (s.notice_date ? ` · notice date ${s.notice_date}` : "") +
         ` · match ${s.score}`),
      el("pre", {}, s.text))
  );

  result.replaceChildren(
    el("div", { class: "results" + (count ? "" : " single") },
      answerCard,
      count ? el("aside", {}, el("h2", { class: "serif" }, "Sources"), ...sourceCards) : null),
    el("p", { class: "note" },
       "If the notices do not contain the answer, you will see a clear “Not found” and never a guess.")
  );
}

