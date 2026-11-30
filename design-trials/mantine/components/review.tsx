"use client";
import { useState } from "react";
import { ActionIcon, Alert, Badge, Button, Card, Chip, Container, Divider, Drawer, Group, Menu, NumberInput, Progress, Slider, Stack, Switch, Tabs, Text, Title } from "@mantine/core";
import { notifications } from "@mantine/notifications";
import { IconDots, IconInbox, IconMinus, IconPlus } from "@tabler/icons-react";
import { T, type Lang } from "@/fixtures";

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <>
      <Group justify="space-between" py="sm" wrap="wrap"><Text size="sm" c="dimmed">{label}</Text><Group gap="xs">{children}</Group></Group>
      <Divider />
    </>
  );
}
function Chips({ opts, def }: { opts: string[]; def: string }) {
  return <Chip.Group defaultValue={def}><Group gap="xs">{opts.map((o) => <Chip key={o} value={o} variant="outline">{o}</Chip>)}</Group></Chip.Group>;
}
export function ReviewScreen({ lang }: { lang: Lang }) {
  const t = T[lang];
  const [size, setSize] = useState(22);
  const [hours, setHours] = useState<string | number>(5);
  const [open, setOpen] = useState(false);
  return (
    <Container size="sm" py="md">
      <Stack gap="md">
        <div><Title order={2}>{t.title}</Title><Text c="dimmed">{t.sub}</Text></div>
        <Alert title={t.alertTitle} color="yellow">{t.alertBody}</Alert>
        <div>
          <Progress value={50} />
          <Group justify="space-between" mt={4}>{t.steps.map((s, i) => <Text key={s} size="xs" fw={i < 2 ? 700 : 400} c={i < 2 ? undefined : "dimmed"}>{s}</Text>)}</Group>
        </div>
        <Tabs defaultValue="0">
          <Tabs.List>{t.tabs.map((x, i) => <Tabs.Tab key={x} value={String(i)}>{x}</Tabs.Tab>)}</Tabs.List>
          <Tabs.Panel value="0" pt="sm"><Card withBorder>
            <Row label={t.model}><Badge>{t.cpm}</Badge></Row>
            <Row label={t.rate}><Chips opts={["$2.00"]} def="$2.00" /></Row>
            <Row label={t.minPay}><Chips opts={["$1", t.notStated]} def="$1" /></Row>
            <Row label={t.maxPay}><Chips opts={["$100", t.notStated, t.skip]} def="$100" /></Row>
            <Row label={t.budget}><Chips opts={["$2,500", t.notStated, t.skip]} def="$2,500" /><Badge variant="light">{t.used} $220</Badge><Badge variant="light">{t.left} $2,280</Badge></Row>
            <Row label={t.autosave}><NumberInput w={90} min={1} max={8} value={hours} onChange={setHours} onBlur={() => notifications.show({ message: t.toast })} /><Badge variant="outline">{t.saved}</Badge></Row>
          </Card></Tabs.Panel>
          <Tabs.Panel value="1" pt="sm"><Card withBorder>
            <Row label={t.platform}><Chips opts={["Instagram", "TikTok", "YouTube"]} def="Instagram" /></Row>
            <Row label={t.content}><Chips opts={["Entertainment", "Gaming", "Podcast"]} def="Entertainment" /></Row>
            <Row label={t.preapproval}><Switch defaultChecked /></Row>
            <Text size="xs" c="dimmed" py="xs">{t.preapprovalHelp}</Text>
            <Row label={t.approvedAccounts}><Switch defaultChecked /></Row>
            <Row label={t.approvedFootage}><Switch defaultChecked /></Row>
          </Card></Tabs.Panel>
          <Tabs.Panel value="2" pt="sm"><Card withBorder>
            <Row label={t.handles}><Badge>@meetjoey</Badge><Badge>@street_bike_tommy</Badge></Row>
            <Card withBorder mt="sm"><Stack gap="xs">
              <Group justify="space-between">
                <Group gap="xs"><Text fw={700}>{t.logo}</Text><Text size="sm">{t.logoFile}</Text><Badge>{t.required}</Badge></Group>
                <Menu><Menu.Target><ActionIcon variant="subtle" aria-label="menu"><IconDots size={18} /></ActionIcon></Menu.Target><Menu.Dropdown>{t.menu.map((m) => <Menu.Item key={m}>{m}</Menu.Item>)}</Menu.Dropdown></Menu>
              </Group>
              <Row label={t.position}><Chips opts={["↖", "↗", "↙", "↘"]} def="↗" /></Row>
              <Row label={`${t.size} ${size}%`}>
                <ActionIcon variant="default" onClick={() => setSize(size - 1)}><IconMinus size={14} /></ActionIcon>
                <Slider w={160} value={size} min={10} max={40} onChange={setSize} />
                <ActionIcon variant="default" onClick={() => setSize(size + 1)}><IconPlus size={14} /></ActionIcon>
              </Row>
              <Text size="sm" c="dimmed">{t.when}</Text>
              <Chips opts={[...t.whens]} def={t.whens[0]} />
              <Text size="xs" c="dimmed">{t.logoNote1}</Text>
              <Text size="xs" c="dimmed">{t.logoNote2}</Text>
              <Button variant="default" size="xs" w="fit-content">{t.remove}</Button>
            </Stack></Card>
          </Card></Tabs.Panel>
          <Tabs.Panel value="3" pt="sm"><Card withBorder>
            {t.bans.map((b) => <Row key={b} label={b}><Chips opts={[t.found, t.ignore, t.na]} def={t.found} /></Row>)}
            <Text size="xs" c="dimmed" pt="xs">{t.banNote}</Text>
          </Card></Tabs.Panel>
          <Tabs.Panel value="4" pt="sm"><Card withBorder>
            {t.links.map((l, i) => <Row key={l} label={l}><Badge variant={i ? "light" : "filled"}>{i ? t.ready : t.fetching}</Badge></Row>)}
            <Stack align="center" gap={4} py="xl" c="dimmed"><IconInbox /><Text fw={700}>{t.empty}</Text><Text size="sm">{t.emptyBody}</Text></Stack>
          </Card></Tabs.Panel>
        </Tabs>
        <Group>
          <Button variant="default" onClick={() => setOpen(true)}>{t.openSheet}</Button>
          <Button flex={1}>{t.create}</Button>
        </Group>
      </Stack>
      <Drawer opened={open} onClose={() => setOpen(false)} title={t.sheetTitle}><Text size="sm">{t.banNote}</Text></Drawer>
    </Container>
  );
}
