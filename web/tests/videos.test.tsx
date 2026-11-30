import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it } from "vitest";

import Feed from "@/components/Feed";
import { resetSavedForTests } from "@/components/FeedChrome";
import { LangProvider } from "@/lib/i18n";
import { clip, feedRoutes, mockApi, shownClip } from "./helpers";

beforeEach(() => resetSavedForTests());

const library = (rows: object[]) => ({ clips: rows, campaigns: [], total: rows.length, sort: "newest" });
const row = (id: string, status: string, extra: object = {}) => ({ id, status, campaign_id: "camp-1", campaign_name: "Founders Table", hook_text: `Hook ${id}`, video_url: `/v/${id}.mp4`, duration_s: 20, platform: "tiktok", ...extra });
const home = { campaigns: [{ id: "camp-1", name: "Founders Table" }, { id: "camp-2", name: "Second Show" }, { id: "pr", name: "Practice", is_practice: true }] };

async function open(routes: Record<string, any>, props: { campaignId?: string; view?: any } = {}) {
  const mock = mockApi({ "GET /api/home": home, "GET /api/counts": { to_review: 3, alerts: 0 }, ...routes });
  render(<LangProvider initial="en"><Feed {...props} onExit={() => undefined} /></LangProvider>);
  return mock;
}

describe("Videos: one screen for every clip", () => {
  it("has the filters To review, Accepted, Saved and Rejected, with the count that waits", async () => {
    await open(feedRoutes([clip("c1"), clip("c2")]));
    await screen.findByTestId("clip-card");
    const tabs = screen.getAllByRole("tab");
    expect(tabs.map((t) => t.textContent!.replace(/\d+$/, ""))).toEqual(["To review", "Accepted", "Saved", "Rejected"]);
    expect(screen.getByRole("tab", { name: /To review/ }).getAttribute("aria-selected")).toBe("true");
    await waitFor(() => expect(screen.getByRole("tab", { name: /To review/ }).textContent).toContain("3"));
  });

  it("accepted clips are the same screen with the post status in plain words", async () => {
    await open({ ...feedRoutes([clip("c1")]), "GET /api/library": library([row("a1", "queued"), row("a2", "posted")]) });
    await screen.findByTestId("clip-card");
    fireEvent.click(screen.getByRole("tab", { name: "Accepted" }));
    await waitFor(() => expect(shownClip()).toBe("a1"));
    expect(screen.getByTestId("post-status").textContent).toBe("Scheduled");
    fireEvent.keyDown(window, { key: "ArrowDown" });
    await waitFor(() => expect(shownClip()).toBe("a2"));
    expect(screen.getByTestId("post-status").textContent).toBe("Posted");
    expect(screen.queryByRole("button", { name: "Accept" })).toBeNull();      // nothing left to decide
  });

  it("Save is a mark: a saved clip stays in the feed and appears under Saved", async () => {
    await open({ ...feedRoutes([clip("c1"), clip("c2")]), "GET /api/review-later": { folders: [] }, "GET /api/library": library([]) });
    await screen.findByTestId("clip-card");
    fireEvent.click(screen.getByRole("button", { name: "Save" }));
    expect(shownClip()).toBe("c1");                                              // it did not move
    fireEvent.click(screen.getByRole("tab", { name: "Saved" }));
    await waitFor(() => expect(shownClip()).toBe("c1"));
    expect(screen.getByTestId("clip-card").querySelector("video")).toBeTruthy();
  });

  it("rejected clips say plainly that the server does not list them yet", async () => {
    await open(feedRoutes([clip("c1")]));
    await screen.findByTestId("clip-card");
    fireEvent.click(screen.getByRole("tab", { name: "Rejected" }));
    expect(await screen.findByText(/does not list rejected clips yet/)).toBeTruthy();
  });

  it("one campaign asks the server for it; several are picked from the filter and only their clips show", async () => {
    const clips = [clip("c1", { campaign_id: "camp-1" }), clip("c2", { campaign_id: "camp-2", campaign_name: "Second Show" }), clip("c3", { campaign_id: "camp-3" })];
    const mock = await open(feedRoutes(clips), { campaignId: "camp-1,camp-2" });
    await screen.findByTestId("clip-card");
    expect(mock.calls.some((c) => c.path === "/api/feed")).toBe(true);           // several campaigns: the whole feed, cut on the screen
    expect(screen.getByText("1 of 2")).toBeTruthy();                             // camp-3's clip is not in it
    fireEvent.click(screen.getByRole("button", { name: "Choose campaigns" }));
    const box = await screen.findByRole("checkbox", { name: "Founders Table" });
    expect((box as HTMLInputElement).checked).toBe(true);
    expect(screen.queryByRole("checkbox", { name: "Practice" })).toBeNull();     // practice never mixes with real campaigns
    fireEvent.click(within(document.body).getByRole("checkbox", { name: "Second Show" }));
    await waitFor(() => expect(mock.calls.some((c) => c.path === "/api/feed?campaign_id=camp-1")).toBe(true));   // down to one campaign: the server is asked for it
  });

  it("speaks Arabic in the filters", async () => {
    mockApi({ ...feedRoutes([clip("c1")]), "GET /api/home": home, "GET /api/counts": { to_review: 1, alerts: 0 } });
    render(<LangProvider initial="ar"><Feed onExit={() => undefined} /></LangProvider>);
    await screen.findByTestId("clip-card");
    expect(screen.getAllByRole("tab").map((t) => t.textContent!.replace(/\d+$/, ""))).toEqual(["للمراجعة", "المقبولة", "المحفوظة", "المرفوضة"]);
  });
});
