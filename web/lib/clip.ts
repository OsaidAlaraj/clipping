// The browser clipper's hand-over (docs/clipper.md). The Chrome extension posts a message into the signed-in ClipMind page; the
// iPhone Shortcut opens /new#clip=<base64url JSON>. Nothing is stored and no token travels: the page is already signed in.
import { useEffect } from "react";

export type ClipLink = { label: string; href: string; section: string };
export type Clip = { text: string; links: ClipLink[]; url: string; title: string };

const MAX_TEXT = 200_000;
const MAX_LINKS = 300;

/** A hand-over payload, or null when it is not one. Strings are cut to a safe size; links need an http(s) address. */
export function parseClip(data: unknown): Clip | null {
  if (!data || typeof data !== "object") return null;
  const d = data as Record<string, unknown>;
  const text = typeof d.text === "string" ? d.text.slice(0, MAX_TEXT) : "";
  if (!text.trim()) return null;
  const links: ClipLink[] = [];
  for (const raw of Array.isArray(d.links) ? d.links.slice(0, MAX_LINKS) : []) {
    if (!raw || typeof raw !== "object") continue;
    const l = raw as Record<string, unknown>;
    const href = typeof l.href === "string" ? l.href : "";
    if (!/^https?:\/\//i.test(href)) continue;
    links.push({ label: typeof l.label === "string" ? l.label.slice(0, 200) : "", href, section: typeof l.section === "string" ? l.section.slice(0, 80) : "" });
  }
  return { text, links, url: typeof d.url === "string" && /^https?:\/\//i.test(d.url) ? d.url : "", title: typeof d.title === "string" ? d.title.slice(0, 200) : "" };
}

/** `#clip=<base64url of UTF-8 JSON>` to a clip (the iPhone route). */
export function clipFromHash(hash: string): Clip | null {
  const m = /^#?clip=([\w-]+)$/.exec(hash || "");
  if (!m) return null;
  try {
    const b64 = m[1].replace(/-/g, "+").replace(/_/g, "/");
    const bytes = Uint8Array.from(atob(b64 + "=".repeat((4 - (b64.length % 4)) % 4)), (c) => c.charCodeAt(0));
    return parseClip(JSON.parse(new TextDecoder().decode(bytes)));
  } catch { return null; }
}

/** Calls `onClip` for a clip posted by the extension (same window only) or carried in the address. */
export function useClipInbox(onClip: (clip: Clip) => void) {
  useEffect(() => {
    const fromHash = clipFromHash(window.location.hash);
    if (fromHash) { onClip(fromHash); window.history.replaceState(null, "", window.location.pathname + window.location.search); }
    const listen = (event: MessageEvent) => {
      if (event.source !== window || event.origin !== window.location.origin) return;
      const data = event.data as { source?: string; clip?: unknown } | null;
      if (data?.source !== "clipmind-clipper") return;
      const clip = parseClip(data.clip);
      if (clip) onClip(clip);
    };
    window.addEventListener("message", listen);
    return () => window.removeEventListener("message", listen);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
}
