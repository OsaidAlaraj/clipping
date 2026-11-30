"use client";
import { useEffect, useRef } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { Progress } from "@/components/ui/progress";
import { T, N, type Lang } from "@/fixtures";
import { Check, X, Bookmark, MoreVertical } from "lucide-react";

export function Feed({ lang }: { lang: Lang }) {
  const t = T[lang];
  const root = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const vids = root.current!.querySelectorAll("video");
    const io = new IntersectionObserver(
      (es) => es.forEach((e) => {
        const v = e.target as HTMLVideoElement;
        if (e.isIntersecting && e.intersectionRatio > 0.6) v.play().catch(() => {});
        else v.pause();
      }),
      { root: root.current, threshold: [0, 0.6] },
    );
    vids.forEach((v) => io.observe(v));
    return () => io.disconnect();
  }, []);
  return (
    <div ref={root} id="feed" className="h-dvh snap-y snap-mandatory overflow-y-scroll bg-black">
      {Array.from({ length: N }, (_, i) => (
        <section key={i} className="relative h-dvh snap-start snap-always overflow-hidden text-white">
          <video src="/sample.mp4" muted loop playsInline preload="metadata" className="absolute inset-0 h-full w-full object-cover" />
          <div className="absolute inset-x-0 top-0 flex items-center justify-between gap-2 p-3">
            <Badge>{t.score} {90 - (i % 20)}</Badge>
            <DropdownMenu>
              <DropdownMenuTrigger render={<Button variant="secondary" size="icon" aria-label="menu" />}><MoreVertical /></DropdownMenuTrigger>
              <DropdownMenuContent>{t.menu.map((m) => <DropdownMenuItem key={m}>{m}</DropdownMenuItem>)}</DropdownMenuContent>
            </DropdownMenu>
          </div>
          <div className="absolute inset-x-0 bottom-0 space-y-3 bg-gradient-to-t from-black/80 to-transparent p-4">
            <p className="text-lg font-semibold">{t.hook}</p>
            <div className="flex flex-wrap gap-2">{t.reasons.map((r) => <Badge key={r} variant="secondary">{r}</Badge>)}</div>
            <Progress value={(i * 7) % 100} />
            <div className="flex gap-2">
              <Button variant="destructive" className="flex-1"><X />{t.reject}</Button>
              <Button variant="secondary"><Bookmark /></Button>
              <Button className="flex-1"><Check />{t.accept}</Button>
            </div>
          </div>
        </section>
      ))}
    </div>
  );
}
