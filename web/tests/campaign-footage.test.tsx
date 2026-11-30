import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn(), replace: vi.fn() }), usePathname: () => "/campaign", useSearchParams: () => new URLSearchParams() }));
vi.mock("next/link", () => ({ default: ({ href, children, ...rest }: any) => <a href={href} {...rest}>{children}</a> }));

import { CampaignDetail } from "@/components/CampaignPage";
import { mockApi } from "./helpers";

const version = { version_no: 1, compliance_status: "pass", hard_blocks: [], unclear_fields: [], rules_json: { payout: { model: "cpm", rate_per_1k: 1, min_views_to_qualify: 0 }, platforms_allowed: ["tiktok"], music_policy: "any", content_rules: [] } };

describe("an approved campaign page accepts footage as a file OR a link", () => {
  it("opens the one Add sheet for this campaign instead of carrying its own form", async () => {
    mockApi({ "GET /api/campaigns/c1": { campaign: { name: "Founders Table", status: "approved", status_reason: null }, version, sources: [] },
      "GET /api/home": { campaigns: [] } });
    render(<CampaignDetail id="c1" />);
    fireEvent.click(await screen.findByRole("button", { name: "Add footage" }));
    expect(screen.queryByLabelText("File path on this laptop")).toBeNull();
  });
});

describe("the campaign page in plain words", () => {
  const spec = { version: 1, warnings: [], blocking: [], links: [], items: [{ id: "m", layer: "payout", key: "payout.model", value: null, source_quote: null, confidence: 0, status: "unclear", origin: "rule" }] };

  it("shows one plain status, no internal words, Overlays instead of the ad label, and edits a field through the server", async () => {
    const api = mockApi({
      "GET /api/campaigns/c1": { campaign: { name: "Founders Table", status: "approved", status_reason: null }, version: { ...version, version_no: 1, rules_json: { ...version.rules_json, spec } }, sources: [] },
      "GET /api/home": { campaigns: [] }, "GET /api/progress": { items: [], active: false }, "GET /api/campaigns/c1/brand-assets": { assets: [] },
      "POST /api/campaigns/c1/brief-edit": { spec: { ...spec, items: [{ ...spec.items[0], status: "not_applicable" }] }, payout: {} },
    });
    const view = render(<CampaignDetail id="c1" />);
    expect(await screen.findByText("Waiting for a video")).toBeTruthy();
    expect(view.container.textContent).not.toMatch(/rules: |version 1|pending approval/i);
    expect(screen.getByRole("heading", { name: "Overlays" })).toBeTruthy();
    expect(screen.queryByText("Ad label")).toBeNull();
    fireEvent.click(await screen.findByText("Does not apply"));
    await waitFor(() => expect(api.posts("/brief-edit")[0].body).toMatchObject({ action: "not_applicable", item_id: "m" }));
  });
});
