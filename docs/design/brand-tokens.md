# Brand tokens proposal for ClipMind (R1, 2026-11-30)
Mapped onto Mantine 9 (`createTheme`) and CSS variables. Proposal only: the owner may change it. Tags: [kept] = taken from the current app (`web/app/globals.css`), [new] = proposed, [unverified] = not rendered in a trial.

## Keep or change
- Keep [kept]: near-black ink `#0E0E10` + lime accent `#CCF24A`, the dark surface `#15181D`, status colours (danger/warn/ok/info). They carry: black buttons with a lime highlight read as a distinct clip-tool identity and pass contrast (lime on ink is about 15:1; ink on lime the same).
- Change [new]: the page background `#F3F3EF` is a warm cream (flagged by the design hook as a reflex palette) -> cool neutral paper `#F5F6F4`. Display font Space Grotesk and Inter are the most common AI-UI faces -> new pair below.

## Colour (light / dark)
| Token | Light | Dark | Mantine slot |
|---|---|---|---|
| bg | #F5F6F4 | #0B0D10 | `--mantine-color-body` |
| surface | #FFFFFF | #15181D | card/paper |
| line | #DCDDD8 | #2C3138 | `--mantine-color-default-border` |
| ink (text, primary buttons) | #0E0E10 | #F1F3F5 | primaryColor `ink` (10-shade tuple, shade 9 = ink) |
| muted | #5C5C66 | #A6AEB8 | `dimmed` |
| accent (lime) | #CCF24A | #CCF24A | colour `lime`, used for highlights, progress fill, selected chip border, focus ring; never as text on white |
| danger | #B4321A / fill #FDE7E1 | #FF9A86 / #3A1A14 | red |
| warn | #6B4300 / #FFF1D6 | #F4C56A / #33270F | yellow |
| ok | #2D3A06 / #EEF8D2 | #D8F58A / #23300A | green |
| info | #1F4E99 / #E3EEFF | #9CC4FF / #16243A | blue |
Rule: one accent only; status colours carry meaning and are used for badges and alerts, not decoration.

## Type
- Latin: Instrument Sans (body and display, weights 400/500/600/700) [new, unverified in trial]; tabular numbers for money and counts.
- Arabic: IBM Plex Sans Arabic 400 to 700 [kept]; the trials used it with Geist and the Arabic rendered well. Fallback stack `var(--f-latin), var(--f-ar), system-ui`.
- Scale (rem): 0.75 caption, 0.875 small, 1 body, 1.125 lead, 1.5 title, 2 hero. Line height 1.45 (Arabic 1.6). Mantine `fontFamily` + `headings.fontWeight: 700`.
- Set Badge `tt: none` (Mantine uppercases by default).

## Shape, spacing, elevation
- Radius: sm 8, md 12 (default), lg 18 [kept: `--radius` 18 for cards], pill for chips. Mantine `defaultRadius: "md"`, Card radius `lg`.
- Spacing: 4-pt scale (4, 8, 12, 16, 24, 32); page gutter 16 phone, 24 desktop. Touch targets at least 44 px.
- Elevation: borders first (1 px line), one soft shadow only for sheets and menus.

## Components
- Buttons: primary = ink fill, on-ink text, lime 2 px focus ring; secondary = outline; danger = red fill; destructive actions never lime. One primary per screen. Height 44.
- Chips (choices, Found/Ignore/Does not apply, logo "When it shows"): outline pill, selected = ink border + lime check, wraps, never scrolls sideways.
- Badges/status: plain words, colour from status tokens (Ready, Fetching footage, Needs you, Blocked), filled-light variant, no internal words ("rules: review", "version 1").
- Inputs: bounded numbers = slider + stepper with the value shown; small sets = chips or select; on/off = switch; text only where text is the answer; autosave with a small "Saved" note.
- Alerts: left-border-less light fill with title + one sentence + action; hard blocks are alerts, never a stop screen.
- Progress with steps: bar + labelled steps (Read page, Fetch footage, Find moments, Render clips); honest, no invented times.
- Review card: full-height video, score badge top, three-dots menu top, hook + reasons + progress + three actions bottom; swipe right confirms with the 10 s undo bar.

## States
Default, hover (surface +4 percent ink), pressed (scale 0.98), focus (lime ring 2 px, offset 2), disabled (45 percent opacity, no pointer), loading (skeleton, not spinner), error (danger border + sentence), empty (icon, one line, one next action).

## Motion
Fast 150 ms and sheet 280 ms [kept]; ease-out `cubic-bezier(0.2,0.8,0.2,1)`; animate only transform and opacity; respect `prefers-reduced-motion`; no motion inside the feed except the card swipe and the undo bar.

## RTL
Use logical properties only (`margin-inline-start`, `inset-inline`); Mantine mirrors automatically through DirectionProvider; flip directional icons (arrows, chevrons) and the notification position; the swipe-to-confirm gesture direction follows the document direction (confirm is the "forward" side). Numbers: Western digits for money in both languages unless the owner asks otherwise.

## Wordmark idea [new]
"ClipMind" set in the display weight 700, with the lime piece as a small slanted cut across the "i" of Clip (a clip trimmed at an angle) or a lime vertical-9:16 rounded rectangle as the mark next to the word. Arabic form: "كليب مايند" in IBM Plex Sans Arabic Bold with the same lime rectangle on the right. Mark works alone as the app icon (lime rectangle on ink). Existing `web/public/logo-mark.svg` can stay until the owner picks.

## Mantine theme sketch
```ts
createTheme({
  primaryColor: "ink", defaultRadius: "md",
  fontFamily: "var(--f-latin), var(--f-ar), system-ui",
  headings: { fontFamily: "var(--f-latin), var(--f-ar), system-ui", fontWeight: "700" },
  colors: { ink: [/* 10 shades from #F5F6F4 to #0E0E10 */], lime: [/* 10 shades, [3] = #CCF24A */] },
  components: { Badge: { styles: { label: { textTransform: "none" } } }, Button: { defaultProps: { size: "md" } } },
})
```
