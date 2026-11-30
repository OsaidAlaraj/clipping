"use client";

import { ActionIcon, Alert, Badge, Button, Group, Menu, Stack, Text, Textarea, Title } from "@mantine/core";
import { IconChevronRight, IconDots } from "@tabler/icons-react";
import Link from "next/link";
import { useEffect, useState } from "react";

import { api, ApiError } from "@/lib/api";
import { campaignStatus } from "@/lib/campaignStatus";
import { useData } from "@/lib/data";
import { useLang } from "@/lib/i18n";
import type { Spec, SpecItem } from "@/lib/briefSpec";
import { clock } from "@/lib/transcript";
import { useAdd } from "./Add";
import { BrandAssets } from "./BrandAssets";
import { BriefReview } from "./BriefReview";
import type { Card } from "./Home";
import { ProgressCard, useProgress } from "./Progress";
import { DetailSkeleton } from "./Skeleton";
import { PageHead } from "./ui";

const EMPTY_SPEC: Spec = { version: 1, items: [], links: [], warnings: [], blocking: [] };

/** One campaign, any time: its plain status, the one next action, every answer from the brief editable (autosaved, with who changed it), overlays, footage.
 *  Approving is never final: nothing here locks after the campaign has started. */
export function CampaignDetail({ id }: { id: string }) {
  const { tr, lang } = useLang();
  const add = useAdd();
  const detail = useData<any>(`/api/campaigns/${id}`);
  const home = useData<{ campaigns: Card[] }>("/api/home");
  const progress = useProgress();
  const [spec, setSpec] = useState<Spec>(EMPTY_SPEC);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const [reason, setReason] = useState("");
  const [rejecting, setRejecting] = useState(false);
  const data = detail.data;
  const serverSpec: Spec | undefined = data?.version?.rules_json?.spec;
  useEffect(() => { if (serverSpec) setSpec(serverSpec); }, [serverSpec]);

  const fail = (e: unknown) => setError(e instanceof ApiError ? e.message : tr("No connection.", "لا يوجد اتصال."));
  const act = async (fn: () => Promise<unknown>, done?: string) => { setError(""); try { await fn(); setNote(done ?? ""); void detail.reload(); void home.reload(); } catch (e) { fail(e); } };

  if (!data) return detail.error ? <div className="page"><PageHead title={tr("Campaign", "الحملة")} back="/campaigns" /><Text c="dimmed">{detail.error instanceof ApiError ? detail.error.message : tr("No connection.", "لا يوجد اتصال.")}</Text></div> : <DetailSkeleton />;
  const { campaign, version } = data;
  const rules = version.rules_json;
  const card = home.data?.campaigns.find((c) => c.id === id);
  const items = (progress.data?.items ?? []).filter((i) => i.campaign_id === id);
  const status = campaignStatus(card ?? ({ id, name: campaign.name, status: campaign.status === "pending_approval" ? "pending" : campaign.status, status_reason: campaign.status_reason, clips_ready: 0,
    compliance_status: version.compliance_status, unclear_fields: version.unclear_fields ?? [], is_practice: false } as unknown as Card), progress.data?.items ?? [], tr);
  const approved = campaign.status === "approved";
  const open = campaign.status === "pending_approval" || campaign.status === "paused";
  // Nothing was read: the link alone cannot be opened (the page needs the owner's sign-in), so starting empty rules would mean nothing.
  const unreadable = (rules.spec?.items ?? []).every((i: SpecItem) => i.status === "unclear" || i.value === null) && (rules.platforms_allowed ?? []).length === 0 && (rules.content_rules ?? []).length === 0;

  const onAction = async (action: string, item: SpecItem, value?: any) => {
    const result = await api<{ spec: Spec }>(`/api/campaigns/${id}/brief-edit`, { body: { action, item_id: item.id || null, key: item.id ? null : item.key, value: value ?? null } });
    setSpec(result.spec);
    void detail.reload();
  };

  return (
    <div className="page stack-lg enter">
      <PageHead title={campaign.name} back="/campaigns" />
      <Group gap="sm">
        <Badge color={status.color} size="lg" data-status={status.key}>{status.label}</Badge>
        {status.detail && <Text size="sm" c="dimmed" dir="auto">{status.detail}</Text>}
      </Group>
      {campaign.status_reason && campaign.status !== "paused" && <Alert color={campaign.status === "rejected" ? "red" : "yellow"}>{campaign.status_reason}</Alert>}
      {version.hard_blocks.map((block: any) => (
        <Alert key={block.code} color="red" title={tr("A rule in the brief blocks something", "قاعدة في البريف تمنع شيئاً")} role="alert">
          <Text size="sm">{block.reason}</Text>{block.quote && <Text size="xs" c="dimmed" dir="auto" mt={4}>{block.quote}</Text>}
          <Text size="xs" c="dimmed" mt={4}>{tr("This is an alert only. The campaign is yours to decide.", "هذا تنبيه فقط. القرار لك.")}</Text>
        </Alert>
      ))}
      {unreadable && open && <Alert color="red" role="alert">{tr("I could not read this campaign. The page needs your sign-in, so only the link arrived. Open the campaign page, copy all its text, and paste it in Add.", "ما قدرت أقرأ هذه الحملة. الصفحة تحتاج تسجيل دخولك، فوصل الرابط فقط. افتح صفحة الحملة وانسخ كل نصها والصقه في «أضف».")}</Alert>}

      <Stack gap="xs">
        {approved && (
          <>
            <Button component={Link} href={`/review?campaign=${id}`} fullWidth color="lime.3" c="ink.9">{tr("Review this campaign's clips", "راجع مقاطع هذه الحملة")}</Button>
            <Button fullWidth variant="default" onClick={() => add.open({ kind: "video", campaignId: id })}>{tr("Add footage", "أضف فيديو")}</Button>
          </>
        )}
        {open && <Button fullWidth color="lime.3" c="ink.9" disabled={unreadable} onClick={() => act(() => api(`/api/campaigns/${id}/approve`, { method: "POST" }), tr("Started.", "بدأت الحملة."))}>{campaign.status === "paused" ? tr("Start again", "ابدأ من جديد") : tr("Start this campaign", "ابدأ هذه الحملة")}</Button>}
        <Group justify="flex-end">
          <Menu position="bottom-end" withinPortal>
            <Menu.Target><ActionIcon variant="default" aria-label={tr("More actions", "المزيد")}><IconDots size={18} /></ActionIcon></Menu.Target>
            <Menu.Dropdown>
              {(approved || campaign.status === "pending_approval") && <Menu.Item onClick={() => act(() => api(`/api/campaigns/${id}/park`, { method: "POST" }), tr("Parked.", "تم التأجيل."))}>{tr("Park (pause)", "أجّل (إيقاف مؤقت)")}</Menu.Item>}
              <Menu.Item color="red" onClick={() => setRejecting((r) => !r)}>{tr("Reject this campaign", "ارفض هذه الحملة")}</Menu.Item>
            </Menu.Dropdown>
          </Menu>
        </Group>
        {rejecting && (
          <Group align="flex-end" wrap="nowrap">
            <Textarea style={{ flex: 1 }} aria-label={tr("Reason for rejecting", "سبب الرفض")} placeholder={tr("Reason for rejecting", "سبب الرفض")} value={reason} onChange={(e) => setReason(e.currentTarget.value)} />
            <Button color="red" variant="light" disabled={!reason.trim()} onClick={() => act(() => api(`/api/campaigns/${id}/reject`, { body: { reason } }), tr("Rejected.", "تم الرفض."))}>{tr("Reject", "ارفض")}</Button>
          </Group>
        )}
      </Stack>
      {error && <Text c="red" role="alert">{error}</Text>}
      {note && <Text size="sm" role="status">{note}</Text>}

      {items.length > 0 && (
        <Stack gap="sm" aria-label={tr("This campaign's videos", "فيديوهات هذه الحملة")}>
          <Title order={2} size="h4">{tr("Videos", "الفيديوهات")}</Title>
          {items.filter((i) => i.state !== "failed" || !items.some((o) => o.state === "ready" || o.state === "active")).map((item) => <ProgressCard key={item.id} item={item} />)}
        </Stack>
      )}

      <section aria-label={tr("The brief", "البريف")}>
        <Title order={2} size="h4" mb="sm">{tr("The brief", "البريف")}</Title>
        {spec.items.length === 0
          ? <Text c="dimmed" size="sm">{tr("Nothing was read from the brief yet.", "لم يُقرأ شيء من البريف بعد.")}</Text>
          : <BriefReview spec={spec} onChange={setSpec} onAction={onAction} onPasteLink={() => undefined} lang={lang} hideConfirm />}
        <Group gap="xs" mt="sm"><Text size="sm" c="dimmed">{tr("Creator fee", "عمولة المنصّة")}: {version.fee_pct === null ? tr("not known", "غير معروفة") : `${Number(version.fee_pct)}%`}{rules.payout?.fee_source ? ` · ${rules.payout.fee_source}` : ""}</Text></Group>
      </section>

      {data.sources.length > 0 && (
        <section aria-label="Footage">
          <Title order={2} size="h4" mb="sm">{tr("Footage", "الفيديوهات")}</Title>
          <Stack gap="xs">
            {data.sources.map((source: any, n: number) => (
              <Link key={source.id} className="row-card" href={`/transcript?id=${source.id}`}>
                <Group wrap="nowrap" justify="space-between">
                  <div><Text fw={600}>{tr("Footage", "فيديو")} {n + 1}</Text>
                    <Text size="sm" c="dimmed">{source.language === "ar" ? tr("Arabic", "عربي") : tr("English", "إنجليزي")}{source.duration_s ? ` · ${clock(Number(source.duration_s))}` : ""}</Text></div>
                  <Group gap={6} wrap="nowrap"><Text size="sm">{tr("Fix transcript", "صحّح النص")}</Text><IconChevronRight size={16} style={{ transform: lang === "ar" ? "scaleX(-1)" : undefined }} aria-hidden /></Group>
                </Group>
              </Link>
            ))}
          </Stack>
        </section>
      )}

      {approved || open ? <BrandAssets campaignId={id} rules={rules} /> : null}
      <Text size="xs" c="dimmed">{tr("The system flags and records; it does not certify legal compliance. You decide.", "النظام ينبّه ويسجّل ولا يشهد بالامتثال القانوني. القرار لك.")}</Text>
    </div>
  );
}
