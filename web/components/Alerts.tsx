"use client";

import { Badge, Button, Group, Menu, Stack, Text, Title } from "@mantine/core";
import { IconDots } from "@tabler/icons-react";
import Link from "next/link";
import { useMemo } from "react";

import { api, ApiError } from "@/lib/api";
import { plainAlert } from "@/lib/alertText";
import { useData } from "@/lib/data";
import { useLang } from "@/lib/i18n";
import type { Card } from "./Home";
import { RowsSkeleton } from "./Skeleton";
import { Empty, PageHead, UiIcon } from "./ui";

export type AlertRow = { id: string; type?: string; severity: string; entity_type?: string | null; entity_id?: string | null; message: string; created_at: string };
type Folded = { key: string; first: AlertRow; ids: string[]; count: number; text: string; campaignId: string | null; campaignName: string };

/** One action per alert, chosen from what the alert is about (the server tells us the kind of thing in entity_type). */
export function alertAction(alert: AlertRow, campaignId: string | null, tr: (en: string, ar: string) => string): { href: string; label: string } | null {
  switch (alert.entity_type) {
    case "campaigns": return { href: `/campaign?id=${alert.entity_id}`, label: tr("Open campaign", "افتح الحملة") };
    case "clips": return { href: campaignId ? `/review?campaign=${campaignId}` : "/review", label: tr("Open the clip", "افتح المقطع") };
    case "source_assets": return { href: `/transcript?id=${alert.entity_id}`, label: tr("Open the video", "افتح الفيديو") };
    case "payouts": return { href: "/ledger", label: tr("Open the ledger", "افتح السجل") };
    default: return campaignId ? { href: `/campaign?id=${campaignId}`, label: tr("Open campaign", "افتح الحملة") } : null;
  }
}

/** Alerts, grouped by campaign (worst first), repeats folded into one row with a count, each with the true cause in one sentence and one action button. */
export function foldAlerts(alerts: AlertRow[], campaigns: Card[]): { name: string; id: string | null; rows: Folded[] }[] {
  const byId = new Map(campaigns.map((c) => [c.id, c]));
  const named = (message: string) => campaigns.find((c) => message.startsWith(`${c.name}:`) || message.startsWith(`"${c.name}"`));
  const groups = new Map<string, { name: string; id: string | null; rows: Map<string, Folded> }>();
  for (const alert of alerts) {
    const owner = alert.entity_type === "campaigns" ? byId.get(String(alert.entity_id)) : named(alert.message);
    const gid = owner?.id ?? "";
    const group = groups.get(gid) ?? { name: owner?.name ?? "", id: owner?.id ?? null, rows: new Map() };
    const text = plainAlert(alert.message).text;
    const key = `${alert.type ?? ""}|${text}`;
    const row = group.rows.get(key);
    if (row) { row.ids.push(alert.id); row.count += 1; } else group.rows.set(key, { key, first: alert, ids: [alert.id], count: 1, text, campaignId: owner?.id ?? null, campaignName: owner?.name ?? "" });
    groups.set(gid, group);
  }
  const rank = (severity: string) => (severity === "block" ? 0 : severity === "warn" ? 1 : 2);
  const worst = (rows: Folded[]) => (rows.some((r) => r.first.severity === "block") ? 0 : rows.some((r) => r.first.severity === "warn") ? 1 : 2);
  return [...groups.values()].map((g) => ({ name: g.name, id: g.id, rows: [...g.rows.values()].sort((a, b) => rank(a.first.severity) - rank(b.first.severity)) })).sort((a, b) => worst(a.rows) - worst(b.rows) || (a.name === "" ? 1 : 0) - (b.name === "" ? 1 : 0));
}

export function Alerts() {
  const { tr, lang } = useLang();
  const alerts = useData<{ alerts: AlertRow[] }>("/api/alerts");
  const home = useData<{ campaigns: Card[] }>("/api/home");
  const groups = useMemo(() => foldAlerts(alerts.data?.alerts ?? [], home.data?.campaigns ?? []), [alerts.data, home.data]);
  const act = async (ids: string[], path: "ack" | "snooze") => {
    await Promise.all(ids.map((id) => api(`/api/alerts/${id}/${path}`, { body: path === "snooze" ? { hours: 4 } : {} }).catch(() => undefined)));
    void alerts.reload();
  };
  const level = (severity: string) => (severity === "block" ? tr("Needs you", "يحتاجك") : severity === "warn" ? tr("Heads up", "تنبيه") : tr("Info", "معلومة"));
  const color = (severity: string) => (severity === "block" ? "red" : severity === "warn" ? "yellow" : "blue");
  const error = alerts.error && !alerts.data ? (alerts.error instanceof ApiError ? alerts.error.message : tr("No connection.", "لا يوجد اتصال.")) : "";

  return (
    <div className="page">
      <PageHead title={tr("Alerts", "التنبيهات")} back="/" />
      {error && <Text c="red">{error}</Text>}
      {!alerts.data && !error && <RowsSkeleton rows={2} />}
      {alerts.data?.alerts.length === 0 && <Empty icon={UiIcon.flag} title={tr("All clear", "كل شيء تمام")} body={tr("Nothing needs you right now. New problems show up here and as a dot on the bell.", "لا شيء يحتاجك الآن. المشاكل الجديدة تظهر هنا وكنقطة على الجرس.")} />}
      <Stack gap="lg">
        {groups.map((group) => (
          <section key={group.id ?? "general"} aria-label={group.name || tr("General", "عام")}>
            <Title order={2} size="h5" mb="xs" dir="auto">{group.id ? <Link href={`/campaign?id=${group.id}`}>{group.name}</Link> : group.name || tr("General", "عام")}</Title>
            <Stack gap="sm">
              {group.rows.map((row) => {
                const action = alertAction(row.first, row.campaignId, tr);
                const raw = plainAlert(row.first.message);
                return (
                  <div key={row.key} className="row-card" data-testid="alert">
                    <Stack gap="xs">
                      <Group justify="space-between" wrap="nowrap">
                        <Group gap="xs"><Badge color={color(row.first.severity)}>{level(row.first.severity)}</Badge>{row.count > 1 && <Badge variant="outline" color="gray">×{row.count}</Badge>}</Group>
                        <Text size="xs" c="dimmed">{new Date(row.first.created_at).toLocaleDateString(lang === "ar" ? "ar" : "en", { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" })}</Text>
                      </Group>
                      <Text dir="auto">{row.text}</Text>
                      {raw.text !== row.first.message && <details><Text component="summary" size="xs" c="dimmed">{tr("Technical details", "تفاصيل تقنية")}</Text><Text size="xs" c="dimmed" dir="auto">{row.first.message}</Text></details>}
                      <Group justify="space-between" wrap="nowrap">
                        {action ? <Button component={Link} href={action.href} color="lime.3" c="ink.9" size="compact-lg">{action.label}</Button> : <span />}
                        <Group gap="xs" wrap="nowrap">
                          <Button variant="default" size="compact-lg" onClick={() => act(row.ids, "ack")}>{row.count > 1 ? tr("Done with all", "تم الكل") : tr("Done", "تم")}</Button>
                          {row.first.severity !== "block" && (
                            <Menu position="bottom-end" withinPortal>
                              <Menu.Target><Button variant="subtle" size="compact-lg" px={8} aria-label={tr("More", "المزيد")}><IconDots size={18} /></Button></Menu.Target>
                              <Menu.Dropdown><Menu.Item onClick={() => act(row.ids, "snooze")}>{tr("Remind me in 4 hours", "ذكّرني بعد 4 ساعات")}</Menu.Item></Menu.Dropdown>
                            </Menu>
                          )}
                        </Group>
                      </Group>
                    </Stack>
                  </div>
                );
              })}
            </Stack>
          </section>
        ))}
      </Stack>
    </div>
  );
}
