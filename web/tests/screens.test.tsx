import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

const nav = vi.hoisted(() => ({ push: vi.fn() }));
vi.mock("next/navigation", () => ({ useRouter: () => ({ push: nav.push, replace: nav.push }), usePathname: () => "/", useSearchParams: () => new URLSearchParams() }));
vi.mock("next/link", () => ({ default: ({ href, children, ...rest }: any) => <a href={href} {...rest}>{children}</a> }));

import Campaigns from "@/components/Campaigns";
import Home from "@/components/Home";
import { ReviewLater, Settings } from "@/components/More";
import Queue from "@/components/Queue";
import ToastHost from "@/components/ToastHost";
import { LangProvider } from "@/lib/i18n";
import { clip, mockApi, swipe } from "./helpers";

const bucket = { paid_usd: "86.40", pending_usd: "27.00", hours: 2, paid_per_hour: 43.2, with_pending_per_hour: 56.7, fee_unknown: false };
const card = (id: string, extra: object = {}) => ({
  id, name: `Campaign ${id}`, status: "pending_approval", status_reason: null, marketplace: "Content Rewards", niche: "podcast",
  rate_per_1k: 1.5, fee_known: true, est_net_rate_per_1k: 1.35, budget_left_pct: 80, hours_to_deadline: 20, compliance_status: "pass",
  platforms: ["tiktok", "instagram_reels"], clips_ready: 0, unclear_fields: [], ...extra,
});
const home = (extra: object = {}) => ({
  stories: [{ id: "a", name: "Founders Table", budget_left_pct: 80, hours_to_deadline: 200, clips_ready: 3 }],
  today: { hours_logged: 1.5, hours_cap: 5, clips_accepted: 4, posts_done: 1, posts_due: 2, to_review: 3, review_later: 0 },
  net_per_hour: { this_week: bucket, month_to_date: bucket, confidence: "low" },
  attention: [{ id: "al1", severity: "block", message: "Founders Table: the brief changed." }],
  campaigns: [card("p1"), card("a1", { status: "approved", clips_ready: 3 })],
  kill_switch: { active: false },
  pay_per_clip_display: "summary",
  ...extra,
});

describe("Home", () => {
  it("shows one next action that says what it does, the worst alert, one status per campaign and one money line", async () => {
    mockApi({ "GET /api/home": home(), "GET /api/progress": { active: false, items: [] } });
    const view = render(<Home />);
    const primary = await screen.findByTestId("primary-action");
    expect(within(primary).getByRole("link", { name: "Review 3 clips" }).getAttribute("href")).toBe("/review");
    expect(primary.textContent).toContain("Campaign a1");                    // what it reviews
    expect(screen.getByText("Founders Table: the brief changed.")).toBeTruthy();
    expect(screen.getAllByTestId("campaign-row")).toHaveLength(2);           // one row per campaign, with a plain status
    expect(screen.getByText("Ready to start")).toBeTruthy();
    expect(screen.getByText("Ready")).toBeTruthy();
    expect(screen.getByTestId("money-line").textContent).toContain("$56.70");
    expect(view.container.textContent).not.toMatch(/rules: |version \d|pending approval|Confidence|follower|likes|streak/i);
  });

  it("leaves practice campaigns out of the list and the counters", async () => {
    mockApi({ "GET /api/home": home({ campaigns: [card("pr", { is_practice: true, clips_ready: 9, status: "approved" }), card("a1", { status: "approved", clips_ready: 2 })] }), "GET /api/progress": { active: false, items: [] } });
    render(<Home />);
    const primary = await screen.findByTestId("primary-action");
    expect(within(primary).getByRole("link", { name: "Review 2 clips" })).toBeTruthy();   // not 11
    expect(screen.getAllByTestId("campaign-row")).toHaveLength(1);
  });

  it("shows one status per campaign: a failed attempt next to a finished one does not show twice", async () => {
    const attempt = (id: string, state: string, stage: string) => ({ id, source_id: id, campaign_id: "a1", name: "x", video: "v", is_practice: false, state, stage, clips_done: 1, clips_planned: 1, eta_s: null, step_pct: null, detail: null, error: "Stopped", note: null });
    mockApi({ "GET /api/home": home({ campaigns: [card("a1", { status: "approved", clips_ready: 6 })] }),
      "GET /api/progress": { active: false, items: [attempt("f", "failed", "uploaded"), attempt("r", "ready", "ready")] } });
    render(<Home />);
    await screen.findByTestId("primary-action");
    expect(screen.getAllByTestId("campaign-row")).toHaveLength(1);
    expect(screen.getByTestId("campaign-row").textContent).toContain("Ready");
    expect(screen.getByTestId("campaign-row").textContent).not.toContain("Needs one thing");
  });

  it("warns when the kill switch is on", async () => {
    mockApi({ "GET /api/home": home({ kill_switch: { active: true } }), "GET /api/progress": { active: false, items: [] } });
    render(<><Home /><ToastHost /></>);
    expect((await screen.findByRole("alert")).textContent).toMatch(/kill switch is on/);
  });
});

describe("My campaigns", () => {
  it("lists every campaign with its status, opens any of them, and adds one from the same page", async () => {
    mockApi({ "GET /api/home": home({ campaigns: [card("a1", { status: "approved" }), card("p1"), card("pr", { is_practice: true, status: "approved" })] }), "GET /api/progress": { active: false, items: [] } });
    render(<Campaigns />);
    const rows = await screen.findAllByTestId("campaign-row");
    expect(rows).toHaveLength(3);
    expect(rows[0].getAttribute("href")).toBe("/campaign?id=p1");            // the one that needs him comes first
    expect(rows[0].textContent).toContain("Ready to start");
    expect(rows[2].textContent).toContain("Practice");                       // practice last
    expect(screen.getByRole("button", { name: /Add campaign/ })).toBeTruthy();
  });

  it("filters to the campaigns that need him", async () => {
    mockApi({ "GET /api/home": home({ campaigns: [card("a1", { status: "approved" }), card("p1")] }), "GET /api/progress": { active: false, items: [] } });
    render(<Campaigns />);
    await screen.findAllByTestId("campaign-row");
    fireEvent.click(screen.getByText("Needs you"));
    await waitFor(() => expect(screen.getAllByTestId("campaign-row")).toHaveLength(1));
  });
});

const checklist = (extra: object = {}, status = "accepted") => ({
  clip: clip("q1", { status }),
  server: {
    account_owned_and_allowed: { ok: true, label: "Your own active account, on a platform the campaign allows" },
    file_hash_matches_approved: { ok: true, label: "File matches the version you accepted" },
    brief_rechecked: { ok: true, label: "Brief re-checked and unchanged for this batch" },
  },
  owner_ticks: ["account_and_platform_correct", "disclosure_toggle_on", "caption_pasted", "hashtags_and_tags_checked"],
  warnings: [], scheduler_has_disclosure_toggle: false, campaign_needs_reapproval: false, ...extra,
});

async function openChecklist(routes: Record<string, any>) {
  const mock = mockApi({ "GET /api/queue": { kill_switch: false, items: [clip("q1", { status: "accepted" })] }, ...routes });
  render(<Queue />);
  fireEvent.click(await screen.findByRole("button", { name: /Founders Table/ }));
  return { mock, dialog: await screen.findByRole("dialog", { name: "Publish checklist" }) };
}

describe("Queue and publish checklist", () => {
  it("cannot be approved until every owner item is ticked", async () => {
    const { mock, dialog } = await openChecklist({ "GET /api/clips/q1/checklist": checklist(), "POST /api/clips/q1/publish-approve": clip("q1", { status: "ready_to_post" }) });
    const approve = (await within(dialog).findByRole("button", { name: "Approve for publishing" })) as HTMLButtonElement;
    const boxes = within(dialog).getAllByRole("checkbox");
    expect(boxes).toHaveLength(4);
    expect(approve.disabled).toBe(true);
    boxes.slice(0, 3).forEach((box) => fireEvent.click(box));
    expect(approve.disabled).toBe(true);
    fireEvent.click(boxes[3]);
    expect(approve.disabled).toBe(false);
    fireEvent.click(approve);
    await waitFor(() => expect(mock.posts("/publish-approve")).toHaveLength(1));
    expect(Object.values(mock.posts("/publish-approve")[0].body.ticks)).toEqual([true, true, true, true]);
  });

  it("stays blocked while a server check fails, and offers the brief re-check", async () => {
    const state = checklist();
    state.server.brief_rechecked.ok = false;
    const { mock, dialog } = await openChecklist({ "GET /api/clips/q1/checklist": state, "POST /api/campaigns/camp-1/recheck": { changed: false } });
    const approve = (await within(dialog).findByRole("button", { name: "Approve for publishing" })) as HTMLButtonElement;
    within(dialog).getAllByRole("checkbox").forEach((box) => fireEvent.click(box));
    expect(approve.disabled).toBe(true);
    fireEvent.click(within(dialog).getByRole("button", { name: "I re-read it: unchanged" }));
    await waitFor(() => expect(mock.posts("/recheck")[0].body).toEqual({ unchanged_confirmed: true }));
  });

  it("shows soft-cap warnings without blocking, and says the brief changed when it did", async () => {
    const { dialog } = await openChecklist({ "GET /api/clips/q1/checklist": checklist({ warnings: ["@own_tt has already posted 2 of 2 today."], campaign_needs_reapproval: true }) });
    await within(dialog).findByText("@own_tt has already posted 2 of 2 today.");
    expect(within(dialog).getByText(/The brief changed/)).toBeTruthy();
  });

  it("Mark posted needs the link, the toggle and a separate confirm tap", async () => {
    const { mock, dialog } = await openChecklist({ "GET /api/clips/q1/checklist": checklist({}, "ready_to_post"), "POST /api/clips/q1/posted": { id: "post-1" } });
    const mark = (await within(dialog).findByRole("button", { name: "Mark posted" })) as HTMLButtonElement;
    expect(mark.disabled).toBe(true);
    fireEvent.change(within(dialog).getByLabelText("Link to the post"), { target: { value: "not a link" } });
    fireEvent.click(within(dialog).getByRole("checkbox"));
    expect(mark.disabled).toBe(true);
    fireEvent.change(within(dialog).getByLabelText("Link to the post"), { target: { value: "https://example.com/p/1" } });
    expect(mark.disabled).toBe(false);
    fireEvent.click(mark);
    expect(mock.posts("/posted")).toHaveLength(0); // nothing is recorded until the confirm tap
    fireEvent.click(await within(dialog).findByRole("button", { name: "Yes, mark posted" }));
    await waitFor(() => expect(mock.posts("/posted")).toHaveLength(1));
    expect(mock.posts("/posted")[0].body).toEqual({ post_url: "https://example.com/p/1", confirm: true, disclosure_toggle_on: true });
    expect(within(dialog).getByText(/Nothing posts automatically/)).toBeTruthy();
  });

  it("says posting needs a connection when offline", async () => {
    const { mock, dialog } = await openChecklist({ "GET /api/clips/q1/checklist": checklist() });
    await within(dialog).findByRole("button", { name: "Approve for publishing" });
    within(dialog).getAllByRole("checkbox").forEach((box) => fireEvent.click(box));
    mock.state.offline = true;
    fireEvent.click(within(dialog).getByRole("button", { name: "Approve for publishing" }));
    await within(dialog).findByText("No connection. Posting needs a connection.");
  });

  it("hides ready clips behind a notice while the kill switch is on", async () => {
    mockApi({ "GET /api/queue": { kill_switch: true, items: [] } });
    render(<Queue />);
    expect((await screen.findByRole("alert")).textContent).toMatch(/Ready-to-post clips are hidden/);
  });
});

describe("Review Later and Settings", () => {
  it("groups parked clips by campaign with closed campaigns last", async () => {
    const folders = [
      { campaign_id: "c1", campaign_name: "Open Show", deadline: null, closed: false, count: 2, clips: [clip("r1", { park_reason: "Check the name" }), clip("r2", { park_reason: "Later" })] },
      { campaign_id: "c2", campaign_name: "Closed Show", deadline: null, closed: true, count: 1, clips: [clip("r3", { park_reason: "Old" })] },
    ];
    const mock = mockApi({ "GET /api/review-later": { folders }, "POST /api/clips/": { id: "rv", decision: "accept" } });
    render(<LangProvider initial="en"><ReviewLater /></LangProvider>);
    const sections = await screen.findAllByRole("region");
    expect(sections.map((s) => s.getAttribute("aria-label"))).toEqual(["Open Show", "Closed Show"]);
    expect(within(sections[0]).getByText("2 clips")).toBeTruthy();
    expect(within(sections[0]).getByText("Parked: Check the name")).toBeTruthy();
    expect(within(sections[1]).getByText("1 clip · closed")).toBeTruthy();
    expect(within(sections[1]).queryByRole("button", { name: "Accept" })).toBeNull();
    fireEvent.click(within(sections[0]).getAllByRole("button", { name: "Reject" })[0]);
    expect(within(await screen.findByRole("dialog")).getByRole("button", { name: "Reject clip" })).toHaveProperty("disabled", true);
    fireEvent.click(within(sections[0]).getAllByRole("button", { name: "Accept" })[0]);
    await waitFor(() => expect(mock.posts("/accept")).toHaveLength(1));
  });

  it("edits a setting, shows a refused value, and switches language to right-to-left", async () => {
    const settings = [
      { key: "session_length_min", value: 25, default: 25, min: 10, max: 60, allowed: null, scope: "operator" },
      { key: "pay_per_clip_display", value: "summary", default: "summary", min: null, max: null, allowed: ["card", "summary", "off"], scope: "operator" },
    ];
    const mock = mockApi({
      "GET /api/settings": { settings, kill_switch: { active: false, reason: null } },
      "GET /api/reference": { adapters: [], accounts: [] },
      "PUT /api/settings/session_length_min": (body: any) => (body.value > 60 ? { __status: 400, body: { error: "setting session_length_min = 99 is outside 10 to 60" } } : {}),
      "POST /api/kill-switch": { active: true },
    });
    render(<LangProvider initial="en"><Settings /></LangProvider>);
    const input = await screen.findByLabelText("Session length (minutes) (10 to 60)");
    fireEvent.change(input, { target: { value: "99" } });
    fireEvent.click(input.parentElement!.querySelector("button")!);
    await screen.findByText("setting session_length_min = 99 is outside 10 to 60");
    expect(screen.getByLabelText("Pay per clip display")).toBeTruthy();
    expect(screen.queryByText(/never override the hard rules/i)).toBeNull();
    expect(screen.getByText("Always blocked")).toBeTruthy();
    expect(screen.getByText("Where the pay per clip is shown while you review.")).toBeTruthy();   // one line of help per control
    fireEvent.click(screen.getByRole("button", { name: "Switch on now" }));
    await waitFor(() => expect(mock.posts("/api/kill-switch")[0].body.active).toBe(true));
    fireEvent.click(screen.getByRole("button", { name: "العربية" }));
    await waitFor(() => expect(document.documentElement.dir).toBe("rtl"));
  });
});
