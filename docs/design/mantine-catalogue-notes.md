# Mantine 9 catalogue notes for F1 (developer, 2026-11-30)

Checked against the installed `@mantine/core` 9.8.3 (component folders present: Stepper, Timeline, RingProgress, SemiCircleProgress, TagsInput, Pill, Spoiler, CopyButton, Kbd, Highlight, AppShell, HoverCard, Tooltip, Indicator, Skeleton, LoadingOverlay, ScrollArea, Transition, Collapse, Table, Accordion, NavLink, Menu, Drawer, Modal, Notification, FileInput, Autocomplete, SegmentedControl, Slider with RangeSlider). **Not installed (separate packages): `@mantine/dropzone`, `@mantine/charts`.** `@mantine/notifications` is installed; the app uses `Notification` inside its own one-message store (`lib/toast.ts`) instead of the notifications queue, so a new message replaces the old one.
Rule used: one component per job; hand-build only where nothing fits.

| Screen / job | Best component | Why | State in the code |
|---|---|---|---|
| Colours, radius, fonts | `createTheme` only, built-in palettes | owner rule (plan section 0) | done (`lib/theme.ts`); legacy CSS names point at `--mantine-color-*` |
| Language direction | `DirectionProvider` | RTL for every part | done |
| Light / dark | `MantineProvider` colour scheme + `useMantineColorScheme` | saved choice kept | done |
| One message at the bottom | `Notification` | closable, tone by colour | done (`ToastHost`) |
| Bottom nav, side menu | none fits: `AppShell` has a header/navbar, not a floating pill; `NavLink` is a list row | custom links; `Indicator` would replace the count badge | custom (open: `Indicator`) |
| Campaign status | `Badge` variant light | one word, status colour | done |
| Campaign list, alert rows, folders | `UnstyledButton` + row class | a whole row is one link | done; `Card` is the alternative |
| Add or filter | `SegmentedControl` (few exclusive options), `Chip.Group` (small sets), `Tabs` (sections) | one job each | done in My campaigns, brief form, Settings |
| Brief form fields | `Chip.Group` (language, platforms, models), `SegmentedControl` (Value / Not stated / Does not apply), `NumberInput` (stepper), `RangeSlider` + `Chip` presets (clip length), `TagsInput` (hashtags, lists), `Textarea` autosize, `Menu` (Ignore / Delete) | owner notes 14, 22, 23 | done |
| Brief reading progress | `Progress` striped now; **`Stepper` or `Timeline` is the better fit once the server reports real steps** | today the server sends no step | open: `Progress` + text steps |
| Hard-block / unclear notices | `Alert` | title, sentence, never a stop | done |
| Settings rows | `Slider` + `NumberInput`, `Chip.Group`, `Switch`, `Tabs`, `TextInput` search | right input per need | done (no `Switch` needed yet: no boolean setting) |
| Alert actions | `Button`, `Menu` | one action | done |
| Clip menu | `Menu` | three dots | done |
| Why / details | `Drawer` (bottom), `Spoiler` for a long caption | | done (`Drawer`); `Spoiler` open |
| Campaign choice for Videos | `Popover` + `Checkbox.Group` (`MultiSelect` is the other fit) | many options | done |
| Score (clip modal, plan section 5) | `RingProgress` or `SemiCircleProgress` + `Progress` sections for Hook/Flow/Value/Fit | drawn in wireframes | **not built** (needs score lines from the backend) |
| Rules OK expandable | `Collapse` or `Accordion` | | not built (the compliance sheet is the old one) |
| Why lines | `HoverCard` on desktop, `Tooltip` on desktop; on a phone `Drawer` | hover does not exist on touch | `Drawer` done |
| Loading | `Skeleton` (not spinners) | stable footprint | old `.sk` CSS still used; open |
| File add | **`@mantine/dropzone`** `Dropzone` (not installed) or `FileInput` (installed) | drop or pick, size and type limits | not done: Upload form is the old one |
| Money over time | **`@mantine/charts`** `AreaChart` / `BarChart` (not installed) | Ledger | not done |
| Desktop Explore table | `Table` with `ScrollArea` | | not done (old table) |
| Copy caption, link | `CopyButton` | state "Copied" built in | not done (old button) |
| Keyboard hints (A, R, E) | `Kbd`; shortcuts with `useHotkeys` | | not done |
| Search / debounce | `useDebouncedValue` | | search is direct today |
| Long press, in view, media query | `useLongPress`, `useInViewport`, `useMediaQuery` | feed already has its own pointer code; do not wrap it | not changed on purpose |
| Trim control (plan row, owner rule) | **wavesurfer.js 8 + Regions** with `RangeSlider` as the fallback | ready-made timeline | **not done**: the feed's Edit sheet still has the 0.1 s steppers |

Not named in the plan but useful: `Autocomplete` for the niche field on accounts, `Rating` is not needed (hooks use thumbs), `LoadingOverlay` for a form that is saving, `Highlight` for the Settings search match.
