
const DOC_TYPES = ["notice", "routine", "fee_notice", "syllabus", "regulation", "other"];

const listEl = document.getElementById("version-list");
const filterEl = document.getElementById("status-filter");
const detailEl = document.getElementById("detail");
const fileInput = document.getElementById("file-input");
const uploadButton = document.getElementById("upload-button");
const uploadStatus = document.getElementById("upload-status");

let selectedId = null; // which version is open on the right

function setStatus(node, message, isError = false) {
  node.textContent = message;
  node.className = "status" + (isError ? " error" : "");
}

// ---------- left side: upload and list ----------

async function loadList() {
  try {
    const query = filterEl.value ? `?status=${filterEl.value}` : "";
    const versions = await api("/documents/versions" + query);
    listEl.replaceChildren(
      ...(versions.length
        ? versions.map(renderListItem)
        : [el("li", { class: "muted" }, "Nothing here.")])
    );
  } catch (error) {
    listEl.replaceChildren(el("li", { class: "error" }, error.message));
  }
}

function renderListItem(v) {
  return el(
    "li",
    { class: "item" + (v.id === selectedId ? " selected" : ""),
      onclick: () => selectVersion(v.id) },
    el("strong", {}, v.title),
    el("div", { class: "meta" },
       `#${v.id} · v${v.version_number} · `,
       el("span", { class: "badge " + v.status }, v.status),
       v.notice_date ? ` · ${v.notice_date}` : "")
  );
}

filterEl.addEventListener("change", loadList);

uploadButton.addEventListener("click", async () => {
  const file = fileInput.files[0];
  if (!file) return setStatus(uploadStatus, "Choose a file first.", true);
  setStatus(uploadStatus, "Uploading and reading the file (OCR takes a few seconds)…");
  uploadButton.disabled = true;
  try {
    const formData = new FormData(); // the browser sets the right headers itself
    formData.append("file", file);
    const result = await api("/documents/upload", { method: "POST", body: formData });
    setStatus(uploadStatus, `Uploaded as draft #${result.version_id}. Review it on the right.`);
    fileInput.value = "";
    filterEl.value = "draft";
    await selectVersion(result.version_id);
  } catch (error) {
    setStatus(uploadStatus, error.message, true);
  } finally {
    uploadButton.disabled = false;
  }
});

// ---------- right side: review one version ----------

async function selectVersion(id) {
  selectedId = id;
  try {
    const version = await api(`/documents/versions/${id}`);
    const approved = await api("/documents/versions?status=approved");
    renderDetail(version, approved.filter((a) => a.id !== version.id));
    await loadList(); // refresh the highlight
  } catch (error) {
    detailEl.replaceChildren(el("p", { class: "error" }, error.message));
  }
}

function field(label, input) {
  return el("label", { class: "field" }, el("span", {}, label), input);
}

function renderDetail(v, approvedVersions) {
  const isDraft = v.status === "draft";
  const fileUrl = `${API_BASE}/documents/versions/${v.id}/file`;
  const isPdf = (v.original_filename || "").toLowerCase().endsWith(".pdf");

  // The original scan, shown next to the text so the admin can compare.
  const preview = isPdf
    ? el("iframe", { class: "preview", src: fileUrl })
    : el("img", { class: "preview", src: fileUrl, alt: "Original notice" });

  // Form inputs (disabled unless the version is a draft).
  const title = el("input", { type: "text", value: v.title, disabled: !isDraft });
  const docType = el("select", { disabled: !isDraft },
    DOC_TYPES.map((t) => el("option", { value: t, selected: t === v.doc_type }, t)));
  const program = el("input", { type: "text", value: v.program, disabled: !isDraft });
  const session = el("input", { type: "text", value: v.session, disabled: !isDraft,
                                placeholder: "e.g. 2024-2025" });
  const semester = el("input", { type: "text", value: v.semester, disabled: !isDraft,
                                 placeholder: "e.g. M2" });
  const noticeDate = el("input", { type: "date", value: v.notice_date, disabled: !isDraft });
  const memo = el("input", { type: "text", value: v.memo_number, disabled: !isDraft });
  const revised = el("input", { type: "checkbox", checked: v.marked_revised, disabled: !isDraft });
  // If no reviewed text exists yet, start from the raw OCR text.
  const approvedText = el("textarea", { rows: 14, disabled: !isDraft },
    v.approved_text ?? v.raw_text ?? "");
  const rawText = el("textarea", { rows: 6, readonly: true }, v.raw_text ?? "");

  const revision = el("select", {},
    el("option", { value: "" }, "New document (not a revision)"),
    approvedVersions.map((a) =>
      el("option", { value: a.id }, `Revision of #${a.id} · ${a.title} · v${a.version_number}`)));

  // Safety check before approving: dates and amounts must be verified by a person.
  const checked = el("input", { type: "checkbox", onchange: () => {
    approveButton.disabled = !checked.checked;
  } });
  const message = el("p", { class: "status" });

  const saveButton = el("button", { type: "button", onclick: () => save(false) }, "Save changes");
  const approveButton = el("button", { type: "button", class: "primary", disabled: true,
                                       onclick: () => save(true) }, "Approve and index");
  const deleteButton = el("button", { type: "button", class: "danger", onclick: remove }, "Delete draft");

  // Collect the form values; empty text boxes become null.
  const blank = (input) => (input.value.trim() === "" ? null : input.value.trim());
  const payload = () => ({
    title: title.value.trim(),
    doc_type: docType.value,
    program: blank(program),
    session: blank(session),
    semester: blank(semester),
    notice_date: noticeDate.value || null,
    memo_number: blank(memo),
    marked_revised: revised.checked,
    approved_text: approvedText.value,
  });

  async function save(thenApprove) {
    const buttons = [saveButton, approveButton, deleteButton];
    buttons.forEach((b) => (b.disabled = true));
    setStatus(message, thenApprove
      ? "Approving… the first approval loads the embedding model and can take a minute."
      : "Saving…");
    try {
      await sendJson("PATCH", `/documents/versions/${v.id}`, payload());
      if (thenApprove) {
        await sendJson("POST", `/documents/versions/${v.id}/approve`, {
          supersedes_version_id: revision.value ? Number(revision.value) : null,
        });
        filterEl.value = "approved";
      }
      await selectVersion(v.id);
    } catch (error) {
      setStatus(message, error.message, true);
      saveButton.disabled = false;
      approveButton.disabled = !checked.checked;
      deleteButton.disabled = false;
    }
  }

  async function remove() {
    if (!confirm("Delete this draft permanently?")) return;
    try {
      await api(`/documents/versions/${v.id}`, { method: "DELETE" });
      selectedId = null;
      detailEl.replaceChildren(el("p", { class: "muted" }, "Draft deleted."));
      await loadList();
    } catch (error) {
      setStatus(message, error.message, true);
    }
  }

  detailEl.replaceChildren(
    el("h2", {}, `#${v.id} `, el("span", { class: "badge " + v.status }, v.status)),
    el("div", { class: "detail-grid" },
      el("div", { class: "left" }, preview),
      el("div", { class: "right" },
        isDraft
          ? el("p", { class: "warn" },
              "Check dates, amounts and numbers against the original scan before approving.")
          : null,
        field("Title", title),
        field("Type", docType),
        field("Program", program),
        field("Session", session),
        field("Semester", semester),
        field("Notice date", noticeDate),
        field("Memo number", memo),
        el("label", { class: "check" }, revised, " Marked as revised"),
        field("Reviewed text (this is what gets searched)", approvedText),
        el("details", {}, el("summary", {}, "Raw OCR text"), rawText),
        isDraft
          ? el("div", {},
              field("Is this a revision of an earlier notice?", revision),
              el("label", { class: "check" }, checked,
                 " I checked dates, amounts and numbers against the original"),
              el("div", { class: "row" }, saveButton, approveButton, deleteButton))
          : el("p", { class: "muted" },
              "Approved and superseded versions are read-only. To correct one, upload a new version."),
        message))
  );
}

loadList();



