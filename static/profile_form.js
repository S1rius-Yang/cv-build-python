// Profile form: create a profile, or open, edit and delete a saved one.
(function () {
  const form = document.getElementById("profileForm");
  const profileId = form.dataset.profileId || null;
  const status = document.getElementById("formStatus");
  const lists = {
    education: document.getElementById("educationList"),
    experience: document.getElementById("experienceList"),
  };
  const entryNames = { education: "Education", experience: "Experience" };

  // ---- entries ----
  function addEntry(listName, values = {}) {
    const template = document.getElementById(`${listName}Template`);
    const entry = template.content.firstElementChild.cloneNode(true);
    entry.querySelectorAll("[data-key]").forEach((input) => {
      input.value = values[input.dataset.key] || "";
    });
    entry.querySelector(".remove").addEventListener("click", () => {
      entry.remove();
      entriesChanged(listName);
    });
    entry.querySelector(".move-up").addEventListener("click", (event) => {
      if (entry.previousElementSibling) entry.previousElementSibling.before(entry);
      entriesChanged(listName);
      event.currentTarget.focus();
    });
    entry.querySelector(".move-down").addEventListener("click", (event) => {
      if (entry.nextElementSibling) entry.nextElementSibling.after(entry);
      entriesChanged(listName);
      event.currentTarget.focus();
    });
    lists[listName].appendChild(entry);
    renumber(listName);
    return entry;
  }

  function renumber(listName) {
    const entries = [...lists[listName].children];
    entries.forEach((entry, i) => {
      entry.querySelector(".entry-title").textContent = `${entryNames[listName]} ${i + 1}`;
      entry.querySelector(".move-up").disabled = i === 0;
      entry.querySelector(".move-down").disabled = i === entries.length - 1;
    });
  }

  function entriesChanged(listName) {
    renumber(listName);
    // Errors are tied to entry positions, which have just shifted.
    clearErrors();
    updateStatus();
  }

  function readEntries(listName) {
    return [...lists[listName].children].map((entry) => {
      const item = {};
      entry.querySelectorAll("[data-key]").forEach((input) => {
        item[input.dataset.key] = input.value.trim();
      });
      return item;
    });
  }

  // ---- dates ----
  const MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"];

  // Accept the ways people usually type a month ("9/2023", "2023/09",
  // "Sep 2023") and turn them into YYYY-MM. Anything else is left as typed
  // for the server to report.
  function normalizeMonth(text) {
    const value = text.trim();
    let year, month;
    let m;
    if ((m = value.match(/^(\d{4})[-/. ](\d{1,2})$/))) {
      [, year, month] = m;
    } else if ((m = value.match(/^(\d{1,2})[-/. ](\d{4})$/))) {
      [, month, year] = m;
    } else if ((m = value.match(/^([A-Za-z]{3,9})\.?,? (\d{4})$/))) {
      month = MONTHS.indexOf(m[1].slice(0, 3).toLowerCase()) + 1;
      year = m[2];
    } else {
      return value;
    }
    month = Number(month);
    if (month < 1 || month > 12) return value;
    return `${year}-${String(month).padStart(2, "0")}`;
  }

  form.addEventListener("focusout", (event) => {
    if (event.target.matches("[data-month]")) {
      event.target.value = normalizeMonth(event.target.value);
      updateStatus();
    }
  });

  // ---- skills ----
  const skillsBox = document.getElementById("skillsBox");
  const skillInput = document.getElementById("skillInput");
  let skills = [];

  function renderSkills() {
    skillsBox.querySelectorAll(".chip").forEach((chip) => chip.remove());
    skills.forEach((skill, i) => {
      const chip = document.createElement("span");
      chip.className = "chip";
      chip.append(skill);
      const remove = document.createElement("button");
      remove.type = "button";
      remove.textContent = "✕";
      remove.setAttribute("aria-label", `Remove ${skill}`);
      remove.addEventListener("click", () => {
        skills.splice(i, 1);
        renderSkills();
        updateStatus();
        skillInput.focus();
      });
      chip.appendChild(remove);
      skillInput.before(chip);
    });
    skillInput.placeholder = skills.length ? "" : "Python";
  }

  // Move whatever is typed in the box into the list.
  function commitSkillText() {
    const typed = skillInput.value.split(",").map((s) => s.trim()).filter(Boolean);
    skillInput.value = "";
    if (!typed.length) return;
    for (const skill of typed) {
      if (!skills.some((s) => s.toLowerCase() === skill.toLowerCase())) skills.push(skill);
    }
    renderSkills();
  }

  skillInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();  // Enter adds a skill, it does not submit the form
      commitSkillText();
      updateStatus();
    } else if (event.key === "Backspace" && !skillInput.value && skills.length) {
      skills.pop();
      renderSkills();
      updateStatus();
    }
  });
  skillInput.addEventListener("input", () => {
    if (skillInput.value.includes(",")) commitSkillText();
  });
  skillInput.addEventListener("blur", commitSkillText);
  skillsBox.addEventListener("click", (event) => {
    if (event.target === skillsBox) skillInput.focus();
  });

  // ---- form <-> profile JSON (docs/profile-json.md) ----
  function field(name) {
    return form.querySelector(`[data-field="${name}"]`);
  }

  function fillForm(profile) {
    for (const name of ["full_name", "email", "phone"]) {
      field(name).value = profile[name] || "";
    }
    skills = [...(profile.skills || [])];
    skillInput.value = "";
    renderSkills();
    for (const listName of Object.keys(lists)) {
      lists[listName].replaceChildren();
      (profile[listName] || []).forEach((item) => addEntry(listName, item));
    }
  }

  function readForm() {
    const pending = skillInput.value.split(",").map((s) => s.trim()).filter(Boolean);
    return {
      full_name: field("full_name").value.trim(),
      email: field("email").value.trim(),
      phone: field("phone").value.trim(),
      education: readEntries("education"),
      experience: readEntries("experience"),
      skills: [...skills, ...pending],
    };
  }

  // ---- unsaved changes ----
  let savedState = "";
  let leaving = false;  // set when we navigate on purpose

  function markSaved() {
    savedState = JSON.stringify(readForm());
    updateStatus();
  }

  function isDirty() {
    return JSON.stringify(readForm()) !== savedState;
  }

  function updateStatus(text) {
    if (text !== undefined) {
      status.textContent = text;
    } else if (isDirty()) {
      status.textContent = "Unsaved changes";
    } else {
      status.textContent = profileId ? "All changes saved" : "";
    }
    status.classList.toggle("dirty", text === undefined && isDirty());
  }

  form.addEventListener("input", (event) => {
    // The user is fixing this field, so its error no longer applies.
    const input = event.target;
    if (input.classList.contains("invalid")) {
      input.classList.remove("invalid");
      input.removeAttribute("aria-invalid");
      const note = input.nextElementSibling;
      if (note && note.classList.contains("field-error")) note.remove();
    }
    updateStatus();
  });

  window.addEventListener("beforeunload", (event) => {
    if (!leaving && isDirty()) event.preventDefault();
  });

  function leaveTo(url) {
    leaving = true;
    window.location.assign(url);
  }

  // ---- validation errors ----
  function clearErrors() {
    form.querySelectorAll(".field-error").forEach((el) => el.remove());
    form.querySelectorAll(".invalid").forEach((el) => {
      el.classList.remove("invalid");
      el.removeAttribute("aria-invalid");
    });
  }

  // "email" -> the email input; "education[1].end_date" -> that input in the
  // second education entry. Returns null for a path the form doesn't have.
  function inputForPath(path) {
    const inList = path.match(/^(\w+)\[(\d+)\]\.(\w+)$/);
    if (inList) {
      const [, listName, index, key] = inList;
      const entry = lists[listName] && lists[listName].children[Number(index)];
      return entry ? entry.querySelector(`[data-key="${key}"]`) : null;
    }
    return field(path);
  }

  function showErrors(fields) {
    clearErrors();
    const unplaced = [];
    let first = null;
    let placed = 0;
    for (const [path, message] of Object.entries(fields)) {
      const input = inputForPath(path);
      if (!input) {
        unplaced.push(`${path}: ${message}`);
        continue;
      }
      placed += 1;
      input.classList.add("invalid");
      input.setAttribute("aria-invalid", "true");
      const note = document.createElement("span");
      note.className = "field-error";
      note.textContent = message;
      input.insertAdjacentElement("afterend", note);
      // The first one in page order, not in the order the server listed them.
      if (!first || (input.compareDocumentPosition(first) & Node.DOCUMENT_POSITION_FOLLOWING)) {
        first = input;
      }
    }
    const summary = placed === 1
      ? "1 field needs fixing before this can be saved."
      : `${placed} fields need fixing before this can be saved.`;
    showMessage([placed ? summary : "This profile could not be saved.", ...unplaced].join(" "));
    if (first) {
      first.focus({ preventScroll: true });
      first.scrollIntoView({ block: "center", behavior: "smooth" });
    }
  }

  // ---- save ----
  // Returns the saved profile, or null when the save failed. On failure the
  // form keeps everything the user typed.
  async function save() {
    commitSkillText();
    const profile = readForm();
    setBusy(true);
    updateStatus("Saving…");
    try {
      const saved = profileId
        ? await ProfilesApi.update(profileId, profile)
        : await ProfilesApi.create(profile);
      clearErrors();
      return saved;
    } catch (err) {
      if (err.status === 422) {
        showErrors(err.fields);
      } else if (err.status === 404) {
        showMessage("This profile no longer exists. It may have been deleted.");
      } else {
        showMessage(`Could not save the profile: ${err.message}`);
      }
      updateStatus();
      return null;
    } finally {
      setBusy(false);
    }
  }

  function setBusy(busy) {
    form.querySelectorAll(".form-actions button").forEach((b) => { b.disabled = busy; });
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const saved = await save();
    if (!saved) return;
    if (profileId) {
      fillForm(saved);
      markSaved();
      showMessage("Profile saved.", "success");
    } else {
      // Continue on the saved profile's own page, where the CV buttons are.
      sessionStorage.setItem("profileFormFlash", "Profile created.");
      leaveTo(`/profiles/${saved.id}`);
    }
  });

  form.querySelectorAll("[data-add]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const entry = addEntry(btn.dataset.add);
      entry.querySelector("[data-key]").focus();
      updateStatus();
    });
  });

  // ---- buttons that only exist for a saved profile ----
  // The CV is built from the saved profile, so both CV buttons save first.
  const previewBtn = document.getElementById("previewBtn");
  if (previewBtn) {
    previewBtn.addEventListener("click", async () => {
      if (await save()) leaveTo(`/profiles/${profileId}/cv`);
    });
  }

  const downloadBtn = document.getElementById("downloadBtn");
  if (downloadBtn) {
    downloadBtn.addEventListener("click", async () => {
      const saved = await save();
      if (!saved) return;
      fillForm(saved);
      markSaved();
      setBusy(true);
      updateStatus("Generating the CV…");
      showMessage("");
      try {
        await Documents.download(`/profiles/${profileId}/cv`);
        showMessage("Profile saved. The Word file is downloading.", "success");
      } catch (err) {
        showMessage(`Could not generate the CV: ${err.message}`);
      } finally {
        setBusy(false);
        updateStatus();
      }
    });
  }

  const deleteBtn = document.getElementById("deleteBtn");
  if (deleteBtn) {
    deleteBtn.addEventListener("click", async () => {
      const name = field("full_name").value.trim() || "this profile";
      const ok = await confirmDialog({
        title: `Delete ${name}?`,
        message: "The profile and its details will be removed. This cannot be undone.",
      });
      if (!ok) return;
      try {
        await ProfilesApi.remove(profileId);
      } catch (err) {
        if (err.status !== 404) {
          showMessage(`Could not delete the profile: ${err.message}`);
          return;
        }
      }
      sessionStorage.setItem("profileFlash", `Deleted ${name}.`);
      leaveTo("/");
    });
  }

  // ---- start ----
  async function start() {
    if (!profileId) {
      addEntry("education");
      addEntry("experience");
      markSaved();
      field("full_name").focus();
      return;
    }
    setBusy(true);
    try {
      const profile = await ProfilesApi.get(profileId);
      fillForm(profile);
      markSaved();
      setBusy(false);
      document.getElementById("formTitle").textContent = profile.full_name || "Edit profile";
      const flash = sessionStorage.getItem("profileFormFlash");
      if (flash) {
        sessionStorage.removeItem("profileFormFlash");
        showMessage(flash, "success");
      }
    } catch (err) {
      // Leave the buttons off: there is nothing to save or delete.
      form.hidden = true;
      showMessage(err.status === 404
        ? "This profile does not exist. It may have been deleted."
        : `Could not load the profile: ${err.message}`);
    }
  }
  start();
})();
