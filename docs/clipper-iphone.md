# iPhone: send a campaign page from Safari to ClipMind

## What I chose, and why
The Shortcut reads the page in Safari, builds one small JSON (`text`, `links`, `url`, `title`), encodes it and **opens ClipMind with the payload in the address fragment**: `https://<your-clipmind>/new#clip=<base64url JSON>`.
- **Why not the clipboard:** the owner would have to paste by hand, and the clipboard keeps the page text readable by every app.
- **Why the fragment:** it is never sent to any server (only the page's own script sees it), nothing is stored, and ClipMind removes it from the address bar right after reading. Safari accepts addresses far longer than a campaign page needs.
- **Limit:** the Shortcut cuts the text to **60,000 characters** and the links to 200 so the address stays small. A longer page loses its tail, never its links.
- ClipMind must be reachable from the phone: use your Tailscale address (the one in `CLIPPING_PUBLIC_ORIGIN`), not `localhost`.

## Build the Shortcut (once, about five minutes)
Open the Shortcuts app, **+** new shortcut, name it **Send to ClipMind**. Tap the (i) icon and switch on **Show in Share Sheet**, accepting **Safari web pages**. Add these actions in order:
1. **Run JavaScript on Web Page** (input: Shortcut Input). Paste:
```js
const clean = t => (t || "").replace(/\s+/g, " ").trim();
const links = [], seen = new Set();
for (const a of document.querySelectorAll("a[href]")) {
  if (!/^https?:/i.test(a.href) || seen.has(a.href)) continue;
  seen.add(a.href);
  links.push({ label: clean(a.innerText) || clean(a.getAttribute("aria-label")), href: a.href, section: "" });
}
const clip = { text: document.body.innerText.slice(0, 60000), links: links.slice(0, 200), url: location.href, title: document.title };
const bytes = new TextEncoder().encode(JSON.stringify(clip));
let bin = ""; bytes.forEach(b => bin += String.fromCharCode(b));
completion(btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, ""));
```
2. **Text**: `https://YOUR-CLIPMIND-ADDRESS/new#clip=` followed by the *JavaScript Result* variable.
3. **Open URLs** with that text.

## Use
In Safari, on the campaign page: Share button, **Send to ClipMind**. ClipMind opens on **New** with the brief filled in; press the read button, check, confirm. You must be signed in to ClipMind on the phone once.

## Not verified
The Shortcut was written from the documented behavior of Shortcuts and Safari; I could not run an iPhone here. Test with one real campaign page and tell me if the address is refused.
