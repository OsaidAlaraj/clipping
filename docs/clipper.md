# The clipper: send a campaign page to ClipMind (spine step 1)

One click on the campaign page sends its **text and its real links** (label, address, block of the page) to ClipMind. ClipMind reads the rules and shows the review screen. Nothing is stored in the extension, and no password or token is read or sent: the extension only opens your already signed-in `http://localhost:3000/new` and hands the page to it with a browser message.

## Why links travel separately
Copying a page as text loses every link address. The footage, the reference zip and the example clips exist only as addresses. The extension sends them next to the text; the server keeps the Reference-materials links (zip, footage, examples, logo and guideline links) and drops images, icons, menu entries and social handles.

## Install on Chrome (once, about two minutes)
1. Open `chrome://extensions`.
2. Switch **Developer mode** on (top right).
3. Press **Load unpacked** and choose the folder `L:\Projects\Clipping\clipper\chrome`.
4. Press the puzzle icon in Chrome's toolbar and pin **Send to ClipMind**.

## Use
1. Sign in to ClipMind once as usual (the app on port 3000 must be running).
2. Open the campaign page (for example on Content Rewards), wait until it has loaded, press **Send to ClipMind**.
3. A ClipMind tab opens on **New** with the brief filled in. Press the read button, check the review, confirm. Adding and starting the campaign is the approval.

If your ClipMind address is not `http://localhost:3000`, change `APP` in `clipper/chrome/popup.js` and the address in `manifest.json` (`host_permissions`), then press the reload arrow on `chrome://extensions`.

## What the server does with it
`POST /api/campaigns/spec` takes `brief_text` plus `links: [{label, href, section}]`. Each label found in the text becomes `[label](href)`, the rest are listed under "Reference materials", then the normal reader runs. Tracking parameters (`utm_*`, `fbclid`...) are removed; the rest of an address stays exact.

## iPhone
See `docs/clipper-iphone.md`.
