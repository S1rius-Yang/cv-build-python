// Profile list: open, CV, cover letter, job matches, delete.
(function () {
  const rows = document.getElementById("profileRows");
  const table = document.getElementById("profileTable");
  const emptyState = document.getElementById("emptyState");
  const loading = document.getElementById("loading");
  const count = document.getElementById("profileCount");

  function button(text, className, onClick) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = className;
    b.textContent = text;
    b.addEventListener("click", () => onClick(b));
    return b;
  }

  function link(text, href, className) {
    const a = document.createElement("a");
    a.href = href;
    a.textContent = text;
    if (className) a.className = className;
    return a;
  }

  function initials(name) {
    const words = name.trim().split(/\s+/).filter(Boolean);
    const letters = words.length > 1 ? words[0][0] + words[words.length - 1][0] : (words[0] || "?")[0];
    return letters.toUpperCase();
  }

  function refresh() {
    const n = rows.children.length;
    table.hidden = n === 0;
    emptyState.hidden = n !== 0;
    count.textContent = n === 0 ? "" : `${n} saved ${n === 1 ? "profile" : "profiles"}`;
  }

  async function downloadCv(profile, btn) {
    const label = btn.textContent;
    btn.disabled = true;
    btn.textContent = "Generating…";
    showMessage("");
    try {
      await Documents.download(`/profiles/${profile.id}/cv`);
    } catch (err) {
      showMessage(err.status === 422
        ? `${profile.full_name} has missing or invalid fields. Open the profile and save it first.`
        : `Could not generate the CV: ${err.message}`);
    } finally {
      btn.disabled = false;
      btn.textContent = label;
    }
  }

  async function deleteProfile(profile, row) {
    const ok = await confirmDialog({
      title: `Delete ${profile.full_name}?`,
      message: "The profile and its details will be removed. This cannot be undone.",
    });
    if (!ok) return;
    try {
      await ProfilesApi.remove(profile.id);
    } catch (err) {
      // 404 means it is already gone, which is what the user asked for.
      if (err.status !== 404) {
        showMessage(`Could not delete the profile: ${err.message}`);
        return;
      }
    }
    row.remove();
    refresh();
    showMessage(`Deleted ${profile.full_name}.`, "success");
  }

  function renderRow(profile) {
    const row = document.createElement("tr");

    const name = document.createElement("td");
    const person = link("", `/profiles/${profile.id}`, "person");
    const avatar = document.createElement("span");
    avatar.className = "avatar";
    avatar.setAttribute("aria-hidden", "true");
    avatar.textContent = initials(profile.full_name);
    const label = document.createElement("span");
    label.textContent = profile.full_name;
    person.append(avatar, label);
    name.appendChild(person);

    const email = document.createElement("td");
    email.className = "muted";
    email.textContent = profile.email;

    const cv = document.createElement("td");
    const cvActions = document.createElement("div");
    cvActions.className = "row-actions";
    cvActions.append(
      link("Preview CV", `/profiles/${profile.id}/cv`, "btn small"),
      button("Download CV", "btn small", (b) => downloadCv(profile, b)),
      link("Cover letter", `/profiles/${profile.id}/cover-letter`, "btn small"),
      link("Job matches", `/recommendations?profile_id=${profile.id}`, "btn small"),
    );
    cv.appendChild(cvActions);

    const manage = document.createElement("td");
    const manageActions = document.createElement("div");
    manageActions.className = "row-actions end";
    manageActions.append(
      link("Edit", `/profiles/${profile.id}`, "btn small quiet"),
      button("Delete", "btn small quiet danger", () => deleteProfile(profile, row)),
    );
    manage.appendChild(manageActions);

    row.append(name, email, cv, manage);
    return row;
  }

  async function load() {
    try {
      const profiles = await ProfilesApi.list();
      rows.replaceChildren(...profiles.map(renderRow));
      refresh();
    } catch (err) {
      count.textContent = "";
      showMessage(`Could not load profiles: ${err.message}`);
    } finally {
      loading.hidden = true;
    }
  }

  // A message left by the form page (for example after a delete).
  const flash = sessionStorage.getItem("profileFlash");
  if (flash) {
    sessionStorage.removeItem("profileFlash");
    showMessage(flash, "success");
  }
  load();
})();
