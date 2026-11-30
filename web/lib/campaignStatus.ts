import type { Card } from "@/components/Home";
import type { ProgressItem } from "@/components/Progress";

/** One status per campaign (owner, P54): the newest thing that matters, never one row per attempt and never a failed attempt next to a finished one. */
export type CampaignStatus = {
  key: "ready" | "making" | "fetching" | "needs" | "blocked" | "start" | "waiting" | "parked" | "practice";
  label: string;
  detail: string;
  color: "green" | "blue" | "yellow" | "red" | "gray";
};
type Tr = (en: string, ar: string) => string;

export function campaignStatus(card: Card, items: ProgressItem[], tr: Tr): CampaignStatus {
  if (card.is_practice) return { key: "practice", label: tr("Practice", "تجريبية"), detail: tr("For trying the system. No money, nothing is posted.", "للتجربة فقط. لا مال ولا نشر."), color: "gray" };
  if (card.status === "paused") return { key: "parked", label: tr("Parked", "مؤجّلة"), detail: tr("Paused. Open it to start again.", "متوقفة. افتحها لتبدأ من جديد."), color: "gray" };
  const mine = items.filter((i) => i.campaign_id === card.id && !i.is_practice);
  const active = mine.find((i) => i.state === "active");
  if (active) {
    if (active.stage === "uploaded") return { key: "fetching", label: tr("Fetching footage", "نجلب الفيديو"), detail: active.video ?? "", color: "blue" };
    if (active.stage === "clips") return { key: "making", label: tr("Making clips", "نصنع المقاطع"), detail: tr(`${active.clips_done} of ${active.clips_planned} clips`, `${active.clips_done} من ${active.clips_planned} مقاطع`), color: "blue" };
    return { key: "making", label: tr("Finding the best moments", "نبحث عن أفضل اللحظات"), detail: active.video ?? "", color: "blue" };
  }
  if (card.clips_ready > 0) return { key: "ready", label: tr("Ready", "جاهزة"), detail: tr(`${card.clips_ready} ${card.clips_ready === 1 ? "clip" : "clips"} to review`, `${card.clips_ready} للمراجعة`), color: "green" };
  if (mine.some((i) => i.state === "ready")) return { key: "ready", label: tr("Ready", "جاهزة"), detail: tr("All clips reviewed", "راجعتَ كل المقاطع"), color: "green" };
  const failed = mine.find((i) => i.state === "failed");
  if (failed) return { key: "needs", label: tr("Needs one thing from you", "تحتاج منك شيئاً واحداً"), detail: failed.error ?? tr("The last video stopped.", "توقف آخر فيديو."), color: "yellow" };
  if (card.compliance_status === "blocked") return { key: "blocked", label: tr("A rule blocks something", "قاعدة تمنع شيئاً"), detail: card.status_reason ?? tr("Open it to see which rule.", "افتحها لترى أي قاعدة."), color: "red" };
  if (card.status !== "approved") return { key: "start", label: tr("Ready to start", "جاهزة للبدء"), detail: tr("Open it, check what was read and start.", "افتحها وراجع ما قُرئ ثم ابدأ."), color: "yellow" };
  if (card.unclear_fields?.length) return { key: "waiting", label: tr("Waiting for a video", "بانتظار فيديو"), detail: tr("Some answers in the brief are not stated.", "بعض الإجابات في البريف غير مذكورة."), color: "gray" };
  return { key: "waiting", label: tr("Waiting for a video", "بانتظار فيديو"), detail: tr("Add a video to cut.", "أضف فيديو ليُقص."), color: "gray" };
}

/** What the owner must see first: campaigns that need him, then ones with clips, then the rest. */
export const STATUS_ORDER: Record<CampaignStatus["key"], number> = { needs: 0, blocked: 1, start: 2, ready: 3, making: 4, fetching: 5, waiting: 6, parked: 7, practice: 8 };
