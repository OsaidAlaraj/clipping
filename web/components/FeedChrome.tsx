"use client";

// Everything around the clip in the Videos screen except the clip itself: the filter bar (to review, accepted, saved, rejected, and which campaigns),
// the three-dots menu with all the details, and the drawers it opens. The clip and accept / reject are the screen; the rest is one tap away (owner, P47).
import { ActionIcon, Badge, Button, Checkbox, Drawer, Group, Menu, Popover, ScrollArea, Stack, Text } from "@mantine/core";
import { IconBookmark, IconBookmarkFilled, IconDots, IconFilter } from "@tabler/icons-react";
import { useSyncExternalStore } from "react";

import type { Clip } from "@/lib/api";
import { money, PLATFORM_LABEL } from "@/lib/api";
import { qualityText, useLang } from "@/lib/i18n";

export type View = "review" | "accepted" | "saved" | "rejected";
export const VIEWS: View[] = ["review", "accepted", "saved", "rejected"];

// ---------------------------------------------------------------- Save is a mark, not a decision: the clip stays where it is (P48)

const SAVED_KEY = "clipping_saved_clips";
const listeners = new Set<() => void>();
let snapshot: string[] | null = null;
function readSaved(): string[] {
  if (snapshot) return snapshot;
  try { const raw = JSON.parse(localStorage.getItem(SAVED_KEY) ?? "[]"); snapshot = Array.isArray(raw) ? raw.filter((x) => typeof x === "string") : []; } catch { snapshot = []; }
  return snapshot!;
}
export function toggleSaved(id: string): boolean {
  const now = readSaved();
  const on = !now.includes(id);
  snapshot = on ? [...now, id] : now.filter((x) => x !== id);
  try { localStorage.setItem(SAVED_KEY, JSON.stringify(snapshot)); } catch { /* storage unavailable: the mark lasts until the page closes */ }
  listeners.forEach((fn) => fn());
  return on;
}
export function resetSavedForTests() { snapshot = null; listeners.forEach((fn) => fn()); }
export function useSavedMarks(): string[] {
  return useSyncExternalStore((fn) => { listeners.add(fn); return () => { listeners.delete(fn); }; }, readSaved, () => []);
}

// ---------------------------------------------------------------- status in plain words

const STATUS: Record<string, [string, string, string]> = {
  ready_for_review: ["To review", "للمراجعة", "gray"], accepted: ["Accepted", "مقبول", "blue"], ready_to_post: ["Ready to post", "جاهز للنشر", "blue"],
  queued: ["Scheduled", "مجدول", "blue"], posted: ["Posted", "منشور", "green"], rejected: ["Rejected", "مرفوض", "red"], review_later: ["Saved for later", "محفوظ لوقت لاحق", "yellow"],
  failed: ["Posting failed", "فشل النشر", "red"],
};
export function statusWord(status: string, lang: "en" | "ar"): { label: string; color: string } {
  const row = STATUS[status];
  return row ? { label: row[lang === "ar" ? 1 : 0], color: row[2] } : { label: status.replace(/_/g, " "), color: "gray" };
}

// ---------------------------------------------------------------- filter bar

export function FeedFilterBar({ view, onView, counts, campaigns, selected, onSelected }: {
  view: View; onView: (v: View) => void; counts: Partial<Record<View, number>>;
  campaigns: { id: string; name: string }[]; selected: string[]; onSelected: (ids: string[]) => void;
}) {
  const { tr } = useLang();
  const names: Record<View, string> = { review: tr("To review", "للمراجعة"), accepted: tr("Accepted", "المقبولة"), saved: tr("Saved", "المحفوظة"), rejected: tr("Rejected", "المرفوضة") };
  return (
    <div className="feed-filters" role="tablist" aria-label={tr("Which clips", "أي مقاطع")}>
      {VIEWS.map((v) => (
        <button key={v} role="tab" aria-selected={view === v} className={`feed-tab${view === v ? " on" : ""}`} onClick={() => onView(v)}>
          {names[v]}{counts[v] ? <span className="n">{counts[v]}</span> : null}
        </button>
      ))}
      {campaigns.length > 1 && (
        <Popover position="bottom-end" withinPortal shadow="md">
          <Popover.Target>
            <ActionIcon variant="filled" color="dark" radius="xl" size={36} aria-label={tr("Choose campaigns", "اختر الحملات")}>
              <IconFilter size={16} />{selected.length > 0 && <Badge size="xs" circle ms={2} color="lime" c="ink.9">{selected.length}</Badge>}
            </ActionIcon>
          </Popover.Target>
          <Popover.Dropdown>
            <Stack gap="xs" maw={280}>
              <Text fw={600} size="sm">{tr("Campaigns", "الحملات")}</Text>
              <ScrollArea.Autosize mah={260}>
                <Checkbox.Group value={selected} onChange={onSelected}>
                  <Stack gap={8}>{campaigns.map((c) => <Checkbox key={c.id} value={c.id} label={c.name} />)}</Stack>
                </Checkbox.Group>
              </ScrollArea.Autosize>
              <Button variant="subtle" size="compact-sm" onClick={() => onSelected([])} disabled={selected.length === 0}>{tr("All campaigns", "كل الحملات")}</Button>
            </Stack>
          </Popover.Dropdown>
        </Popover>
      )}
    </div>
  );
}

// ---------------------------------------------------------------- the three-dots menu and the save mark

export function SaveMark({ clipId, saved }: { clipId: string; saved: boolean }) {
  const { tr } = useLang();
  return (
    <ActionIcon variant="filled" color="dark" radius="xl" size={40} aria-pressed={saved} aria-label={saved ? tr("Saved. Tap to unsave", "محفوظ. اضغط لإلغاء الحفظ") : tr("Save", "احفظ")} onClick={() => toggleSaved(clipId)}>
      {saved ? <IconBookmarkFilled size={18} /> : <IconBookmark size={18} />}
    </ActionIcon>
  );
}

export type MenuActions = {
  onWhy: () => void; onDetails: () => void; onRules: () => void; onEdit?: () => void; onHooks?: () => void; onFullScreen: () => void; onSound: () => void; onShuffle?: () => void;
  onFiltered?: () => void; filteredCount: number; onStop?: () => void; onSave: () => void;
};

export function ClipMenu({ clip, position, total, saved, soundOn, actions }: { clip: Clip; position: number; total: number; saved: boolean; soundOn: boolean; actions: MenuActions }) {
  const { t, tr } = useLang();
  return (
    <Menu position="bottom-end" withinPortal shadow="md" width={260} zIndex={400}>
      <Menu.Target>
        <ActionIcon variant="filled" color="dark" radius="xl" size={40} aria-label={tr("More about this clip", "المزيد عن هذا المقطع")}><IconDots size={18} /></ActionIcon>
      </Menu.Target>
      <Menu.Dropdown>
        <Menu.Label>{tr(`Clip ${position} of ${total}`, `المقطع ${position} من ${total}`)}</Menu.Label>
        <Menu.Item onClick={actions.onWhy}>{tr("Why the AI chose this clip", "لماذا اختار الذكاء هذا المقطع")}</Menu.Item>
        <Menu.Item onClick={actions.onDetails}>{tr("Details and caption", "التفاصيل والوصف")}</Menu.Item>
        <Menu.Item onClick={actions.onRules}>{clip.compliance_status === "pass" ? tr("Rules check: OK", "فحص القواعد: سليم") : tr("Rules check", "فحص القواعد")}</Menu.Item>
        {actions.onEdit && <Menu.Item onClick={actions.onEdit} aria-label={t("edit")}>{t("edit")}</Menu.Item>}
        {actions.onHooks && <Menu.Item onClick={actions.onHooks} aria-label={t("hooks")}>{t("hooks")}</Menu.Item>}
        <Menu.Divider />
        <Menu.Item onClick={actions.onSave}>{saved ? tr("Remove the saved mark", "أزل علامة الحفظ") : tr("Save (keeps it here)", "احفظ (يبقى هنا)")}</Menu.Item>
        <Menu.Item onClick={actions.onFullScreen} aria-label={t("fullScreen")}>{t("fullScreen")}</Menu.Item>
        <Menu.Item onClick={actions.onSound}>{soundOn ? t("mute") : t("soundOn")}</Menu.Item>
        {actions.onShuffle && <Menu.Item onClick={actions.onShuffle}>{t("shuffle")}</Menu.Item>}
        {actions.onFiltered && actions.filteredCount > 0 && <Menu.Item onClick={actions.onFiltered}>{t("filtered")} {actions.filteredCount}</Menu.Item>}
        {actions.onStop && <Menu.Item onClick={actions.onStop}>{t("stopHere")}</Menu.Item>}
      </Menu.Dropdown>
    </Menu>
  );
}

// ---------------------------------------------------------------- drawers

export function WhyDrawer({ clip, opened, onClose, plainMoment }: { clip: Clip; opened: boolean; onClose: () => void; plainMoment: (s: string) => string }) {
  const { tr, lang } = useLang();
  return (
    <Drawer opened={opened} onClose={onClose} position="bottom" size="auto" title={tr("Why the AI chose this clip", "لماذا اختار الذكاء هذا المقطع")} zIndex={400} radius="lg">
      <Stack gap="sm" pb="md">
        {clip.moment_reason ? <Text dir="auto">{plainMoment(clip.moment_reason)}</Text> : <Text c="dimmed">{tr("The reason was not recorded for this clip.", "لم يُسجَّل سبب لهذا المقطع.")}</Text>}
        {clip.quality && <Text size="sm" dir="auto" data-testid="quality" className={clip.quality.weak ? "weak" : undefined} c={clip.quality.weak ? "yellow.9" : undefined} fw={clip.quality.weak ? 600 : undefined}>{qualityText(clip.quality, lang)}</Text>}
        {clip.priority_reason && <Text size="sm" c="dimmed" dir="auto">{clip.priority_reason}</Text>}
        {clip.hook_text && <Text size="sm" dir="auto"><Text span fw={600}>{tr("Hook", "العنوان")}: </Text>{clip.hook_text}</Text>}
      </Stack>
    </Drawer>
  );
}

export function DetailsDrawer({ clip, opened, onClose, status, showPay, onEdit }: { clip: Clip; opened: boolean; onClose: () => void; status?: string; showPay: boolean; onEdit?: () => void }) {
  const { t, tr, lang } = useLang();
  const word = statusWord(status ?? clip.status, lang);
  const targets = clip.post_targets ?? [];
  return (
    <Drawer opened={opened} onClose={onClose} position="bottom" size="auto" title={clip.campaign_name} zIndex={400} radius="lg">
      <Stack gap="sm" pb="md">
        <Group gap="xs"><Badge color={word.color}>{word.label}</Badge>{clip.is_practice && <Badge color="gray">{tr("Practice", "تجريبية")}</Badge>}</Group>
        <Group gap="md" wrap="wrap">
          <Text size="sm"><Text span c="dimmed">{tr("Account", "الحساب")}: </Text>{clip.account_handle ? `@${clip.account_handle}` : tr("none yet", "لا حساب بعد")}</Text>
          <Text size="sm"><Text span c="dimmed">{tr("Platform", "المنصّة")}: </Text>{clip.platform ? PLATFORM_LABEL[clip.platform] ?? clip.platform : tr("none yet", "لا منصّة بعد")}</Text>
          <Text size="sm"><Text span c="dimmed">{tr("Language", "اللغة")}: </Text>{clip.language === "ar" ? tr("Arabic", "العربية") : tr("English", "الإنجليزية")}</Text>
          {clip.duration_s ? <Text size="sm"><Text span c="dimmed">{tr("Length", "الطول")}: </Text>{Math.round(Number(clip.duration_s))} {tr("s", "ث")}</Text> : null}
        </Group>
        {targets.length > 0 && <Text size="sm" dir="auto" data-testid="targets">{t("swipePostsTo")} {targets.map((x) => `${x.label} @${x.handle}${x.manual ? ` (${t("manualWord")})` : ""}`).join(", ")}</Text>}
        {showPay && clip.rate_per_1k ? <Text size="sm">{money(clip.rate_per_1k)} {tr("per 1,000 views", "لكل 1000 مشاهدة")}</Text> : null}
        <div>
          <Text size="sm" c="dimmed">{tr("Caption", "الوصف")}</Text>
          <Text dir="auto" style={{ whiteSpace: "pre-wrap" }}>{clip.caption_text || tr("No caption yet", "لا وصف بعد")}</Text>
        </div>
        {onEdit && <Group><Button variant="default" onClick={() => { onClose(); onEdit(); }}>{tr("Edit the caption", "عدّل الوصف")}</Button></Group>}
      </Stack>
    </Drawer>
  );
}
