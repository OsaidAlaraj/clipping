import { cleanup } from "@testing-library/react";
import { afterEach, vi } from "vitest";

import { clearCache } from "@/lib/data";
import { dismissToast } from "@/lib/toast";

afterEach(() => {
  cleanup();
  clearCache();
  dismissToast();
  localStorage.clear();
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
  document.documentElement.dir = "ltr";
  document.documentElement.lang = "en";
});

// Screens use the app router for Back and moves. Tests that care mock it themselves; the rest get a quiet default.
vi.mock("next/navigation", () => ({ useRouter: () => ({ push: () => undefined, replace: () => undefined, back: () => undefined }), usePathname: () => "/", useSearchParams: () => new URLSearchParams() }));

// jsdom has no media playback or matchMedia.
Object.defineProperty(HTMLMediaElement.prototype, "play", { configurable: true, value: () => Promise.resolve() });
Object.defineProperty(HTMLMediaElement.prototype, "pause", { configurable: true, value: () => undefined });
if (!window.matchMedia) {
  window.matchMedia = ((query: string) => ({ matches: false, media: query, onchange: null, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {}, dispatchEvent: () => false })) as any;
}

// Older jsdom builds have no PointerEvent; pointer coordinates are needed for the gesture tests.
if (!(window as any).PointerEvent) {
  class PointerEventPolyfill extends MouseEvent {
    pointerId: number;
    constructor(type: string, init: any = {}) {
      super(type, init);
      this.pointerId = init.pointerId ?? 1;
    }
  }
  (window as any).PointerEvent = PointerEventPolyfill;
}

// Mantine measures with ResizeObserver and scrolls options into view; jsdom has neither.
if (!(window as any).ResizeObserver) {
  (window as any).ResizeObserver = class { observe() {} unobserve() {} disconnect() {} };
}
if (!Element.prototype.scrollIntoView) Element.prototype.scrollIntoView = () => undefined;

// Mantine's autosizing text areas listen to font loading; jsdom has no document.fonts.
if (!(document as any).fonts) Object.defineProperty(document, "fonts", { configurable: true, value: { addEventListener() {}, removeEventListener() {}, ready: Promise.resolve() } });
