import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { BrandAssets, missingTypes } from "@/components/BrandAssets";
import { clearCache } from "@/lib/data";
import { BrandAsset, CAPTION_BAND, HOOK_BAND, placeBox } from "@/lib/brandAssets";
import { mockApi } from "./helpers";

const asset = (extra: Partial<BrandAsset> = {}): BrandAsset => ({
  id: "a1", campaign_id: "c1", kind: "overlay_video", label: "Acme logo", filename: "acme.mp4", media_kind: "video", width: 480, height: 270, duration_s: 2,
  has_alpha: false, has_audio: false, key_color: "#00FE01", chroma_on: true, similarity: 0.2, blend: 0.1, despill: true, corner: "top_right", size_pct: 22,
  margin_pct: 4, mode: "whole", seconds: null, loop_mode: "loop", keep_audio: false, body_text: null, required: true, file_url: "/api/media/x.mp4", ...extra,
});
const rules = { required_assets: [{ type: "logo", quote: "Include the brand logo." }] };

beforeEach(() => clearCache());

describe("placement mirrors the render", () => {
  it("keeps every corner inside the safe box and out of the caption band", () => {
    for (const corner of ["top_left", "top_right", "bottom_left", "bottom_right", "center", "middle_right"]) {
      const b = placeBox({ ...asset({ corner, size_pct: 40, margin_pct: 2 }) }, 270, 480);
      expect(b.x).toBeGreaterThanOrEqual(Math.floor(270 * 0.06));
      expect(b.x + b.w).toBeLessThanOrEqual(Math.floor(270 * 0.86));
      expect(b.y).toBeGreaterThanOrEqual(Math.floor(480 * 0.07));
      expect(b.y + b.h).toBeLessThanOrEqual(Math.floor(480 * 0.78));
      expect(b.y + b.h <= CAPTION_BAND[0] * 480 + 1 || b.y >= CAPTION_BAND[1] * 480 - 1).toBe(true);
    }
  });
  it("moves a top logo below the hook title band", () => {
    const b = placeBox(asset({ corner: "top_right", size_pct: 30 }), 270, 480);
    expect(b.y >= HOOK_BAND[1] * 480 - 1 || b.y + b.h <= HOOK_BAND[0] * 480 + 1).toBe(true);
    expect(placeBox(asset({ corner: "top_right", size_pct: 30 }), 270, 480, false).y).toBeLessThan(b.y);
  });
  it("lets a full-size end card cover the frame", () => {
    const b = placeBox(asset({ kind: "end_card", size_pct: 100, corner: "center", width: 1080, height: 1920 }), 270, 480);
    expect(b).toMatchObject({ x: 0, y: 0, w: 270, h: 480 });
  });
});

describe("what the brief requires", () => {
  it("lists a requirement no attached asset covers", () => {
    expect(missingTypes(rules, [])).toEqual(["logo"]);
    expect(missingTypes(rules, [asset()])).toEqual([]);
    expect(missingTypes({ required_assets: [{ type: "end_card" }] }, [asset()])).toEqual(["end_card"]);
    expect(missingTypes({ spec: { items: [{ key: "assets.logo", value: { requirement: "required" } }] } }, [])).toEqual(["logo"]);
    expect(missingTypes({}, [])).toEqual([]);
  });
});

describe("the Brand assets section of the campaign page", () => {
  it("says plainly that the clip is blocked until the logo is uploaded", async () => {
    mockApi({ "GET /api/campaigns/c1/brand-assets": { assets: [] } });
    render(<BrandAssets campaignId="c1" rules={rules} />);
    expect(await screen.findByText(/This campaign requires the brand logo\. Upload it here/)).toBeTruthy();
  });

  it("shows the detected colour and saves position, size and when it shows with plain buttons", async () => {
    const api = mockApi({
      "GET /api/campaigns/c1/brand-assets": { assets: [asset()] }, "GET /api/brand-assets/a1/preview": { url: "/api/media/p.png" },
      "PATCH /api/brand-assets/a1": (body: any) => ({ ...asset(), ...body }),
    });
    render(<BrandAssets campaignId="c1" rules={rules} />);
    expect(await screen.findByText("#00FE01")).toBeTruthy();
    expect(screen.queryByText(/This campaign requires/)).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Bottom left" }));
    fireEvent.click(screen.getByRole("button", { name: "Bigger" }));
    fireEvent.click(screen.getByRole("button", { name: "End card" }));
    fireEvent.click(screen.getByRole("button", { name: "Hold last frame" }));
    await waitFor(() => expect(api.calls.filter((c) => c.method === "PATCH")).toHaveLength(1));
    const patch = api.calls.find((c) => c.method === "PATCH")!;
    expect(patch.body).toMatchObject({ corner: "bottom_left", size_pct: 26, mode: "end_card", loop_mode: "hold" });
    await waitFor(() => expect(screen.getByRole("img", { name: /Preview/ }).querySelector("img")?.getAttribute("src")).toBe("/api/media/p.png"));
  });

  it("offers the key sliders only when a background colour was found, and nothing for a file with alpha", async () => {
    mockApi({ "GET /api/campaigns/c1/brand-assets": { assets: [asset({ id: "a2", has_alpha: true, key_color: null, chroma_on: false, media_kind: "image", kind: "logo" })] },
      "GET /api/brand-assets/a2/preview": { url: null } });
    render(<BrandAssets campaignId="c1" rules={{}} />);
    expect(await screen.findByText(/already has a transparent background/)).toBeTruthy();
    expect(screen.queryByLabelText(/How much of the background colour/)).toBeNull();
  });

  it("adds a required line of text and removes an asset after a second tap", async () => {
    const api = mockApi({
      "GET /api/campaigns/c1/brand-assets": { assets: [asset()] }, "GET /api/brand-assets/a1/preview": { url: null },
      "POST /api/campaigns/c1/brand-assets/text": { id: "t1" }, "DELETE /api/brand-assets/a1": { ok: true },
    });
    render(<BrandAssets campaignId="c1" rules={{}} />);
    await screen.findByText("Acme logo");
    fireEvent.change(screen.getByLabelText("A line of text the brand requires"), { target: { value: "Sponsored by Acme" } });
    fireEvent.click(screen.getByRole("button", { name: "Add text" }));
    await waitFor(() => expect(api.posts("brand-assets/text")[0].body).toEqual({ text: "Sponsored by Acme" }));
    fireEvent.click(screen.getByRole("button", { name: "Remove" }));
    expect(api.calls.some((c) => c.method === "DELETE")).toBe(false);
    fireEvent.click(screen.getByRole("button", { name: "Yes, remove" }));
    await waitFor(() => expect(api.calls.some((c) => c.method === "DELETE")).toBe(true));
  });

  it("shows a refusal in plain words", async () => {
    mockApi({ "GET /api/campaigns/c1/brand-assets": { assets: [asset()] }, "GET /api/brand-assets/a1/preview": { url: null },
      "PATCH /api/brand-assets/a1": { __status: 400, body: { error: "Size must be between 5 and 100." } } });
    render(<BrandAssets campaignId="c1" rules={{}} />);
    await screen.findByText("Acme logo");
    fireEvent.click(screen.getByRole("button", { name: "Bigger" }));
    expect(await screen.findByText("Size must be between 5 and 100.")).toBeTruthy();
  });
});
