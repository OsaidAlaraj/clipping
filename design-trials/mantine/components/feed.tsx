"use client";
import { useEffect, useRef } from "react";
import { ActionIcon, Badge, Button, Group, Menu, Progress, Stack, Text } from "@mantine/core";
import { IconBookmark, IconCheck, IconDots, IconX } from "@tabler/icons-react";
import { T, N, type Lang } from "@/fixtures";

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
    <div ref={root} id="feed" style={{ height: "100dvh", overflowY: "scroll", scrollSnapType: "y mandatory", background: "#000" }}>
      {Array.from({ length: N }, (_, i) => (
        <section key={i} style={{ position: "relative", height: "100dvh", scrollSnapAlign: "start", scrollSnapStop: "always", overflow: "hidden", color: "#fff" }}>
          <video src="/sample.mp4" muted loop playsInline preload="metadata" style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover" }} />
          <Group justify="space-between" p="sm" style={{ position: "absolute", insetInline: 0, top: 0 }}>
            <Badge>{t.score} {90 - (i % 20)}</Badge>
            <Menu>
              <Menu.Target><ActionIcon variant="default" aria-label="menu"><IconDots size={18} /></ActionIcon></Menu.Target>
              <Menu.Dropdown>{t.menu.map((m) => <Menu.Item key={m}>{m}</Menu.Item>)}</Menu.Dropdown>
            </Menu>
          </Group>
          <Stack gap="sm" p="md" style={{ position: "absolute", insetInline: 0, bottom: 0, background: "linear-gradient(to top, rgba(0,0,0,.8), transparent)" }}>
            <Text fw={600} size="lg">{t.hook}</Text>
            <Group gap="xs">{t.reasons.map((r) => <Badge key={r} variant="light" color="gray">{r}</Badge>)}</Group>
            <Progress value={(i * 7) % 100} />
            <Group wrap="nowrap">
              <Button color="red" flex={1} leftSection={<IconX size={16} />}>{t.reject}</Button>
              <ActionIcon variant="default" size="lg"><IconBookmark size={18} /></ActionIcon>
              <Button flex={1} leftSection={<IconCheck size={16} />}>{t.accept}</Button>
            </Group>
          </Stack>
        </section>
      ))}
    </div>
  );
}
