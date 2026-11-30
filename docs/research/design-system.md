# Design system research (R1) - PARTIAL, stopped at usage limit 2026-11-30
Status: facts gathered, NO matrix, NO trial results, NO decision yet. Do not treat as final.

## Facts checked (GitHub API + npm, 2026-11-30)
| Library | Stars | Licence | Last push | npm latest | React 19 | RTL | Tag |
|---|---|---|---|---|---|---|---|
| shadcn/ui | 129464 | MIT | 2026-11-27 | shadcn 4.23.1 | yes | first-class (docs/rtl, CLI converts to logical classes, `init --rtl`); bases: base (Base UI), radix, aria | [verified] API, npm, docs page |
| Base UI (mui) | 11526 | MIT | 2026-11-30 | 1.9.0 | yes | DirectionProvider | [verified] |
| Radix primitives | 19663 | MIT | 2026-10-14 | radix-ui 1.8.1 | yes | - | [verified] |
| Radix Themes | 8890 | MIT | 2026-04-11 | 3.3.0 | yes | unchecked | [verified] stats, RTL [unverified] |
| Mantine | 32041 | MIT | 2026-11-28 | 9.8.3 (needs React ^19.2) | yes | "all components out of the box", DirectionProvider | [verified] |
| HeroUI | 31338 | Apache-2.0 | 2026-11-29 | 3.2.8 (Tailwind >=4, react-aria) | yes | via react-aria i18n, docs URL not found | [verified] stats, RTL [unverified] |
| Ant Design | 100424 | MIT | 2026-11-30 | 6.7.2 (49 MB unpacked) | >=18 | ConfigProvider direction | stats [verified], RTL [unverified] this session |
| Chakra | 40761 | MIT | 2026-11-30 | 3.38.0 (needs emotion) | >=18 | [dir=rtl] rules seen in CSS | [verified] partly |
| MUI | 99424 | MIT | 2026-11-29 | 9.6.0 (emotion) | yes | documented guide, needs stylis plugin | [verified] |
| React Aria Components | 16082 | Apache-2.0 | 2026-11-29 | 1.22.1 | yes | strongest (I18nProvider, RTL keyboard) | [verified] docs |
| Ark UI | 5490 | MIT | 2026-11-30 | 5.40.1 | yes | unchecked | stats [verified] |
| Park UI | 2386 | MIT | 2026-04-10 | preset last 2024-11 | - | - | stale, drop |
| Polaris | 6142 | archived | 2026-09-11 | 13.9.5, React 18 only | no | - | drop |
| Primer | 3943 | MIT | 2026-11-29 | 38.47 | yes | weak | [verified] stats |
Others from stars search: daisyUI 43049, Semi 10505, Carbon 9661, Arco 5778, Gestalt, Reshaped, Cloudscape (not examined).

## Working hypothesis (unverified, not measured)
Top two to trial: shadcn/ui (Base UI, Tailwind 4, `--rtl`) and Mantine 9 (RTL built in, CSS vars, no runtime CSS-in-JS). Smoothness veto not yet tested.

## Not done
Scoring matrix, trial pages, frame-time measurement, brand-tokens.md, decision, migration plan.
