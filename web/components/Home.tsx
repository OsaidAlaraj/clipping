"use client";

import { Badge, Button, Group, Stack, Text, Title, UnstyledButton } from "@mantine/core";
import { IconChevronRight } from "@tabler/icons-react";
import Link from "next/link";

import { money } from "@/lib/api";
import { plainAlert } from "@/lib/alertText";
import { campaignStatus, STATUS_ORDER } from "@/lib/campaignStatus";
import { useData } from "@/lib/data";
import { useLang } from "@/lib/i18n";
import { useAdd } from "./Add";
import { useProgress } from "./Progress";
import { HomeSkeleton } from "./Skeleton";
import { Empty, UiIcon } from "./ui";

export type Card = {
  id: string; name: string; status: string; status_reason: string | null; marketplace: string; niche: string | null;
  rate_per_1k: number | null; fee_known: boolean; fee_pct?: number | null; est_net_rate_per_1k: number; budget_left_pct: number | null;
  hours_to_deadline: number | null; compliance_status: string; platforms: string[] | null; clips_ready: number;
  max_payout_per_clip?: number | null; unclear_fields: string[]; min_views_to_qualify?: number | null;
  is_practice?: boolean; language?: string | null;
};
type HomeData = {
  stories: { id: string; name: string; budget_left_pct: number | null; hours_to_deadline: number | null; clips_ready: number }[];
  today: { hours_logged: number; hours_cap: number; clips_accepted: number; posts_done: number; posts_due: number; to_review?: number };
  net_per_hour: { this_week: any; month_to_date: any; confidence: string };
  attention: { id: string; severity: string; message: string }[];
  campaigns: Card[];
  kill_switch: { active: boolean };
};

const TINTS = ["var(--mantine-color-lime-1)", "var(--mantine-color-violet-1)", "var(--mantine-color-orange-1)", "var(--mantine-color-blue-1)", "var(--mantine-color-yellow-1)", "var(--mantine-color-grape-1)"];
export function tintFor(id: string): string {
  let sum = 0;
  for (const ch of id) sum += ch.charCodeAt(0);
  return TINTS[sum % TINTS.length];
}
export function initials(name: string): string {
  return name.replace(/\(.*?\)/g, "").split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0]?.toUpperCase() ?? "").join("");
}
export function deadlineText(hours: number | null, tr: (en: string, ar: string) => string = (en) => en): string {
  if (hours === null) return tr("No deadline", "بلا موعد نهائي");
  if (hours < 0) return tr("Deadline passed", "انتهى الموعد");
  return hours < 72 ? tr(`${hours} h left`, `باقي ${hours} ساعة`) : tr(`${Math.round(hours / 24)} days left`, `باقي ${Math.round(hours / 24)} يوماً`);
}

/** Home shows what he must see in the first second: the one next action (and what it does), the worst alert, one status per campaign, one money line.
 *  Practice campaigns never feed the list or the counters (P54). */
export default function Home() {
  const { tr, rtl } = useLang();
  const home = useData<HomeData>("/api/home");
  const data = home.data ?? null;
  const progress = useProgress();
  const add = useAdd();

  if (!data || !progress.settled) {
    return home.error && !data ? <div className="page"><Title order={1} size="h2">{tr("Home", "الرئيسية")}</Title><Text c="dimmed">{tr("Could not load. Showing nothing until you are back online.", "تعذّر التحميل. لن يظهر شيء حتى يعود الاتصال.")}</Text></div> : <HomeSkeleton />;
  }
  const items = progress.data?.items ?? [];
  const real = data.campaigns.filter((c) => !c.is_practice);
  const rows = real.map((card) => ({ card, status: campaignStatus(card, items, tr) })).sort((a, b) => STATUS_ORDER[a.status.key] - STATUS_ORDER[b.status.key]);
  const toReview = real.reduce((n, c) => n + c.clips_ready, 0);
  const top = [...real].sort((a, b) => b.clips_ready - a.clips_ready)[0];
  const postsDue = real.length > 0 ? data.today.posts_due : 0;
  const worst = data.attention.find((a) => a.severity === "block") ?? data.attention[0];
  const week = data.net_per_hour.this_week;
  const perHour = week?.with_pending_per_hour === null || week?.with_pending_per_hour === undefined ? null : `$${Number(week.with_pending_per_hour).toFixed(2)}`;

  // One main thing to do, and it says what it does: review what is ready, else post what is accepted, else bring a video, else find work.
  const primary = toReview > 0 ? { href: "/review", label: tr(`Review ${toReview} ${toReview === 1 ? "clip" : "clips"}`, `راجع ${toReview} ${toReview === 1 ? "مقطع" : "مقاطع"}`), what: top ? top.name : "", why: tr("Swipe right to accept and post, left to reject.", "اسحب لليمين للقبول والنشر ولليسار للرفض.") }
    : postsDue > 0 ? { href: "/review?view=accepted", label: tr(`Post ${postsDue} ${postsDue === 1 ? "clip" : "clips"}`, `انشر ${postsDue} ${postsDue === 1 ? "مقطع" : "مقاطع"}`), what: tr("Accepted clips", "المقاطع المقبولة"), why: tr("They are waiting for your swipe to go out.", "بانتظار سحبتك لتنشر.") }
    : real.some((c) => c.status === "approved") ? { href: "#add", label: tr("Add a video", "أضف فيديو"), what: items.some((i) => i.state === "active" && !i.is_practice) ? tr("Clips are being made", "نصنع المقاطع الآن") : tr("Nothing to review", "لا شيء للمراجعة"), why: tr("Give a campaign a video to cut.", "أعطِ حملة فيديو لنقصّه.") }
    : { href: "/explore", label: tr("Find a campaign", "ابحث عن حملة"), what: tr("Start with a campaign", "ابدأ بحملة"), why: tr("You have no campaign yet.", "ليست لديك حملة بعد.") };

  return (
    <div className="page home-grid">
      <h1 className="sr-only">{tr("Home", "الرئيسية")}</h1>
      <Stack gap="lg" className="home-main enter">
        {data.kill_switch.active && <div className="banner block" role="alert">{tr("The kill switch is on. No new jobs run and ready-to-post clips are hidden.", "مفتاح الإيقاف مفعّل. لا مهام جديدة وتختفي المقاطع الجاهزة للنشر.")}</div>}

        <section className="hero" aria-label={tr("What to do now", "ماذا تفعل الآن")} data-testid="primary-action">
          <span className="eyebrow">{tr("Next", "التالي")}</span>
          <p className="big" dir="auto">{primary.what}</p>
          <p className="why">{primary.why}</p>
          {primary.href === "#add" ? <Button fullWidth onClick={() => add.open({ kind: "video" })}>{primary.label}</Button>
            : <Button component={Link} href={primary.href} fullWidth>{primary.label}</Button>}
        </section>

        {worst && (
          <UnstyledButton component={Link} href="/alerts" className="row-card" data-testid="worst-alert" style={{ borderColor: worst.severity === "block" ? "var(--urgent)" : undefined }}>
            <Group wrap="nowrap" gap="md">
              <Stack gap={2} style={{ flex: 1, minWidth: 0 }}>
                <Text fw={600}>{data.attention.length === 1 ? tr("1 alert needs you", "تنبيه واحد يحتاجك") : tr(`${data.attention.length} alerts need you`, `${data.attention.length} تنبيهات تحتاجك`)}</Text>
                <Text size="sm" c="dimmed" lineClamp={2} dir="auto">{plainAlert(worst.message).text}</Text>
              </Stack>
              <IconChevronRight size={18} style={{ transform: rtl ? "scaleX(-1)" : undefined, flex: "none" }} aria-hidden />
            </Group>
          </UnstyledButton>
        )}

        <section aria-label={tr("Campaigns", "الحملات")}>
          <Group justify="space-between" mb="sm">
            <Title order={2} size="h4">{tr("Campaigns", "الحملات")}</Title>
            <Text component={Link} href="/campaigns" size="sm" fw={600}>{tr("See all", "عرض الكل")}</Text>
          </Group>
          {rows.length === 0 ? (
            <Empty icon={UiIcon.flag} title={tr("No campaigns yet", "لا حملات بعد")} body={tr("Find one in Discover, or add one by pasting its brief.", "ابحث عن واحدة في اكتشف، أو أضف واحدة بلصق البريف.")}
              action={<Group justify="center"><Button component={Link} href="/explore">{tr("Discover", "اكتشف")}</Button><Button variant="default" onClick={() => add.open({ kind: "campaign" })}>{tr("Paste a brief", "الصق بريف")}</Button></Group>} />
          ) : (
            <Stack gap="sm">
              {rows.slice(0, 6).map(({ card, status }) => (
                <UnstyledButton key={card.id} component={Link} href={`/campaign?id=${card.id}`} className="row-card" data-testid="campaign-row" aria-label={`${card.name}. ${status.label}`}>
                  <Group wrap="nowrap" gap="md">
                    <span className="avatar-sm" style={{ background: tintFor(card.id) }} aria-hidden="true">{initials(card.name)}</span>
                    <Stack gap={2} style={{ flex: 1, minWidth: 0 }}>
                      <Text fw={600} truncate dir="auto">{card.name}</Text>
                      <Text size="sm" c="dimmed" truncate dir="auto">{status.detail || [card.rate_per_1k !== null ? `${money(card.rate_per_1k)} / 1k` : null, deadlineText(card.hours_to_deadline, tr)].filter(Boolean).join(" · ")}</Text>
                    </Stack>
                    <Badge color={status.color} data-status={status.key}>{status.label}</Badge>
                  </Group>
                </UnstyledButton>
              ))}
            </Stack>
          )}
        </section>

        {perHour && (
          <Group justify="space-between" aria-label={tr("Earnings", "الأرباح")} data-testid="money-line">
            <Text size="sm" c="dimmed">{tr("Net pay per hour this week", "صافي الأجر في الساعة هذا الأسبوع")}: <Text span fw={700} c="var(--mantine-color-text)">{perHour}</Text></Text>
            <Text component={Link} href="/ledger" size="sm" fw={600}>{tr("Ledger", "السجل المالي")}</Text>
          </Group>
        )}
      </Stack>
    </div>
  );
}
