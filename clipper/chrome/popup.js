// Send to ClipMind: read this page's visible text and its links, open ClipMind's New page, and hand the payload to that page by a
// window message. No password, token or cookie is read or stored: the ClipMind page is already signed in.
const APP = "http://localhost:3000";
const msg = (t) => { document.getElementById("msg").textContent = t; };

// Runs inside the page being clipped.
function collect() {
  const clean = (t) => (t || "").replace(/\s+/g, " ").trim();
  const heading = (el) => {   // the block a link sits in: the nearest earlier short heading-like text
    for (let n = el; n && n !== document.body; n = n.parentElement) {
      let prev = n.previousElementSibling;
      for (let i = 0; prev && i < 6; i++, prev = prev.previousElementSibling) {
        const t = clean(prev.innerText || "");
        if (t && t.length <= 40 && !prev.querySelector("a")) return t;
      }
    }
    return "";
  };
  const links = [];
  const seen = new Set();
  for (const a of document.querySelectorAll("a[href]")) {
    const href = a.href;
    if (!/^https?:/i.test(href) || seen.has(href)) continue;
    const label = clean(a.innerText) || clean(a.getAttribute("aria-label")).replace(/^(open|download)\s+/i, "");
    seen.add(href);
    links.push({ label, href, section: heading(a) });
  }
  return { text: document.body.innerText, links, url: location.href, title: document.title.replace(/\s*[|\-–].*$/, "") };
}

document.getElementById("send").addEventListener("click", async () => {
  try {
    msg("Reading the page…");
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    const [{ result }] = await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: collect });
    if (!result || !result.text.trim()) { msg("This page has no text to send."); return; }
    const target = await chrome.tabs.create({ url: `${APP}/new`, active: true });
    await new Promise((resolve) => {   // wait until the New page finished loading
      const done = (id, info) => { if (id === target.id && info.status === "complete") { chrome.tabs.onUpdated.removeListener(done); resolve(); } };
      chrome.tabs.onUpdated.addListener(done);
    });
    for (const wait of [500, 1200, 2500]) {   // the page may still be starting its screen: send again, the page takes the same text twice harmlessly
      await new Promise((r) => setTimeout(r, wait));
      await chrome.scripting.executeScript({
        target: { tabId: target.id }, args: [result],
        func: (clip) => window.postMessage({ source: "clipmind-clipper", clip }, window.location.origin),
      });
    }
    msg("Sent. Check the rules on the ClipMind tab.");
  } catch (e) {
    msg("Could not send: " + (e && e.message ? e.message : e));
  }
});
