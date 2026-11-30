"use client";

import { Badge, Button, Chip, Group, NumberInput, SegmentedControl, Slider, Stack, Tabs, Text, TextInput, Title, useMantineColorScheme } from "@mantine/core";
import { IconSearch } from "@tabler/icons-react";
import { useEffect, useMemo, useRef, useState } from "react";

import { api, ApiError, PLATFORM_LABEL } from "@/lib/api";
import { clearCache, useData } from "@/lib/data";
import { useLang } from "@/lib/i18n";
import { ALLOWED_LABEL, ALWAYS_BLOCKED, SETTING_HELP, SETTING_LABEL, SETTING_TAB, type SettingTab } from "@/lib/settingsMeta";
import { AccuracySection, bookmarkletCode } from "./More";
import { PageHead } from "./ui";

type Setting = { key: string; value: any; default: any; min: number | null; max: number | null; allowed: string[] | null; scope: string };

/** One setting: its name and one line of help, the control that fits it (chips, slider with stepper, stepper), what it is now (Auto or yours) and where that comes from.
 *  It saves by itself a moment after the last change and says "Saved". */
export function SettingRow({ setting, onSave }: { setting: Setting; onSave: (key: string, value: unknown) => Promise<void> }) {
  const { lang, tr } = useLang();
  const ar = lang === "ar";
  const idx = ar ? 1 : 0;
  const [local, setLocal] = useState<any>(setting.value);
  const [state, setState] = useState<"idle" | "saved" | "error">("idle");
  const [problem, setProblem] = useState("");
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  useEffect(() => setLocal(setting.value), [setting.value]);
  useEffect(() => () => { if (timer.current) clearTimeout(timer.current); }, []);

  const commit = (value: any, delay = 400) => {
    setLocal(value);
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(async () => {
      try { await onSave(setting.key, value); setState("saved"); setProblem(""); setTimeout(() => setState("idle"), 2200); }
      catch (e) { setState("error"); setProblem(e instanceof ApiError ? e.message : tr("No connection.", "لا يوجد اتصال.")); setLocal(setting.value); }
    }, delay);
  };
  const isAuto = JSON.stringify(setting.value) === JSON.stringify(setting.default);
  const bounded = setting.min !== null && setting.max !== null && Number(setting.max) - Number(setting.min) <= 100;
  const label = SETTING_LABEL[setting.key]?.[idx] ?? setting.key;
  const help = SETTING_HELP[setting.key]?.[idx];
  const shown = setting.allowed ? (ALLOWED_LABEL[String(local)]?.[idx] ?? String(local)) : String(local);
  const source = setting.scope === "system" ? tr("System setting", "إعداد النظام") : isAuto ? tr("Default", "الافتراضي") : tr("Your setting", "إعدادك");

  return (
    <Stack gap={6} py="sm" style={{ borderTop: "1px solid var(--mantine-color-default-border)" }} data-testid="setting" data-key={setting.key}>
      <Group justify="space-between" wrap="nowrap" align="flex-start">
        <div>
          <Text fw={600} size="sm" id={`s-${setting.key}`}>{label}</Text>
          {help && <Text size="xs" c="dimmed">{help}</Text>}
        </div>
        <Group gap={6} wrap="nowrap">
          <Text size="xs" c="dimmed" role="status" aria-live="polite" style={{ minWidth: 40, textAlign: "end" }}>{state === "saved" ? tr("Saved", "تم الحفظ") : ""}</Text>
          <Badge color={isAuto ? "gray" : "lime.3"} c={isAuto ? undefined : "ink.9"} title={source} style={{ flex: "none", maxWidth: "none" }}>{isAuto ? "Auto" : shown}</Badge>
        </Group>
      </Group>
      {setting.allowed ? (
        <Chip.Group value={String(local)} onChange={(v) => v && commit(v, 0)}>
          <Group gap="xs">{setting.allowed.map((option) => <Chip key={option} value={option}>{ALLOWED_LABEL[option]?.[idx] ?? option}</Chip>)}</Group>
        </Chip.Group>
      ) : (
        <Group gap="md" wrap="nowrap" align="center">
          {bounded && <Slider style={{ flex: 1 }} min={Number(setting.min)} max={Number(setting.max)} step={1} value={Number(local)} onChange={setLocal} onChangeEnd={(v) => commit(v, 0)} label={null} aria-labelledby={`s-${setting.key}`}
            marks={[{ value: Number(setting.min), label: String(Number(setting.min)) }, { value: Number(setting.max), label: String(Number(setting.max)) }]} />}
          <NumberInput aria-label={`${label}${setting.min !== null ? ` (${Number(setting.min)} to ${Number(setting.max)})` : ""}`} w={bounded ? 110 : 170} value={Number(local)} min={setting.min ?? undefined} max={setting.max ?? undefined}
            onChange={(v) => { if (typeof v === "number") commit(v); }} />
        </Group>
      )}
      <Group gap="xs" justify="space-between">
        <Text size="xs" c="dimmed">{source}{!isAuto && <> · {tr("Default", "الافتراضي")}: {setting.allowed ? (ALLOWED_LABEL[String(setting.default)]?.[idx] ?? String(setting.default)) : String(setting.default)}</>}</Text>
        {!isAuto && setting.scope !== "system" && <Button variant="subtle" size="compact-sm" onClick={() => commit(setting.default, 0)}>{tr("Back to Auto", "ارجع إلى التلقائي")}</Button>}
      </Group>
      {state === "error" && <Text size="sm" c="red" role="alert">{problem}</Text>}
    </Stack>
  );
}

function DeviceSection() {
  const { lang, setLang, tr } = useLang();
  const { colorScheme, setColorScheme } = useMantineColorScheme();
  const [code, setCode] = useState<string | null>(null);
  const [error, setError] = useState("");
  const newCode = async () => {
    setError("");
    try { setCode((await api("/api/auth/device-code", { body: {} })).code); }
    catch (e) { setError(e instanceof ApiError ? e.message : tr("No connection.", "لا يوجد اتصال.")); }
  };
  const signOut = async () => {
    await api("/api/auth/logout", { body: {} }).catch(() => undefined);
    clearCache();
    window.location.assign("/signin");
  };
  const linkRef = useRef<HTMLAnchorElement>(null);
  useEffect(() => { linkRef.current?.setAttribute("href", bookmarkletCode(window.location.origin)); }, []);
  return (
    <Stack gap="lg" aria-label={tr("This device", "هذا الجهاز")}>
      <Stack gap={6}>
        <Text fw={600} size="sm">{tr("Interface language", "لغة الواجهة")}</Text>
        <SegmentedControl value={lang} onChange={(v) => setLang(v as "en" | "ar")} data={[{ value: "en", label: "English" }, { value: "ar", label: "العربية" }]} aria-label={tr("Interface language", "لغة الواجهة")} />
        <Text size="xs" c="dimmed">{tr("Arabic mirrors the layout right to left. Swipe right accepts, swipe left rejects.", "العربية تعكس التخطيط من اليمين إلى اليسار. السحب لليمين قبول ولليسار رفض.")}</Text>
      </Stack>
      <Stack gap={6}>
        <Text fw={600} size="sm">{tr("Appearance", "المظهر")}</Text>
        <SegmentedControl value={colorScheme === "dark" ? "dark" : "light"} onChange={(v) => setColorScheme(v as "light" | "dark")} data={[{ value: "light", label: tr("Light", "فاتح") }, { value: "dark", label: tr("Dark", "داكن") }]} aria-label={tr("Appearance", "المظهر")} />
      </Stack>
      <Stack gap={6}>
        <Text fw={600} size="sm">{tr("Devices", "الأجهزة")}</Text>
        <Text size="xs" c="dimmed">{tr("To use the app on your phone: open its Tailscale address there, choose “Set up this device” and enter a code from here.", "لتستخدم التطبيق على هاتفك: افتح عنوانه عبر Tailscale، اختر «إعداد هذا الجهاز» وأدخل رمزاً من هنا.")}</Text>
        {code && <Text fz="1.6rem" fw={700} style={{ letterSpacing: "0.12em" }} aria-live="polite">{code}</Text>}
        {code && <Text size="xs" c="dimmed">{tr("Valid for 30 minutes, once.", "صالح 30 دقيقة ولمرة واحدة.")}</Text>}
        {error && <Text c="red" role="alert">{error}</Text>}
        <Group><Button variant="default" onClick={newCode}>{tr("Add another device", "أضف جهازاً آخر")}</Button><Button variant="subtle" onClick={signOut}>{tr("Sign out", "تسجيل الخروج")}</Button></Group>
      </Stack>
      <Stack gap={6} aria-label={tr("Save-campaign button", "زر حفظ الحملة")}>
        <Text fw={600} size="sm">{tr("Save-campaign button", "زر حفظ الحملة")}</Text>
        <Text size="xs" c="dimmed">{tr("Drag this button to your browser's bookmarks bar. On any campaign page, click it: the page's text opens here as a new campaign for you to check. It reads only the page you are looking at.", "اسحب هذا الزر إلى شريط الإشارات في متصفحك. في أي صفحة حملة اضغط عليه: يُفتح نصها هنا كحملة جديدة لتراجعها. يقرأ الصفحة التي تنظر إليها فقط.")}</Text>
        <Group><a ref={linkRef} className="btn" draggable onClick={(e) => e.preventDefault()}>＋ Save to Clipping</a></Group>
        <Text size="xs" c="dimmed">{tr("On your phone, use the Share button and choose Clipping instead.", "على هاتفك استخدم زر المشاركة واختر Clipping.")}</Text>
      </Stack>
    </Stack>
  );
}

export function Settings() {
  const { tr, lang } = useLang();
  const ar = lang === "ar";
  const settings = useData<{ settings: Setting[]; kill_switch: { active: boolean; reason: string | null } }>("/api/settings");
  const reference = useData<any>("/api/reference");
  const [tab, setTab] = useState<string>("work");
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");

  const save = async (key: string, value: unknown) => { await api(`/api/settings/${key}`, { method: "PUT", body: { value } }); void settings.reload(); };
  const kill = async (active: boolean) => {
    try { await api("/api/kill-switch", { body: { active, reason: active ? "Switched on in Settings" : null } }); void settings.reload(); }
    catch (e) { setError(e instanceof ApiError ? e.message : tr("No connection.", "لا يوجد اتصال.")); }
  };

  const known = useMemo(() => (settings.data?.settings ?? []).filter((s) => SETTING_LABEL[s.key]), [settings.data]);
  const matches = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return [];
    return known.filter((s) => `${SETTING_LABEL[s.key][0]} ${SETTING_LABEL[s.key][1]} ${SETTING_HELP[s.key]?.join(" ") ?? ""}`.toLowerCase().includes(q));
  }, [known, query]);
  const rows = (t: SettingTab) => known.filter((s) => SETTING_TAB[s.key] === t).map((s) => <SettingRow key={s.key} setting={s} onSave={save} />);
  const names: Record<string, string> = { work: tr("Your day", "يومك"), clips: tr("Clips and posting", "المقاطع والنشر"), limits: tr("Limits and keeping", "الحدود والحفظ"), device: tr("This device", "هذا الجهاز"), accounts: tr("Accounts", "الحسابات"), safety: tr("Safety", "الأمان"), advanced: tr("Advanced", "متقدّم") };
  const kill_ = settings.data?.kill_switch;

  return (
    <div className="page">
      <PageHead title={tr("Settings", "الإعدادات")} back="/profile" />
      <TextInput leftSection={<IconSearch size={16} />} placeholder={tr("Search settings", "ابحث في الإعدادات")} aria-label={tr("Search settings", "ابحث في الإعدادات")} value={query} onChange={(e) => setQuery(e.currentTarget.value)} />
      {error && <Text c="red" role="alert">{error}</Text>}
      {query.trim() ? (
        <Stack gap={0}>{matches.length ? matches.map((s) => <SettingRow key={s.key} setting={s} onSave={save} />) : <Text c="dimmed">{tr("No setting matches.", "لا إعداد يطابق.")}</Text>}</Stack>
      ) : (
        <Tabs value={tab} onChange={(v) => setTab(v ?? "work")} keepMounted={false}>
          <Tabs.List style={{ flexWrap: "nowrap", overflowX: "auto" }}>
            {Object.keys(names).map((k) => <Tabs.Tab key={k} value={k}>{names[k]}</Tabs.Tab>)}
          </Tabs.List>
          {(["work", "clips", "limits", "advanced"] as SettingTab[]).map((t) => (
            <Tabs.Panel key={t} value={t} pt="sm">
              {t === "advanced" && <Text size="sm" c="dimmed" mb="xs">{tr("What puts a clip first in review. Most people never change these.", "ما يضع المقطع أولاً في المراجعة. أغلب الناس لا يغيّرونها.")}</Text>}
              {settings.data ? rows(t) : <Text c="dimmed">{tr("Loading…", "جارٍ التحميل…")}</Text>}
            </Tabs.Panel>
          ))}
          <Tabs.Panel value="device" pt="sm"><DeviceSection /><div style={{ marginTop: 24 }}><AccuracySection /></div></Tabs.Panel>
          <Tabs.Panel value="accounts" pt="sm">
            {reference.data ? (
              <Stack gap="md">
                <Stack gap={6}><Title order={2} size="h5">{tr("Your accounts", "حساباتك")}</Title>
                  {reference.data.accounts.length === 0 && <Text size="sm" c="dimmed">{tr("No accounts yet.", "لا حسابات بعد.")}</Text>}
                  {reference.data.accounts.map((a: any) => <Group key={a.id} justify="space-between"><Text>@{a.handle}</Text><Text size="sm" c="dimmed">{PLATFORM_LABEL[a.platform] ?? a.platform} · {a.status}</Text></Group>)}</Stack>
                <Stack gap={6}><Title order={2} size="h5">{tr("Services", "الخدمات")}</Title>
                  {reference.data.adapters.filter((a: any) => a.active).map((a: any) => <Group key={a.stage} justify="space-between"><Text>{a.stage}</Text><Text size="sm" c="dimmed">{a.provider}{a.is_fake ? " (fake)" : ""}{a.paused_reason ? ` · paused: ${a.paused_reason}` : ""}</Text></Group>)}</Stack>
              </Stack>
            ) : <Text c="dimmed">{tr("Loading…", "جارٍ التحميل…")}</Text>}
          </Tabs.Panel>
          <Tabs.Panel value="safety" pt="sm">
            <Stack gap="lg">
              <Stack gap={6} aria-label={tr("Always blocked", "ممنوع دائماً")}>
                <Title order={2} size="h5">{tr("Always blocked", "ممنوع دائماً")}</Title>
                <Text size="sm" c="dimmed">{tr("These stop a clip whatever you set above.", "هذه توقف المقطع مهما ضبطتَ أعلاه.")}</Text>
                <ul style={{ margin: 0, paddingInlineStart: 18, display: "grid", gap: 4 }}>{ALWAYS_BLOCKED.map(([en, arText]) => <li key={en}><Text size="sm">{ar ? arText : en}</Text></li>)}</ul>
              </Stack>
              {kill_ && (
                <Stack gap={6} aria-label={tr("Emergency stop", "إيقاف الطوارئ")}>
                  <Group justify="space-between"><Title order={2} size="h5">{tr("Emergency stop", "إيقاف الطوارئ")}</Title><Badge color={kill_.active ? "red" : "green"}>{kill_.active ? tr("on", "مفعّل") : tr("off", "مطفأ")}</Badge></Group>
                  <Text size="sm" c="dimmed">{tr("Stops new jobs and hides every ready-to-post package.", "يوقف المهام الجديدة ويخفي كل حزم النشر الجاهزة.")}</Text>
                  <Button fullWidth color={kill_.active ? "lime.3" : "red"} c={kill_.active ? "ink.9" : undefined} onClick={() => kill(!kill_.active)}>{kill_.active ? tr("Switch off", "أطفئه") : tr("Switch on now", "فعّله الآن")}</Button>
                </Stack>
              )}
            </Stack>
          </Tabs.Panel>
        </Tabs>
      )}
    </div>
  );
}
