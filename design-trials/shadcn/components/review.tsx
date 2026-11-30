"use client";
import { useState } from "react";
import { toast } from "sonner";
import { Toaster } from "@/components/ui/sonner";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";
import { Slider } from "@/components/ui/slider";
import { Input } from "@/components/ui/input";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Card, CardContent } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { T, type Lang } from "@/fixtures";
import { MoreVertical, Minus, Plus, Inbox } from "lucide-react";

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 border-b py-3">
      <span className="text-sm text-muted-foreground">{label}</span>
      <div className="flex flex-wrap items-center gap-2">{children}</div>
    </div>
  );
}
function Chips({ opts, def }: { opts: string[]; def: string }) {
  return (
    <ToggleGroup defaultValue={[def]} variant="outline" spacing={2}>
      {opts.map((o) => <ToggleGroupItem key={o} value={o} className="rounded-full">{o}</ToggleGroupItem>)}
    </ToggleGroup>
  );
}
function Menu() {
  const t = T.en;
  return (
    <DropdownMenu>
      <DropdownMenuTrigger render={<Button variant="ghost" size="icon" aria-label="menu" />}><MoreVertical /></DropdownMenuTrigger>
      <DropdownMenuContent>{t.menu.map((m) => <DropdownMenuItem key={m}>{m}</DropdownMenuItem>)}</DropdownMenuContent>
    </DropdownMenu>
  );
}
export function ReviewScreen({ lang }: { lang: Lang }) {
  const t = T[lang];
  const [size, setSize] = useState(22);
  const [hours, setHours] = useState("5");
  return (
    <main className="mx-auto max-w-3xl space-y-4 p-4">
      <header><h1 className="text-2xl font-bold">{t.title}</h1><p className="text-muted-foreground">{t.sub}</p></header>
      <Alert><AlertTitle>{t.alertTitle}</AlertTitle><AlertDescription>{t.alertBody}</AlertDescription></Alert>
      <div className="space-y-1">
        <Progress value={50} />
        <div className="flex justify-between text-xs text-muted-foreground">{t.steps.map((s, i) => <span key={s} className={i < 2 ? "font-semibold text-foreground" : ""}>{s}</span>)}</div>
      </div>
      <Tabs defaultValue="0">
        <TabsList className="h-auto flex-wrap">{t.tabs.map((x, i) => <TabsTrigger key={x} value={String(i)}>{x}</TabsTrigger>)}</TabsList>
        <TabsContent value="0"><Card><CardContent>
          <Row label={t.model}><Badge>{t.cpm}</Badge></Row>
          <Row label={t.rate}><Chips opts={["$2.00"]} def="$2.00" /></Row>
          <Row label={t.minPay}><Chips opts={["$1", t.notStated]} def="$1" /></Row>
          <Row label={t.maxPay}><Chips opts={["$100", t.notStated, t.skip]} def="$100" /></Row>
          <Row label={t.budget}><Chips opts={["$2,500", t.notStated, t.skip]} def="$2,500" /><Badge variant="secondary">{t.used} $220</Badge><Badge variant="secondary">{t.left} $2,280</Badge></Row>
          <Row label={t.autosave}><Input className="w-20" value={hours} onChange={(e) => setHours(e.target.value)} onBlur={() => toast(t.toast)} /><Badge variant="outline">{t.saved}</Badge></Row>
        </CardContent></Card></TabsContent>
        <TabsContent value="1"><Card><CardContent>
          <Row label={t.platform}><Chips opts={["Instagram", "TikTok", "YouTube"]} def="Instagram" /></Row>
          <Row label={t.content}><Chips opts={["Entertainment", "Gaming", "Podcast"]} def="Entertainment" /></Row>
          <Row label={t.preapproval}><Switch defaultChecked /></Row>
          <p className="py-2 text-xs text-muted-foreground">{t.preapprovalHelp}</p>
          <Row label={t.approvedAccounts}><Switch defaultChecked /></Row>
          <Row label={t.approvedFootage}><Switch defaultChecked /></Row>
        </CardContent></Card></TabsContent>
        <TabsContent value="2"><Card><CardContent className="space-y-3">
          <Row label={t.handles}><Badge>@meetjoey</Badge><Badge>@street_bike_tommy</Badge></Row>
          <div className="space-y-3 rounded-xl border p-3">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2"><strong>{t.logo}</strong><span className="text-sm">{t.logoFile}</span><Badge>{t.required}</Badge></div>
              <Menu />
            </div>
            <Row label={t.position}><Chips opts={["↖", "↗", "↙", "↘"]} def="↗" /></Row>
            <Row label={`${t.size} ${size}%`}>
              <Button size="icon" variant="outline" onClick={() => setSize(size - 1)}><Minus /></Button>
              <Slider className="w-40" value={[size]} min={10} max={40} onValueChange={(v) => setSize(Array.isArray(v) ? v[0] : v)} />
              <Button size="icon" variant="outline" onClick={() => setSize(size + 1)}><Plus /></Button>
            </Row>
            <div><div className="mb-2 text-sm text-muted-foreground">{t.when}</div><Chips opts={[...t.whens]} def={t.whens[0]} /></div>
            <p className="text-xs text-muted-foreground">{t.logoNote1}</p>
            <p className="text-xs text-muted-foreground">{t.logoNote2}</p>
            <Button variant="outline" size="sm">{t.remove}</Button>
          </div>
        </CardContent></Card></TabsContent>
        <TabsContent value="3"><Card><CardContent>
          {t.bans.map((b) => <Row key={b} label={b}><Chips opts={[t.found, t.ignore, t.na]} def={t.found} /></Row>)}
          <p className="pt-2 text-xs text-muted-foreground">{t.banNote}</p>
        </CardContent></Card></TabsContent>
        <TabsContent value="4"><Card><CardContent>
          {t.links.map((l, i) => <Row key={l} label={l}><Badge variant={i ? "secondary" : "default"}>{i ? t.ready : t.fetching}</Badge></Row>)}
          <div className="grid place-items-center gap-1 py-8 text-center text-muted-foreground"><Inbox /><strong>{t.empty}</strong><span className="text-sm">{t.emptyBody}</span></div>
        </CardContent></Card></TabsContent>
      </Tabs>
      <div className="flex gap-2">
        <Sheet>
          <SheetTrigger render={<Button variant="outline" />}>{t.openSheet}</SheetTrigger>
          <SheetContent><SheetHeader><SheetTitle>{t.sheetTitle}</SheetTitle></SheetHeader><p className="p-4 text-sm">{t.banNote}</p></SheetContent>
        </Sheet>
        <Button className="flex-1">{t.create}</Button>
      </div>
      <Toaster />
    </main>
  );
}
