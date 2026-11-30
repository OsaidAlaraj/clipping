// Names, one line of help and the tab of every setting the owner can change. Words for both languages live here so the Settings screen only lays them out.

export type SettingTab = "work" | "clips" | "limits" | "advanced";

export const SETTING_LABEL: Record<string, [string, string]> = {
  hours_cap_per_day: ["Hours cap per day", "الحد الأقصى لساعات العمل يومياً"], session_length_min: ["Session length (minutes)", "طول الجلسة (دقائق)"],
  undo_window_s: ["Undo window after reject (seconds)", "مهلة التراجع بعد الرفض (ثوانٍ)"], pay_per_clip_display: ["Pay per clip display", "عرض أجر المقطع"],
  posts_per_operator_per_day: ["Posts per day", "المنشورات في اليوم"], posts_per_account_per_day: ["Posts per account per day", "المنشورات لكل حساب يومياً"],
  clips_per_campaign_per_week: ["Clips per campaign per week", "مقاطع كل حملة أسبوعياً"], budget_alert_threshold_pct: ["Budget alert threshold (%)", "حد تنبيه الميزانية (%)"],
  health_alert_drop_pct: ["Health alert: drop vs baseline (%)", "تنبيه الأداء: الهبوط عن المعتاد (%)"], source_retention_days: ["Source footage retention (days)", "مدة حفظ الفيديو الأصلي (أيام)"],
  clip_retention_days_after_close: ["Transcript and clip retention after close (days)", "مدة حفظ النصوص والمقاطع بعد الإغلاق (أيام)"],
  priority_weight_net_pay: ["Priority weight: net pay per hour", "وزن الأولوية: صافي الأجر"], priority_weight_deadline: ["Priority weight: deadline", "وزن الأولوية: الموعد"],
  priority_weight_hook_score: ["Priority weight: hook score", "وزن الأولوية: قوة العنوان"], priority_weight_budget: ["Priority weight: remaining budget", "وزن الأولوية: الميزانية المتبقية"],
  priority_weight_account_cap: ["Priority weight: account cap", "وزن الأولوية: سعة الحساب"], priority_weight_compliance: ["Priority weight: compliance", "وزن الأولوية: الامتثال"],
  adapter_cap_usd_llm: ["Monthly cap: LLM ($)", "الحد الشهري: الذكاء الاصطناعي ($)"], adapter_cap_usd_transcription: ["Monthly cap: transcription ($)", "الحد الشهري: التفريغ ($)"],
  adapter_cap_usd_moments: ["Monthly cap: moment finding ($)", "الحد الشهري: إيجاد اللحظات ($)"], adapter_cap_usd_database: ["Monthly cap: database ($)", "الحد الشهري: قاعدة البيانات ($)"],
  adapter_alert_pct: ["Adapter alert at (% of cap)", "تنبيه الخدمة عند (% من الحد)"], max_accounts_per_campaign_platform: ["Accounts per campaign per platform", "حسابات كل حملة لكل منصّة"],
  clip_min_duration_s: ["Clip minimum length (seconds)", "أقل طول للمقطع (ثوانٍ)"], clip_max_duration_s: ["Clip maximum length (seconds)", "أكبر طول للمقطع (ثوانٍ)"],
  hook_show_s: ["Hook on screen (seconds, 0 = automatic)", "مدة ظهور العنوان (ثوانٍ، 0 = تلقائي)"],
};

export const SETTING_HELP: Record<string, [string, string]> = {
  hours_cap_per_day: ["The most you plan to work on clips in one day.", "أقصى ما تنوي العمل على المقاطع في اليوم."], session_length_min: ["How long one review session lasts before a break.", "مدة جلسة المراجعة قبل الاستراحة."],
  undo_window_s: ["How long you can undo a reject.", "كم ثانية يمكنك التراجع عن الرفض."], pay_per_clip_display: ["Where the pay per clip is shown while you review.", "أين يظهر أجر المقطع أثناء المراجعة."],
  posts_per_operator_per_day: ["The most posts you make in a day, across all accounts.", "أقصى عدد منشورات في اليوم لكل حساباتك."], posts_per_account_per_day: ["The most posts one account makes in a day.", "أقصى عدد منشورات للحساب الواحد في اليوم."],
  clips_per_campaign_per_week: ["The most clips made for one campaign each week.", "أقصى عدد مقاطع تُصنع لحملة واحدة أسبوعياً."], max_accounts_per_campaign_platform: ["How many of your accounts may post the same campaign on one platform.", "كم حساباً لك يمكنه نشر الحملة نفسها على منصّة واحدة."],
  clip_min_duration_s: ["Shorter moments are not made into clips.", "اللحظات الأقصر لا تتحول إلى مقاطع."], clip_max_duration_s: ["Longer moments are trimmed or skipped.", "اللحظات الأطول تُقصّ أو تُتخطّى."],
  hook_show_s: ["How long the hook title stays on screen. 0 lets the system choose 3 to 5 seconds from the length of the hook.", "كم يبقى عنوان المقطع على الشاشة. 0 يترك النظام يختار من 3 إلى 5 ثوانٍ."],
  adapter_cap_usd_llm: ["Monthly limit for the AI that writes hooks and rates moments.", "حد شهري للذكاء الذي يكتب العناوين ويقيّم اللحظات."], adapter_cap_usd_transcription: ["Monthly limit for turning speech into text.", "حد شهري لتحويل الكلام إلى نص."],
  adapter_cap_usd_moments: ["Monthly limit for finding moments.", "حد شهري لإيجاد اللحظات."], adapter_cap_usd_database: ["Monthly limit for the online database.", "حد شهري لقاعدة البيانات."],
  adapter_alert_pct: ["You get a warning when a service has used this share of its limit.", "ينبّهك النظام عندما تستهلك الخدمة هذه النسبة من حدها."],
  budget_alert_threshold_pct: ["You get a warning when a campaign has this share of its budget left.", "ينبّهك النظام عندما يبقى هذا الجزء من ميزانية الحملة."],
  health_alert_drop_pct: ["You get a warning when an account's views fall this far below its usual.", "ينبّهك النظام عندما تهبط مشاهدات الحساب بهذا القدر."],
  source_retention_days: ["How long original videos are kept before they are deleted.", "كم يوماً يُحفظ الفيديو الأصلي قبل حذفه."], clip_retention_days_after_close: ["How long clips and transcripts are kept after a campaign closes.", "كم يوماً تُحفظ المقاطع والنصوص بعد إغلاق الحملة."],
  priority_weight_net_pay: ["How much pay per hour pushes a clip up the review order.", "كم يرفع الأجر في الساعة ترتيب المقطع."], priority_weight_deadline: ["How much a near deadline pushes a clip up.", "كم يرفع الموعد القريب ترتيب المقطع."],
  priority_weight_hook_score: ["How much a strong hook pushes a clip up.", "كم يرفع العنوان القوي ترتيب المقطع."], priority_weight_budget: ["How much remaining budget pushes a clip up.", "كم ترفع الميزانية المتبقية ترتيب المقطع."],
  priority_weight_account_cap: ["How much free room on the account pushes a clip up.", "كم تزيد سعة الحساب الفارغة ترتيب المقطع."], priority_weight_compliance: ["How much a clean rules check pushes a clip up.", "كم يرفع الفحص النظيف للقواعد ترتيب المقطع."],
};

export const SETTING_TAB: Record<string, SettingTab> = {
  hours_cap_per_day: "work", session_length_min: "work", undo_window_s: "work", pay_per_clip_display: "work",
  posts_per_operator_per_day: "clips", posts_per_account_per_day: "clips", clips_per_campaign_per_week: "clips", max_accounts_per_campaign_platform: "clips",
  clip_min_duration_s: "clips", clip_max_duration_s: "clips", hook_show_s: "clips",
  adapter_cap_usd_llm: "limits", adapter_cap_usd_transcription: "limits", adapter_cap_usd_moments: "limits", adapter_cap_usd_database: "limits",
  adapter_alert_pct: "limits", budget_alert_threshold_pct: "limits", health_alert_drop_pct: "limits", source_retention_days: "limits", clip_retention_days_after_close: "limits",
  priority_weight_net_pay: "advanced", priority_weight_deadline: "advanced", priority_weight_hook_score: "advanced", priority_weight_budget: "advanced",
  priority_weight_account_cap: "advanced", priority_weight_compliance: "advanced",
};

export const ALLOWED_LABEL: Record<string, [string, string]> = { card: ["On each card", "على كل بطاقة"], summary: ["Summary only", "الملخّص فقط"], off: ["Off", "مطفأ"] };

/** What always stops a clip, however the settings are set (read-only). */
export const ALWAYS_BLOCKED: [string, string][] = [
  ["A caption that does not start with the #ad disclosure", "وصف لا يبدأ بإفصاح #ad"], ["No #ad label on screen for the whole clip", "لا وسم #ad على الشاشة طوال المقطع"],
  ["Words the campaign bans", "كلمات تمنعها الحملة"], ["A clip outside the allowed length or not vertical (9:16)", "مقطع خارج الطول المسموح أو غير عمودي (9:16)"],
  ["A campaign you have not approved", "حملة لم توافق عليها"],
];
