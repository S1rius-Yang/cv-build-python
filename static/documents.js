// Word download and PDF preview, shared by the CV and the cover letter.
// Both generate routes return { docx, pdf } (docs/api-contract.md), so each
// function only needs the route and, for the cover letter, its request body:
//
//   Documents.download("/profiles/3/cv")
//   Documents.showPreview(box, "/profiles/3/cover-letter", coverLetterBody)
const Documents = {
  // POST to a generate route. Returns { docx, pdf }; pdf is null when the
  // server could not convert the file.
  generate(path, body) {
    return apiRequest("POST", path, body);
  },

  // Generate, then save the .docx. /download sends it as an attachment, so
  // the page stays where it is.
  async download(path, body) {
    const links = await Documents.generate(path, body);
    const a = document.createElement("a");
    a.href = links.docx;
    a.download = "";
    document.body.appendChild(a);
    a.click();
    a.remove();
    return links;
  },

  // Generate, then fill `container` with the PDF and the download links.
  async showPreview(container, path, body) {
    container.replaceChildren(Documents._note(
      "Generating the document. This can take a few seconds…", "doc-loading"));
    let links;
    try {
      links = await Documents.generate(path, body);
    } catch (err) {
      const text = err.status === 422
        ? "This profile has missing or invalid fields. Edit the profile and save it first."
        : err.message;
      container.replaceChildren(Documents._note(text, "message error"));
      return null;
    }

    return Documents.render(container, links);
  },

  // Fill `container` with the PDF and the download links for a generate
  // result. Use this directly when the page handles generate errors itself.
  render(container, links) {
    // The file name is the same on every run, so stop the browser from
    // showing an older copy.
    const fresh = `?t=${Date.now()}`;
    const actions = document.createElement("div");
    actions.className = "doc-actions";
    actions.appendChild(Documents._link("Download Word (.docx)", links.docx, "btn primary"));

    const parts = [actions];
    if (links.pdf) {
      // /pdfshow/x.pdf shows the file, /download/x.pdf saves it.
      const pdfDownload = links.pdf.replace("/pdfshow/", "/download/");
      actions.appendChild(Documents._link("Download PDF", pdfDownload, "btn"));
      const frame = document.createElement("iframe");
      frame.className = "doc-frame";
      frame.title = "PDF preview";
      frame.src = links.pdf + fresh;
      parts.push(frame);
    } else {
      parts.push(Documents._note(
        "The PDF preview is not available because the server could not convert the file " +
        "(it needs Microsoft Word or LibreOffice). The Word file is ready to download.",
        "message warning"));
    }
    container.replaceChildren(...parts);
    return links;
  },

  _note(text, className = "muted") {
    const p = document.createElement("p");
    p.className = className;
    p.textContent = text;
    return p;
  },

  _link(text, href, className) {
    const a = document.createElement("a");
    a.className = className;
    a.href = href;
    a.textContent = text;
    return a;
  },
};
