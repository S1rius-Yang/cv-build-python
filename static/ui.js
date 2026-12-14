// Small pieces every profile page uses: the message box and a confirm dialog.

// One message box above the page content. kind: error, success, info, warning.
function showMessage(text, kind = "error") {
  const box = document.getElementById("pageMessage");
  if (!box) return;
  box.textContent = text;
  box.className = `message ${kind}`;
  box.hidden = !text;
  if (text && kind === "error") box.scrollIntoView({ block: "nearest", behavior: "smooth" });
}

// In-page replacement for confirm(). Resolves true when the user confirms.
function confirmDialog({ title, message, confirmLabel = "Delete" }) {
  return new Promise((resolve) => {
    const dialog = document.createElement("dialog");
    dialog.className = "confirm-dialog";

    const heading = document.createElement("h3");
    heading.textContent = title;
    const body = document.createElement("p");
    body.textContent = message;

    const cancel = document.createElement("button");
    cancel.type = "button";
    cancel.className = "btn";
    cancel.textContent = "Cancel";
    const confirm = document.createElement("button");
    confirm.type = "button";
    confirm.className = "btn danger solid";
    confirm.dataset.confirm = "";
    confirm.textContent = confirmLabel;
    const actions = document.createElement("div");
    actions.className = "dialog-actions";
    actions.append(cancel, confirm);

    dialog.append(heading, body, actions);
    document.body.appendChild(dialog);

    cancel.addEventListener("click", () => dialog.close("cancel"));
    confirm.addEventListener("click", () => dialog.close("confirm"));
    // Esc closes with an empty return value, which counts as cancel.
    dialog.addEventListener("close", () => {
      dialog.remove();
      resolve(dialog.returnValue === "confirm");
    });
    dialog.showModal();
    cancel.focus();  // the safe choice is the default
  });
}
