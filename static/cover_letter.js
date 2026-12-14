// Cover letter form for one saved profile. It sends the employer details and
// the user's text to the cover letter generate route and reuses the shared
// download and preview code in documents.js.
(function () {
  const form = document.getElementById("coverLetterForm");
  const profileId = form.dataset.profileId;
  const route = `/profiles/${profileId}/cover-letter`;
  const box = document.getElementById("documentPreview");
  const status = document.getElementById("formStatus");
  const draftKey = `coverLetterDraft:${profileId}`;

  // ---- form <-> request body (docs/api-contract.md) ----
  function readForm() {
    const body = { paragraphs: {} };
    form.querySelectorAll("[data-field]").forEach((input) => {
      body[input.dataset.field] = input.value.trim();
    });
    form.querySelectorAll("[data-paragraph]").forEach((input) => {
      body.paragraphs[input.dataset.paragraph] = input.value.trim();
    });
    return body;
  }

  function fillForm(body) {
    form.querySelectorAll("[data-field]").forEach((input) => {
      input.value = body[input.dataset.field] || "";
    });
    form.querySelectorAll("[data-paragraph]").forEach((input) => {
      input.value = (body.paragraphs || {})[input.dataset.paragraph] || "";
    });
  }

  // Keep what was typed while the tab is open, so a trip to the profile page
  // and back does not lose the letter.
  function saveDraft() {
    try {
      sessionStorage.setItem(draftKey, JSON.stringify(readForm()));
    } catch (err) { /* storage is full or off; the form still works */ }
  }

  function loadDraft() {
    try {
      const draft = JSON.parse(sessionStorage.getItem(draftKey));
      if (draft) fillForm(draft);
    } catch (err) { /* ignore a draft that cannot be read */ }
  }

  // ---- validation errors ----
  function inputForPath(path) {
    const inParagraphs = path.match(/^paragraphs\.(\w+)$/);
    return inParagraphs
      ? form.querySelector(`[data-paragraph="${inParagraphs[1]}"]`)
      : form.querySelector(`[data-field="${path}"]`);
  }

  function clearErrors() {
    form.querySelectorAll(".field-error").forEach((el) => el.remove());
    form.querySelectorAll(".invalid").forEach((el) => {
      el.classList.remove("invalid");
      el.removeAttribute("aria-invalid");
    });
  }

  // Returns false when none of the errors belong to this form, which means
  // the saved profile itself is what failed validation.
  function showErrors(fields) {
    let first = null;
    for (const [path, message] of Object.entries(fields)) {
      const input = inputForPath(path);
      if (!input) continue;
      input.classList.add("invalid");
      input.setAttribute("aria-invalid", "true");
      const note = document.createElement("span");
      note.className = "field-error";
      note.textContent = message;
      input.insertAdjacentElement("afterend", note);
      if (!first || (input.compareDocumentPosition(first) & Node.DOCUMENT_POSITION_FOLLOWING)) {
        first = input;
      }
    }
    if (!first) return false;
    const count = form.querySelectorAll(".invalid").length;
    showMessage(count === 1
      ? "1 field needs fixing before the letter can be generated."
      : `${count} fields need fixing before the letter can be generated.`);
    first.focus({ preventScroll: true });
    first.scrollIntoView({ block: "center", behavior: "smooth" });
    return true;
  }

  form.addEventListener("input", (event) => {
    const input = event.target;
    if (input.classList.contains("invalid")) {
      input.classList.remove("invalid");
      input.removeAttribute("aria-invalid");
      const note = input.nextElementSibling;
      if (note && note.classList.contains("field-error")) note.remove();
    }
    saveDraft();
  });

  // ---- generate ----
  function setBusy(busy, text = "") {
    form.querySelectorAll(".form-actions button").forEach((b) => { b.disabled = busy; });
    status.textContent = text;
  }

  function reportError(err) {
    if (err.status === 422) {
      if (!showErrors(err.fields)) {
        showMessage("This profile has missing or invalid fields. Edit the profile and save it first.");
      }
    } else if (err.status === 404) {
      showMessage("This profile does not exist. It may have been deleted.");
    } else {
      showMessage(`Could not generate the cover letter: ${err.message}`);
    }
  }

  async function run(action) {
    clearErrors();
    showMessage("");
    setBusy(true, "Generating the cover letter…");
    try {
      await action(readForm());
    } catch (err) {
      box.replaceChildren();
      reportError(err);
    } finally {
      setBusy(false);
    }
  }

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    run(async (body) => {
      const links = await Documents.generate(route, body);
      Documents.render(box, links);
      box.scrollIntoView({ block: "start", behavior: "smooth" });
    });
  });

  document.getElementById("downloadBtn").addEventListener("click", () => {
    run(async (body) => {
      await Documents.download(route, body);
      showMessage("The Word file is downloading.", "success");
    });
  });

  // ---- start ----
  loadDraft();
  ProfilesApi.get(profileId).then((profile) => {
    document.getElementById("letterTitle").textContent = `Cover letter: ${profile.full_name}`;
  }).catch((err) => {
    form.hidden = true;
    showMessage(err.status === 404
      ? "This profile does not exist. It may have been deleted."
      : `Could not load the profile: ${err.message}`);
  });
})();
