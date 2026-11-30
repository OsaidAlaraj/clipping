import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn(), replace: vi.fn() }), usePathname: () => "/more/add", useSearchParams: () => new URLSearchParams() }));
vi.mock("next/link", () => ({ default: ({ href, children, ...rest }: any) => <a href={href} {...rest}>{children}</a> }));

import { BriefReview } from "@/components/BriefReview";
import { AddCampaign } from "@/components/Add";
import { blockingKeys, counts, editItem, previewDecisions, resolveConflict, textToValue, valueToText, type Lang, type Spec, type SpecItem } from "@/lib/briefSpec";
import { mockApi } from "./helpers";

const item = (id: string, key: string, value: any, extra: Partial<SpecItem> = {}): SpecItem => ({
  id, layer: key.split(".")[0], key, value, source_quote: value === null ? null : `quote for ${id}`, confidence: 0.9, status: value === null ? "unclear" : "stated", origin: "rule", ...extra });

const spec = (): Spec => ({
  version: 1, warnings: [], blocking: ["payout.model"],
  items: [
    item("a", "length.min_s", 10), item("b", "payout.model", null), item("c", "captions.disclosure_policy", "forbidden"),
    item("d", "payout.max_per_creator", 15000, { status: "conflict", alternatives: [{ value: 5000, source_quote: "ai quote", origin: "llm" }] }),
    item("e", "assets.logo", { requirement: "forbidden", link: null }),
  ],
  links: [
    { url: "https://www.notion.so/guide", text: "LOGO GUIDELINES", kind: "guidelines_doc", fetch: { status: "needs_paste", note: "This page needs a sign-in. Open it, copy its text and paste it here." } },
    { url: "https://drive.google.com/drive/folders/x", text: "LOGO", kind: "logo_asset_folder", fetch: { status: "classified_only", note: "" } },
  ],
});

function Harness({ onConfirm = () => {}, onPasteLink = (_u: string, _t: string) => {}, lang = "en" as Lang, initial = spec() }) {
  const [s, setS] = useState(initial);
  return <BriefReview spec={s} onChange={setS} onPasteLink={onPasteLink} onConfirm={onConfirm} lang={lang} linksKept={2} />;
}

describe("pure helpers", () => {
  it("answers, dismisses and resolves without touching other items", () => {
    let s = spec();
    expect(blockingKeys(s)).toEqual(["payout.model"]);
    s = editItem(s, "b", { value: "cpm" });
    expect(s.items.find((i) => i.id === "b")).toMatchObject({ value: "cpm", status: "stated", origin: "owner" });
    expect(s.blocking).toEqual([]);
    s = editItem(spec(), "b", { dismissed: true });
    expect(blockingKeys(s)).toEqual([]);
    const r = resolveConflict(spec(), "d", "alt");
    expect(r.items.find((i) => i.id === "d")).toMatchObject({ value: 5000, status: "stated", source_quote: "ai quote" });
    expect(r.items.find((i) => i.id === "a")!.value).toBe(10);
  });
  it("round-trips values through the edit box", () => {
    expect(valueToText(["tiktok", "instagram"])).toBe("tiktok, instagram");
    expect(textToValue("a, b", ["x"])).toEqual(["a", "b"]);
    expect(textToValue("12", 10)).toBe(12);
    expect(textToValue("", "x")).toBeNull();
    expect(valueToText({ pct: 50, countries: ["US", "CA"], label: null })).toBe("pct: 50 · countries: US, CA");
  });
  it("counts and previews the decisions in both languages", () => {
    expect(counts(spec())).toEqual({ found: 4, unclear: 1, conflicts: 1 });
    expect(previewDecisions(spec(), "en").join(" ")).toContain("ad label will be switched off");
    expect(previewDecisions(spec(), "en").join(" ")).toContain("at least 10 seconds");
    expect(previewDecisions(spec(), "ar").join(" ")).toContain("وسم الإعلان");
  });
});

describe("the review form", () => {
  const field = (key: string) => screen.getAllByTestId("field").find((f) => f.getAttribute("data-key") === key)!;

  it("is a tabbed form: Campaign, Montage, Notes for the model, Advanced", () => {
    render(<Harness />);
    expect(screen.getByText("What I understood")).toBeTruthy();
    expect(screen.getAllByRole("tab").map((t) => t.getAttribute("aria-label") ?? t.textContent)).toEqual(["Campaign", "Montage", "Notes for the model", "Advanced"]);
    expect(screen.getByText("2 links kept", { exact: false })).toBeTruthy();
  });

  it("gives every field an explicit state and says an unclear one in plain words", () => {
    render(<Harness />);
    const model = field("payout.model");
    expect(model.getAttribute("data-state")).toBe("not_stated");
    expect(model.textContent).toContain("The brief does not say anything about model");
    expect(model.textContent).not.toMatch(/never marked as passing/i);
    expect(within(model).getByText("Not stated")).toBeTruthy();
    expect(within(model).getByText("Does not apply")).toBeTruthy();
  });

  it("small sets are chips: picking a payout model saves it and shows Saved; the create button is never blocked by a missing field", async () => {
    const onConfirm = vi.fn();
    render(<Harness onConfirm={onConfirm} />);
    fireEvent.click(within(field("payout.model")).getByText("Value"));
    fireEvent.click(await within(field("payout.model")).findByText("Per 1,000 views"));
    await waitFor(() => expect(field("payout.model").getAttribute("data-state")).toBe("value"));
    expect(screen.getByText("Saved")).toBeTruthy();
    const confirm = screen.getByRole("button", { name: "Create the campaign" }) as HTMLButtonElement;
    expect(confirm.disabled).toBe(false);
    fireEvent.click(confirm);
    expect(onConfirm).toHaveBeenCalledOnce();
  });

  it("does not apply is one tap, and Ignore differs from Delete", async () => {
    render(<Harness />);
    fireEvent.click(within(field("payout.model")).getByText("Does not apply"));
    await waitFor(() => expect(field("payout.model").getAttribute("data-state")).toBe("not_applicable"));
    fireEvent.click(within(field("payout.model")).getByRole("button", { name: /Options for/ }));
    expect(await screen.findByText("Stays visible, not used")).toBeTruthy();
    expect(screen.getByText("Removes it for good")).toBeTruthy();
    fireEvent.click(screen.getByText("Ignore"));
    await waitFor(() => expect(within(field("payout.model")).getByText("Ignored")).toBeTruthy());
  });

  it("shows the two readings of a conflict side by side and uses the chosen one", async () => {
    render(<Harness />);
    expect(screen.getByText("Read by rules")).toBeTruthy();
    expect(screen.getByText("Read by AI")).toBeTruthy();
    fireEvent.click(screen.getAllByRole("button", { name: "Use this" })[1]);
    await waitFor(() => expect(screen.queryByText("Read by AI")).toBeNull());
  });

  it("clip length is a range: preset chips plus a slider", () => {
    render(<Harness />);
    fireEvent.click(screen.getByRole("tab", { name: "Montage" }));
    expect(screen.getByText("45–60 s")).toBeTruthy();
    expect(screen.getByText("15–30 s")).toBeTruthy();
    expect(screen.getAllByRole("slider").length).toBe(2);
  });

  it("notes for the model: a new note is added to the brief as editing guidance", async () => {
    let latest: Spec | null = null;
    function Probe() {
      const [s, setS] = useState(spec());
      latest = s;
      return <BriefReview spec={s} onChange={setS} onPasteLink={() => {}} onConfirm={() => {}} lang="en" />;
    }
    render(<Probe />);
    fireEvent.click(screen.getByRole("tab", { name: "Notes for the model" }));
    fireEvent.change(await screen.findByLabelText("New note"), { target: { value: "Fast cuts, start on the strongest sentence" } });
    fireEvent.click(screen.getByRole("button", { name: "Add note" }));
    await waitFor(() => expect((latest as Spec | null)!.items.some((i) => i.key === "edit_style.guidance" && i.value === "Fast cuts, start on the strongest sentence")).toBe(true));
  });

  it("after the campaign exists every change goes to the server through onAction", async () => {
    const onAction = vi.fn(async () => {});
    render(<BriefReview spec={spec()} onChange={() => {}} onPasteLink={() => {}} onAction={onAction} hideConfirm lang="en" />);
    fireEvent.click(within(field("payout.model")).getByText("Does not apply"));
    await waitFor(() => expect(onAction).toHaveBeenCalledWith("not_applicable", expect.objectContaining({ key: "payout.model" }), undefined));
  });

  it("a ban removed is still a ban: the form says so instead of allowing it", async () => {
    render(<Harness initial={{ ...spec(), items: [...spec().items, item("z", "content.forbidden", "purchased views")] }} />);
    fireEvent.click(within(field("content.forbidden")).getByText("Does not apply"));
    expect(await within(field("content.forbidden")).findByText(/ban stays enforced/)).toBeTruthy();
  });

  it("asks for the text of a page that needs a sign-in, and never asks a paste for an icon or a profile", () => {
    const onPasteLink = vi.fn();
    const s = spec();
    s.links.push({ url: "https://x.com/icon.svg", text: "icon", kind: "other", fetch: { status: "needs_paste", note: "Needs a paste" } });
    render(<Harness onPasteLink={onPasteLink} initial={s} />);
    fireEvent.click(screen.getByRole("tab", { name: "Advanced" }));
    expect(screen.getAllByText("Needs your help")).toHaveLength(1);
    fireEvent.change(screen.getByLabelText(/Paste its text here https:\/\/www.notion.so\/guide/), { target: { value: "The logo must be visible." } });
    fireEvent.click(screen.getByRole("button", { name: "Add the text" }));
    expect(onPasteLink).toHaveBeenCalledWith("https://www.notion.so/guide", "The logo must be visible.");
    expect(screen.queryByText("https://x.com/icon.svg")).toBeNull();
  });

  it("renders in Arabic, right to left", () => {
    render(<Harness lang="ar" />);
    expect(screen.getByText("ما فهمته")).toBeTruthy();
    expect(screen.getByLabelText("ما فهمته").getAttribute("dir")).toBe("rtl");
    expect(screen.getAllByRole("tab").map((t) => t.textContent)).toContain("الحملة");
  });
});

describe("Add campaign: rich paste, then the review screen, then create", () => {
  const html = '<div>Max <b>$2,500</b> <a href="https://drive.google.com/drive/folders/abc?utm_source=x">LOGO</a></div>';
  const clipboard = (data: Record<string, string>) => ({ getData: (type: string) => data[type] ?? "" });

  it("keeps the links from a pasted web page and says how many", async () => {
    mockApi({ "GET /api/reference": { marketplaces: [{ slug: "clipster", name: "Clipster" }], categories: [{ name: "podcast" }] } });
    render(<AddCampaign />);
    const box = screen.getByLabelText("Brief text") as HTMLTextAreaElement;
    fireEvent.paste(box, { clipboardData: clipboard({ "text/html": html, "text/plain": "Max $2,500 LOGO" }) });
    await waitFor(() => expect(box.value).toContain("[LOGO](https://drive.google.com/drive/folders/abc)"));
    expect(screen.getByText("1 link kept")).toBeTruthy();
  });

  it("a plain-text paste is left alone", () => {
    mockApi({ "GET /api/reference": { marketplaces: [], categories: [] } });
    render(<AddCampaign />);
    const box = screen.getByLabelText("Brief text") as HTMLTextAreaElement;
    expect(fireEvent.paste(box, { clipboardData: clipboard({ "text/plain": "just words" }) })).toBe(true);
    expect(screen.queryByText(/kept/)).toBeNull();
  });

  it("reads the brief into a spec, fills the name, and creates the campaign with the confirmed spec", async () => {
    const read: Spec = { ...spec(), blocking: [], items: spec().items.map((i) => (i.id === "b" ? { ...i, value: "cpm", status: "stated" as const } : i)).concat(item("n", "identity.name", "CSGOBIG [CS2]")) };
    const api = mockApi({
      "GET /api/reference": { marketplaces: [{ slug: "clipster", name: "Clipster" }], categories: [{ name: "podcast" }] },
      "POST /api/campaigns/spec": read,
      "POST /api/campaigns": { campaign: { id: "c9" } },
    });
    render(<AddCampaign />);
    fireEvent.change(screen.getByLabelText("Brief text"), { target: { value: "ADD PROVIDED LOGO" } });
    fireEvent.change(screen.getByLabelText("Campaign name"), { target: { value: "x" } });
    fireEvent.click(screen.getByRole("button", { name: "Read the brief" }));
    expect(await screen.findByText("What I understood")).toBeTruthy();
    expect(api.posts("/api/campaigns/spec")[0].body).toEqual({ brief_text: "ADD PROVIDED LOGO" });
    fireEvent.click(screen.getByRole("button", { name: "Create the campaign" }));
    await waitFor(() => expect(api.calls.some((c) => c.method === "POST" && c.path.endsWith("/api/campaigns") && c.body?.spec?.items?.length)).toBe(true));
  });
});
