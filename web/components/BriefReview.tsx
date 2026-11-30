"use client";

// "What I understood": the spec the brief extractor read, shown as a tabbed form (Campaign, Montage, Notes for the model, Advanced).
// Every field is in an explicit state (a value, not stated, or does not apply), never blank. Small sets are chips, lengths are ranges,
// numbers have steppers, and every change saves by itself with a small "Saved". Ignore keeps a rule visible; Delete removes a mistake.
// The same form runs before the campaign exists (changes are made here) and after (each change goes to the server through `onAction`).
import { ActionIcon, Alert, Badge, Button, Chip, Group, Menu, NumberInput, RangeSlider, SegmentedControl, Stack, Tabs, TagsInput, Text, Textarea, TextInput } from "@mantine/core";
import { IconDots } from "@tabler/icons-react";
import { useEffect, useRef, useState } from "react";

import { addOwnItem, applyLocal, counts, fieldState, itemsOf, keyName, LAYER_TAB, LAYERS, LENGTH_PRESETS, plainUnclear, previewDecisions, resolveConflict, TAB_ORDER, textToValue, valueToText, words,
  type FormAction, type FormTab, type Lang, type Spec, type SpecItem, type SpecLink } from "@/lib/briefSpec";

type W = ReturnType<typeof words>;
export type FormActionHandler = (action: FormAction, item: SpecItem, value?: any) => Promise<void> | void;

const PLATFORMS: [string, string][] = [["tiktok", "TikTok"], ["instagram", "Instagram"], ["youtube_shorts", "YouTube Shorts"]];
const ENUMS: Record<string, [string, [string, string]][]> = {
  "payout.model": [["cpm", ["Per 1,000 views", "لكل 1000 مشاهدة"]], ["flat", ["Flat fee", "مبلغ ثابت"]], ["per_view", ["Per view", "لكل مشاهدة"]], ["retainer", ["Retainer", "اشتراك شهري"]]],
  "captions.disclosure_policy": [["required", ["Required", "مطلوب"]], ["forbidden", ["Not allowed", "ممنوع"]], ["unspecified", ["Not mentioned", "غير مذكور"]]],
  "assets.logo_type": [["static", ["Still", "ثابت"]], ["animated", ["Animated", "متحرك"]], ["green_screen", ["Green screen", "شاشة خضراء"]]],
  "audience.language": [["en", ["English", "الإنجليزية"]], ["ar", ["Arabic", "العربية"]]],
};
const NUMBERS = new Set(["payout.rate_per_1k", "payout.min_payout", "payout.min_qualifying_views", "payout.max_per_clip", "payout.max_per_creator", "payout.max_per_platform", "payout.budget_total",
  "payout.budget_used_pct", "payout.budget_used", "payout.budget_remaining", "submission.within_minutes", "performance.min_engagement_pct", "performance.min_views"]);
const BOOLS = new Set(["sources.approved_only", "submission.duplicates_rejected", "submission.drafts_preapproval"]);
const LISTS = new Set(["payout.payment_methods", "audience.forbidden_regions", "content.allowed_categories", "captions.required_hashtags", "captions.required_mentions"]);

const labelOf = (item: SpecItem, w: W) => w.keys[keyName(item.key)] ?? keyName(item.key).replace(/_/g, " ");

/** "Saved" for two seconds after a change. */
function useSaved() {
  const [saved, setSaved] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  useEffect(() => () => { if (timer.current) clearTimeout(timer.current); }, []);
  return { saved, flash: () => { setSaved(true); if (timer.current) clearTimeout(timer.current); timer.current = setTimeout(() => setSaved(false), 2200); } };
}

/** The answer control that fits the field: chips for a small set, a stepper for a number, tags for a list, a switch-like Yes/No, text only where text is the answer. */
function ValueControl({ item, onCommit, lang }: { item: SpecItem; onCommit: (value: any) => void; lang: Lang }) {
  const ar = lang === "ar";
  const key = item.key;
  const value = item.value;
  const [text, setText] = useState(valueToText(value));
  useEffect(() => setText(valueToText(item.value)), [item.value]);

  if (key === "platforms.allowed") {
    const current: string[] = Array.isArray(value) ? value : [];
    return (
      <Chip.Group multiple value={current} onChange={(v) => v.length > 0 && onCommit(v)}>
        <Group gap="xs">{PLATFORMS.map(([id, name]) => <Chip key={id} value={id}>{name}</Chip>)}</Group>
      </Chip.Group>
    );
  }
  if (ENUMS[key]) {
    return (
      <Chip.Group value={typeof value === "string" ? value : null} onChange={(v) => v && onCommit(v)}>
        <Group gap="xs">{ENUMS[key].map(([id, names]) => <Chip key={id} value={id}>{names[ar ? 1 : 0]}</Chip>)}</Group>
      </Chip.Group>
    );
  }
  if (BOOLS.has(key)) {
    return (
      <Chip.Group value={value === true ? "yes" : value === false ? "no" : null} onChange={(v) => v && onCommit(v === "yes")}>
        <Group gap="xs"><Chip value="yes">{ar ? "نعم" : "Yes"}</Chip><Chip value="no">{ar ? "لا" : "No"}</Chip></Group>
      </Chip.Group>
    );
  }
  if (NUMBERS.has(key) || key === "length.min_s" || key === "length.max_s" || typeof value === "number") {
    return <NumberInput aria-label={labelOf(item, words(lang))} value={typeof value === "number" ? value : ""} min={0} allowNegative={false} thousandSeparator="," w={180}
      onChange={(v) => { if (typeof v === "number") onCommit(v); }} />;
  }
  if (LISTS.has(key) || Array.isArray(value)) {
    return <TagsInput aria-label={labelOf(item, words(lang))} value={Array.isArray(value) ? value.map(String) : []} onChange={(v) => v.length > 0 && onCommit(v)} splitChars={[","]} />;
  }
  if (value && typeof value === "object") {
    const fields = Object.entries(value as Record<string, any>);
    return (
      <Stack gap="xs">
        {fields.map(([k, v]) => (
          <TextInput key={k} label={k.replace(/_/g, " ")} dir="auto" defaultValue={valueToText(v)}
            onBlur={(e) => { const next = textToValue(e.currentTarget.value, v); if (next !== null && JSON.stringify(next) !== JSON.stringify(v)) onCommit({ ...value, [k]: next }); }} />
        ))}
      </Stack>
    );
  }
  return (
    <Textarea aria-label={labelOf(item, words(lang))} dir="auto" autosize minRows={1} maxRows={6} value={text} onChange={(e) => setText(e.currentTarget.value)}
      onBlur={() => { if (text.trim() && text.trim() !== valueToText(value)) onCommit(textToValue(text, value)); }} />
  );
}

/** One field: its label, the three explicit states, the control, the sentence it came from, and a menu for ignore or delete. */
function Field({ item, lang, act, error }: { item: SpecItem; lang: Lang; act: FormActionHandler; error?: string }) {
  const w = words(lang);
  const ar = lang === "ar";
  const state = fieldState(item);
  const [choosing, setChoosing] = useState(false);   // "Value" picked while nothing is stored yet: the control shows, nothing is saved until it has a value
  const label = labelOf(item, w);
  const gone = item.dismissed;
  const ignored = item.ignored && !gone;
  const showControl = state === "value" || choosing;

  if (gone) {
    return (
      <Group justify="space-between" wrap="nowrap" py={6}>
        <Text size="sm" c="dimmed" td="line-through">{label}</Text>
        <Button variant="subtle" size="compact-sm" onClick={() => act("restore", item)}>{w.restore}</Button>
      </Group>
    );
  }
  return (
    <Stack gap={6} py="sm" style={{ borderTop: "1px solid var(--mantine-color-default-border)", opacity: ignored ? 0.6 : 1 }} data-testid="field" data-key={item.key} data-state={state}>
      <Group justify="space-between" wrap="nowrap" align="center">
        <Text fw={600} size="sm" id={`f-${item.id}`}>{label}{ignored && <Badge ms={8} size="sm" color="gray">{ar ? "متجاهَل" : "Ignored"}</Badge>}</Text>
        <Menu position="bottom-end" withinPortal>
          <Menu.Target><ActionIcon variant="subtle" size={32} aria-label={ar ? `خيارات ${label}` : `Options for ${label}`}><IconDots size={18} /></ActionIcon></Menu.Target>
          <Menu.Dropdown>
            {ignored ? <Menu.Item onClick={() => act("restore", item)}>{w.restore}</Menu.Item>
              : <Menu.Item onClick={() => act("ignore", item)}><Text size="sm">{ar ? "تجاهل" : "Ignore"}</Text><Text size="xs" c="dimmed">{ar ? "تبقى ظاهرة ولا تُستخدم" : "Stays visible, not used"}</Text></Menu.Item>}
            <Menu.Item color="red" onClick={() => act("delete", item)}><Text size="sm">{ar ? "احذف (كان خطأً)" : "Delete (my mistake)"}</Text><Text size="xs" c="dimmed">{ar ? "تُحذف تماماً" : "Removes it for good"}</Text></Menu.Item>
          </Menu.Dropdown>
        </Menu>
      </Group>
      <SegmentedControl size="xs" aria-labelledby={`f-${item.id}`} value={choosing ? "value" : state} style={{ alignSelf: "flex-start" }}
        data={[{ value: "value", label: ar ? "قيمة" : "Value" }, { value: "not_stated", label: ar ? "غير مذكور" : "Not stated" }, { value: "not_applicable", label: ar ? "لا ينطبق" : "Does not apply" }]}
        onChange={(v) => { if (v === "value") setChoosing(true); else { setChoosing(false); void act(v as FormAction, item); } }} />
      {state === "not_stated" && !choosing && <Text size="sm" c="dimmed">{plainUnclear(label, lang)}</Text>}
      {state === "not_applicable" && !choosing && <Text size="sm" c="dimmed">{ar ? "لا ينطبق على هذه الحملة." : "Does not apply to this campaign."}</Text>}
      {item.status === "conflict" && <ConflictPick item={item} lang={lang} act={act} />}
      {showControl && item.status !== "conflict" && <ValueControl item={item} lang={lang} onCommit={(v) => { setChoosing(false); void act("set", item, v); }} />}
      {item.source_quote && state === "value" && <Text size="xs" c="dimmed" dir="auto" style={{ borderInlineStart: "3px solid var(--mantine-color-default-border)", paddingInlineStart: 10 }} aria-label={w.fromBrief}>{item.source_quote}</Text>}
      {item.changed_by === "owner" && state === "value" && <Text size="xs" c="dimmed">{ar ? "عدّلتَه أنت" : "Changed by you"}</Text>}
      {error && <Text size="sm" c="red" role="alert">{error}</Text>}
    </Stack>
  );
}

function ConflictPick({ item, lang, act }: { item: SpecItem; lang: Lang; act: FormActionHandler }) {
  const w = words(lang);
  const alt = (item.alternatives ?? [])[0];
  return (
    <Group grow align="stretch">
      <Alert color="yellow" title={w.ruleReading}><Text fw={600} dir="auto">{valueToText(item.value)}</Text><Button mt="xs" size="compact-md" variant="default" onClick={() => act("set", item, item.value)}>{w.useThis}</Button></Alert>
      {alt && <Alert color="yellow" title={w.aiReading}><Text fw={600} dir="auto">{valueToText(alt.value)}</Text><Button mt="xs" size="compact-md" variant="default" onClick={() => act("set", item, alt.value)}>{w.useThis}</Button></Alert>}
    </Group>
  );
}

/** Clip length as one range: preset chips (15-30, 30-45, 45-60, 60-90 s) and a slider for any other range. */
function LengthField({ items, lang, act }: { items: SpecItem[]; lang: Lang; act: FormActionHandler }) {
  const ar = lang === "ar";
  const min = items.find((i) => i.key === "length.min_s"), max = items.find((i) => i.key === "length.max_s");
  const lo = typeof min?.value === "number" ? min.value : null, hi = typeof max?.value === "number" ? max.value : null;
  const [range, setRange] = useState<[number, number]>([lo ?? 15, hi ?? 60]);
  useEffect(() => setRange([lo ?? 15, hi ?? 60]), [lo, hi]);
  const commit = (r: [number, number]) => { if (min) void act("set", min, r[0]); if (max) void act("set", max, r[1]); };
  const preset = LENGTH_PRESETS.find(([a, b]) => a === lo && b === hi);
  const state = (min && fieldState(min)) ?? "not_stated";
  return (
    <Stack gap={8} py="sm" data-testid="field" data-key="length" data-state={state}>
      <Group justify="space-between">
        <Text fw={600} size="sm">{ar ? "طول المقطع" : "Clip length"}</Text>
        <Text size="sm" c="dimmed">{lo !== null || hi !== null ? `${lo ?? "?"}–${hi ?? "?"} ${ar ? "ث" : "s"}` : ar ? "تلقائي" : "Auto"}</Text>
      </Group>
      <Chip.Group value={preset ? `${preset[0]}-${preset[1]}` : null} onChange={(v) => { if (!v) return; const [a, b] = v.split("-").map(Number); setRange([a, b]); commit([a, b]); }}>
        <Group gap="xs">{LENGTH_PRESETS.map(([a, b]) => <Chip key={a} value={`${a}-${b}`}>{a}–{b} {ar ? "ث" : "s"}</Chip>)}</Group>
      </Chip.Group>
      <RangeSlider aria-label={ar ? "طول المقطع" : "Clip length"} min={5} max={180} step={1} minRange={1} value={range} onChange={setRange} onChangeEnd={commit} color="lime.3" />
      <Text size="xs" c="dimmed">{ar ? "التلقائي هو الافتراضي حتى تختار." : "Auto is used until you pick a range."}</Text>
    </Stack>
  );
}

function NotesTab({ spec, lang, act, onAdd }: { spec: Spec; lang: Lang; act: FormActionHandler; onAdd: (text: string) => void }) {
  const ar = lang === "ar";
  const notes = spec.items.filter((i) => i.key === "edit_style.guidance");
  const [text, setText] = useState("");
  return (
    <Stack gap="sm">
      <Text size="sm" c="dimmed">{ar ? "اكتب ما تريده من النموذج لهذه الحملة: أسلوب المونتاج، ماذا يُقصّ، النبرة. يُقرأ عند صنع كل مقطع." : "Tell the model what you want for this campaign: editing style, what to cut, tone. It is read when each clip is made."}</Text>
      {notes.map((n) => <Field key={n.id} item={n} lang={lang} act={act} />)}
      <Textarea label={ar ? "ملاحظة جديدة" : "New note"} dir="auto" value={text} onChange={(e) => setText(e.currentTarget.value)} placeholder={ar ? "مثال: قصّ سريع، ابدأ دائماً بالجملة الأقوى" : "Example: fast cuts, always start on the strongest sentence"} />
      <Group><Button variant="default" disabled={!text.trim()} onClick={() => { onAdd(text.trim()); setText(""); }}>{ar ? "أضف الملاحظة" : "Add note"}</Button></Group>
    </Stack>
  );
}

const SHOWN_LINK_KINDS = ["example_clip", "footage", "reference_file", "logo_asset_folder", "guidelines_doc", "content_bank_video", "campaign_page", "submission_page"];
const NEEDS_TEXT = ["guidelines_doc", "campaign_page"];   // only a page of words can need a paste; an image, icon or profile never does

function LinkRow({ link, w, onPaste, lang }: { link: SpecLink; w: W; onPaste: (url: string, text: string) => void; lang: Lang }) {
  const [text, setText] = useState("");
  const waiting = link.fetch.status === "needs_paste" && NEEDS_TEXT.includes(link.kind);
  return (
    <Stack gap={4} py="xs" style={{ borderTop: "1px solid var(--mantine-color-default-border)" }}>
      <Group justify="space-between" wrap="nowrap" align="flex-start">
        <Text size="sm" fw={600}>{w.kinds[link.kind] ?? link.kind}</Text>
        <Badge color={waiting ? "yellow" : link.fetch.status === "fetched" || link.fetch.status === "pasted" ? "green" : "gray"}>{waiting ? w.needsPaste : w.linkStatus[link.fetch.status] ?? link.fetch.status}</Badge>
      </Group>
      <Text size="xs" c="dimmed" dir="ltr" style={{ overflowWrap: "anywhere" }}>{link.url}</Text>
      {waiting && (
        <>
          <Text size="sm">{link.fetch.note}</Text>
          <Textarea dir="auto" aria-label={`${w.pasteHere} ${link.url}`} placeholder={w.pasteHere} value={text} onChange={(e) => setText(e.currentTarget.value)} />
          <Group><Button size="compact-md" disabled={!text.trim()} onClick={() => { onPaste(link.url, text); setText(""); }}>{w.addText}</Button></Group>
        </>
      )}
      {!waiting && lang === "ar" && null}
    </Stack>
  );
}

export function BriefReview({ spec, onChange, onPasteLink, onConfirm, busy = false, error = "", lang = "en", linksKept = 0, onAction, confirmLabel, hideConfirm = false }: {
  spec: Spec; onChange: (s: Spec) => void; onPasteLink: (url: string, text: string) => void; onConfirm?: () => void;
  busy?: boolean; error?: string; lang?: Lang; linksKept?: number;
  /** After the campaign exists every change goes to the server through this; without it the change is made here. */
  onAction?: FormActionHandler; confirmLabel?: string; hideConfirm?: boolean;
}) {
  const w = words(lang);
  const ar = lang === "ar";
  const c = counts(spec);
  const decisions = previewDecisions(spec, lang);
  const { saved, flash } = useSaved();
  const [tab, setTab] = useState<FormTab>("campaign");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const specRef = useRef(spec);
  specRef.current = spec;

  const act: FormActionHandler = async (action, item, value) => {
    setErrors((e) => ({ ...e, [item.id]: "" }));
    try {
      if (onAction) await onAction(action, item, value);
      else {
        const result = applyLocal(specRef.current, action, item.id, value);
        if ("error" in result) { setErrors((e) => ({ ...e, [item.id]: result.error })); return; }
        onChange(result.spec);
      }
      flash();
    } catch (e) { setErrors((all) => ({ ...all, [item.id]: e instanceof Error ? e.message : String(e) })); }
  };
  const addNote = async (text: string) => {
    if (onAction) { await onAction("set", { id: "", key: "edit_style.guidance" } as SpecItem, text); flash(); return; }
    onChange(addOwnItem(specRef.current, "edit_style.guidance", text)); flash();
  };

  const tabItems = (t: FormTab) => LAYERS.filter((l) => LAYER_TAB[l] === t && l !== "edit_style").map((l) => ({ layer: l, items: itemsOf(spec, l) })).filter((g) => g.items.length > 0);
  const tabName: Record<FormTab, string> = { campaign: ar ? "الحملة" : "Campaign", montage: ar ? "المونتاج" : "Montage", notes: ar ? "ملاحظات" : "Notes", advanced: ar ? "متقدّم" : "Advanced" };
  const needs = (t: FormTab) => tabItems(t).some((g) => g.items.some((i) => (i.status === "unclear" || i.status === "conflict") && !i.dismissed && ["payout.model", "platforms.allowed", "audience.language"].includes(i.key)));
  const links = spec.links.filter((l) => SHOWN_LINK_KINDS.includes(l.kind));

  return (
    <Stack gap="md" dir={ar ? "rtl" : "ltr"} aria-label={w.understood} role="region">
      <Group justify={onAction ? "flex-end" : "space-between"} wrap="nowrap">
        {!onAction && <div>
          <Text fw={700} size="lg">{w.understood}</Text>
          <Text size="sm" c="dimmed">{c.found} {w.itemsFound}{c.unclear > 0 && <> · <Text span c="red" fw={600}>{c.unclear} {w.needAnswers}</Text></>}{linksKept > 0 && <> · {linksKept} {w.linksKept}</>}</Text>
        </div>}
        <Text size="sm" c="dimmed" role="status" aria-live="polite" style={{ minWidth: 52, textAlign: "end" }}>{saved ? (ar ? "تم الحفظ" : "Saved") : ""}</Text>
      </Group>
      {spec.warnings.map((m) => <Alert key={m} color="yellow" role="status">{m}</Alert>)}
      {(spec.notices ?? []).map((n) => <Alert key={n.key} color="blue" role="status">{n.text}</Alert>)}
      {!onAction && decisions.length > 0 && (
        <Alert color="gray" title={w.willHappen}>
          <Stack gap={4}>{decisions.map((d) => <Text key={d} size="sm">{d}</Text>)}</Stack>
        </Alert>
      )}

      <Tabs value={tab} onChange={(v) => setTab((v as FormTab) ?? "campaign")} keepMounted={false}>
        <Tabs.List style={{ flexWrap: "nowrap", overflowX: "auto" }}>
          {TAB_ORDER.map((t) => <Tabs.Tab key={t} value={t} aria-label={t === "notes" ? (ar ? "ملاحظات للنموذج" : "Notes for the model") : undefined} rightSection={needs(t) ? <Badge size="xs" color="red" circle aria-label={ar ? "يحتاج إجابتك" : "Needs your answer"} /> : null}>{tabName[t]}</Tabs.Tab>)}
        </Tabs.List>

        {(["campaign", "montage", "advanced"] as FormTab[]).map((t) => (
          <Tabs.Panel key={t} value={t} pt="sm">
            {tabItems(t).map(({ layer, items }) => (
              <Stack key={layer} gap={0} mb="md">
                <Text fw={700} size="sm" c="dimmed" tt="uppercase" style={{ letterSpacing: "0.06em" }}>{w.layers[layer]}</Text>
                {layer === "length"
                  ? <LengthField items={items} lang={lang} act={act} />
                  : items.map((item) => <Field key={item.id} item={item} lang={lang} act={act} error={errors[item.id]} />)}
              </Stack>
            ))}
            {t === "montage" && <Text size="sm" c="dimmed">{ar ? "كل ما عدا ذلك (شكل العناوين والترجمة والتخطيط والموسيقى) تلقائي، ويمكن تغييره من الإعدادات. الشعار والنصوص على المقطع تجدها في «التراكبات» بصفحة الحملة." : "Everything else (hook look, captions, layout, music) is Auto and can be changed in Settings. The logo and text on the clip are under Overlays on the campaign page."}</Text>}
            {t === "advanced" && links.length > 0 && (
              <Stack gap={0} mt="md">
                <Text fw={700} size="sm" c="dimmed" tt="uppercase" style={{ letterSpacing: "0.06em" }}>{w.links}</Text>
                {links.map((l) => <LinkRow key={l.url} link={l} w={w} onPaste={onPasteLink} lang={lang} />)}
              </Stack>
            )}
            {tabItems(t).length === 0 && !(t === "advanced" && links.length > 0) && t !== "montage" && <Text size="sm" c="dimmed">{ar ? "لا شيء هنا لهذه الحملة." : "Nothing here for this campaign."}</Text>}
          </Tabs.Panel>
        ))}
        <Tabs.Panel value="notes" pt="sm"><NotesTab spec={spec} lang={lang} act={act} onAdd={addNote} /></Tabs.Panel>
      </Tabs>

      {error && <Text c="red" role="alert">{error}</Text>}
      {!hideConfirm && onConfirm && (
        <Button fullWidth color="lime.3" c="ink.9" loading={busy} disabled={busy || c.unclear > 0} onClick={onConfirm}>
          {busy ? w.reading : c.unclear > 0 ? w.confirmBlocked : confirmLabel ?? w.confirm}
        </Button>
      )}
    </Stack>
  );
}
export { resolveConflict };
