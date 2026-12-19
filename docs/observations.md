# SUST-RAG: Observations Log

A running record of what was tried, what happened, and what was decided.
Every entry is real evidence for the final report. Add an entry whenever
something surprising happens: a failure, a bug, a comparison, a design decision.

Entry format: ID | Date | Area | What happened | Evidence | Decision | Use in report

---

## OCR and document reading

### O-01 | OCR engine
- **What happened:** The Gemini API returned 403 PERMISSION_DENIED ("free tier is
  not available for this project") on the first OCR request.
- **Decision:** Used Tesseract (local, free, Bangla + English) instead. No paid
  service is used in this project.
- **Report:** Limitation of depending on free cloud AI tiers; reason for a local OCR.

### O-02 | OCR on the English exam routine
- **What happened:** Raw Tesseract output lost the whole title block ("Revised",
  session, room, notice date) and produced a garbage duplicate table row
  and misread "iict" as "jict".
- **Fix:** Preprocessing (grayscale, autocontrast, upscale to 2000 px width).
  After it, all four layout modes recovered the title block and the date.
- **Comparison of page layout modes (psm):** mode 3 kept all four dates and
  times and was chosen as default; mode 6 had the cleanest header but dropped one
  time; mode 11 lost most dates and times in the table.
- **Report:** Preprocessing matters more than engine tuning; table rows remain
  unreliable.

### O-03 | OCR on the Bangla fee notice
- **Worked:** Heading, memo number, notice date, main paragraph, amounts
  (20000, 2500, 22500), fines (500, 1000) and the biller ID.
- **Failed:** The table lost its structure, so the fee-to-session mapping was
  scrambled. Words were broken (e.g. "মার্্টাস" for "মাস্টার্স"). The payment steps
  were damaged ("*322#" read as "ভাযাল *322%1"). Digits stay in Bangla numerals.
- **Decision:** Keep OCR for paragraphs, but (a) the admin must review and correct
  the text before approval, (b) tables and routines should be entered as
  structured rows, (c) digits are normalised to ASCII by our own code.
- **Report:** Core reason for the admin review step and for the structured-data
  path (Text-to-SQL).

### O-04 | Verification risk
- The bank account number and amounts in a fee notice must be checked digit by
  digit by a human. A single OCR error there would mislead students about where
  to send money.

---

## Document identity and versioning

### O-05 | File names are unreliable
- **What happened:** Notices are posted with reused names (the same "exam routine"
  name for different years).
- **Decision:** Identity comes from content (title, program, semester, session),
  confirmed by the admin. File names are display-only. Exact duplicates are
  caught by a SHA-256 file hash, whatever the name.
- **Key distinction:** "Exam routine 2026" and "Exam routine 2027" are different
  documents, not versions. Only a revision of the SAME notice supersedes an
  older version.
- **Report:** Design of documents vs document_versions.

### O-06 | Session extraction bug
- **What happened:** The fee notice applies to two sessions (2024-2025 and
  2023-2024). The first version of the code returned only the first one it saw
  (2023-2024), which looked plausible but was misleading.
- **Fix:** If a notice mentions more than one distinct session, the field is left
  empty for the admin to fill.
- **Lesson:** A confidently wrong value is worse than an empty one.

---

## Language models (answer generation)

### O-07 | Groq model availability and comparison
- **What happened:** The planned Llama model was not available on the free
  account (404). Available text models included openai/gpt-oss-120b and
  qwen/qwen3.8-27b.
- **Test (4-line notice, 2 questions, English + Bangla):** both models got both
  dates right and answered Bangla questions in Bangla. Qwen added "বিকাল"
  (afternoon) to a time the notice gave only as 5.30-08.30. gpt-oss gave only the
  date, with no time.
- **Decision:** Default is openai/gpt-oss-120b. Model name is kept in .env.
- **Report:** Candidate for the faithfulness evaluation (unsupported additions).

---

## Retrieval

### O-08 | Embedding model comparison (5 chunks, 7 questions)
| Check | multilingual-e5-small | bge-m3 |
|---|---|---|
| English question, English notice | correct | correct |
| Bangla question, English notice | wrong (fee chunks) | correct |
| Unanswerable question (weather) | scores 0.79, as high as real matches | scores 0.37, below real matches (0.50-0.63) |
- **Decision:** bge-m3 (1024 dimensions), run locally.
- **Limit:** Tiny test set; the real evaluation will be larger.
- **Report:** Model selection table.

### O-09 | Abstention threshold
- Real matches scored about 0.50-0.63; unanswerable questions scored 0.36-0.37.
- Starting cutoff: 0.42. This is a guess from about 8 data points and must be
  tuned on the evaluation question set.

### O-10 | Fee table split across chunks
- The fee list for three sessions was split over two chunks, so one question
  cannot see all fees at once.
- **Direction:** Structured fee rows in the database for Text-to-SQL.

### O-11 | Plain vector search ranking miss
- For "What is the fee for session 2024-2025?" the correct chunk ranked THIRD
  (score 0.504), behind the late-fee chunk (0.518) and the payment-steps chunk
  (0.511). The answer was only correct because 4 chunks were given to the LLM.
- **Report:** Motivating example for hybrid retrieval (BM25 + vectors) and
  re-ranking; to be measured against the plain-vector baseline.

---

## End-to-end answers (/ask)

### O-12 | First end-to-end test, 5 questions
- **Correct:** Late fee (500 and 1000 TK, cited); fee for session 2024-2025
  (20,000 TK); two unanswerable questions abstained at the score layer
  (0.367 and 0.373) without calling the LLM.
- **Problem 1 (unsupported detail):** For the Bangla question about the Machine
  Learning exam the model wrote "সকাল" (morning). The notice gives no am/pm,
  and a 5:30 morning exam is unlikely. This is an unsupported claim that is
  probably wrong.
- **Problem 2 (citation format):** The model wrote 【1】 (wide brackets) instead
  of [1], so the citation check failed (cited = false) and all sources were returned.
- **Problem 3 (language):** An English question about a Bangla notice was answered
  in Bangla.
- **Fixes:** Prompt rule "do not add morning/afternoon/AM/PM"; citation parser
  accepts several bracket styles and Bangla digits; the answer language is now
  detected from the question and stated explicitly in the prompt.
- **Report:** Example of faithfulness failure, and why answer verification exists.

---

### O-13 | Table-like documents (course registration list)
- **What happened:** A scanned student registration list (38 rows, 5 courses
  each) was uploaded and approved. Questions "registration number of <student>"
  and "how many students registered" returned not-found (best score below 0.5).
- **Causes:** (1) lookup by name needs keyword matching, not semantic search;
  (2) counting needs aggregation over rows, which retrieval cannot do;
  (3) OCR splits table cells (registration numbers were printed over two lines).
- **Decision:** Route table-like questions to a structured database (Text-to-SQL)
  fed by admin-confirmed rows; add BM25 for exact-name lookups.
- **Privacy:** The document holds personal data; removed from the demo database,
  and fake names are used in all shared material. Student-level data needs login
  and role-based rules.
- **Report:** Motivating example for the query router and for hybrid retrieval.


---

## Open questions to answer with experiments

- Does hybrid retrieval (BM25 + vectors + re-ranking) beat plain vector search
  on a larger question set? Metrics: Precision, Recall, MRR, nDCG.
- How often does each LLM add unsupported details? (gpt-oss-120b vs qwen)
- What abstention threshold works best (answerable vs unanswerable questions)?
- How accurate is revision detection ("Revised" hints, similarity)?
- How accurate are manual vs OCR-based extractions of dates and fees?

---

## New entry template

### O-XX | Area
- **What happened:**
- **Evidence (question, score, output, error):**
- **Decision / fix:**
- **Use in report:**