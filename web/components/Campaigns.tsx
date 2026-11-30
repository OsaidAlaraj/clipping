"use client";

import { Avatar, Badge, Button, Group, SegmentedControl, Stack, Text, TextInput, Title, UnstyledButton } from "@mantine/core";
import { IconChevronRight, IconPlus, IconSearch } from "@tabler/icons-react";
import Link from "next/link";
import { useMemo, useState } from "react";

import { money } from "@/lib/api";
import { campaignStatus, STATUS_ORDER } from "@/lib/campaignStatus";
import { useData } from "@/lib/data";
import { useLang } from "@/lib/i18n";
import { useAdd } from "./Add";
import { deadlineText, initials, tintFor, type Card } from "./Home";
import { useProgress } from "./Progress";
import { Empty, UiIcon } from "./ui";

type Filter = "all" | "needs" | "active" | "parked";

/** My campaigns (owner, page structure 2026-11-30): every campaign he has, one status each, open or edit any of them at any time, add one with the same form as everywhere. */
export default function Campaigns() {
  const { tr, rtl } = useLang();
  const home = useData<{ campaigns: Card[] }>("/api/home");
  const progress = useProgress();
  const add = useAdd();
  const [filter, setFilter] = useState<Filter>("all");
  const [query, setQuery] = useState("");
  const items = progress.data?.items;

  const rows = useMemo(() => (home.data?.campaigns ?? [])
    .map((card) => ({ card, status: campaignStatus(card, items ?? [], tr) }))
    .filter(({ card, status }) => {
      if (query && !card.name.toLowerCase().includes(query.toLowerCase())) return false;
      if (filter === "needs") return ["needs", "blocked", "start"].includes(status.key);
      if (filter === "active") return ["ready", "making", "fetching", "waiting"].includes(status.key);
      if (filter === "parked") return status.key === "parked";
      return true;
    })
    .sort((a, b) => STATUS_ORDER[a.status.key] - STATUS_ORDER[b.status.key]), [home.data, items, filter, query, tr]);

  return (
    <div className="page">
      <Group justify="space-between" wrap="nowrap">
        <Title order={1} size="h2">{tr("My campaigns", "حملاتي")}</Title>
        <Button leftSection={<IconPlus size={18} />} color="lime.3" c="ink.9" onClick={() => add.open({ kind: "campaign" })}>{tr("Add campaign", "إضافة حملة")}</Button>
      </Group>
      <Group gap="sm" wrap="wrap">
        <SegmentedControl value={filter} onChange={(v) => setFilter(v as Filter)} aria-label={tr("Filter campaigns", "تصفية الحملات")}
          data={[{ value: "all", label: tr("All", "الكل") }, { value: "needs", label: tr("Needs you", "تحتاجك") }, { value: "active", label: tr("Active", "نشطة") }, { value: "parked", label: tr("Parked", "مؤجّلة") }]} />
        <TextInput style={{ flex: 1, minWidth: 160 }} leftSection={<IconSearch size={16} />} placeholder={tr("Search campaigns", "ابحث في الحملات")} aria-label={tr("Search campaigns", "ابحث في الحملات")} value={query} onChange={(e) => setQuery(e.currentTarget.value)} />
      </Group>
      {!home.data ? <Text c="dimmed" role="status">{home.error ? tr("Could not load. Nothing changed.", "تعذّر التحميل. لم يتغيّر شيء.") : tr("Loading…", "جارٍ التحميل…")}</Text>
        : rows.length === 0 ? (
          <Empty icon={UiIcon.flag} title={home.data.campaigns.length ? tr("No campaign matches", "لا حملة تطابق") : tr("No campaigns yet", "لا حملات بعد")}
            body={tr("Find one in Discover, or paste a brief.", "ابحث عن واحدة في اكتشف، أو الصق بريف.")}
            action={<Group justify="center"><Button component={Link} href="/explore" color="lime.3" c="ink.9">{tr("Discover", "اكتشف")}</Button><Button variant="default" onClick={() => add.open({ kind: "campaign" })}>{tr("Paste a brief", "الصق بريف")}</Button></Group>} />
        ) : (
          <Stack gap="sm" data-testid="campaign-list">
            {rows.map(({ card, status }) => (
              <UnstyledButton key={card.id} component={Link} href={`/campaign?id=${card.id}`} data-testid="campaign-row" className="row-card" aria-label={`${card.name}. ${status.label}`}>
                <Group wrap="nowrap" gap="md">
                  <Avatar radius="xl" size={44} style={{ background: tintFor(card.id), color: "#0E0E10" }}>{initials(card.name)}</Avatar>
                  <Stack gap={2} style={{ flex: 1, minWidth: 0 }}>
                    <Text fw={600} truncate dir="auto">{card.name}</Text>
                    <Text size="sm" c="dimmed" truncate>
                      {card.is_practice ? status.detail : [card.rate_per_1k !== null ? `${money(card.rate_per_1k)} / 1k` : null, deadlineText(card.hours_to_deadline, tr), card.budget_left_pct !== null ? tr(`${card.budget_left_pct}% budget left`, `${card.budget_left_pct}% من الميزانية`) : null].filter(Boolean).join(" · ")}
                    </Text>
                  </Stack>
                  <Stack gap={4} align="flex-end" style={{ flex: "0 1 auto", minWidth: 0 }}>
                    <Badge color={status.color} data-status={status.key}>{status.label}</Badge>
                    {!card.is_practice && status.detail && <Text size="xs" c="dimmed" ta="end" lineClamp={2} maw={190} dir="auto">{status.detail}</Text>}
                  </Stack>
                  <IconChevronRight size={18} style={{ transform: rtl ? "scaleX(-1)" : undefined, flex: "none" }} aria-hidden />
                </Group>
              </UnstyledButton>
            ))}
          </Stack>
        )}
    </div>
  );
}
