import { createTheme, type MantineColorSchemeManager } from "@mantine/core";

/** One theme, Mantine 9's own palettes and defaults only (plan section 0, owner 2026-11-30): lime primary (shade 3 light, 4 dark, dark text through autoContrast),
 *  gray and dark neutrals, dark[9] for ink surfaces, red / yellow / green / blue for status. No custom colour tuples and no hand-picked hex. */
export const theme = createTheme({
  primaryColor: "lime",
  primaryShade: { light: 3, dark: 4 },
  autoContrast: true,
  defaultRadius: "md",
  fontFamily: "var(--f-text), var(--f-arabic), system-ui, -apple-system, 'Segoe UI', Tahoma, sans-serif",
  headings: { fontFamily: "var(--f-display), var(--f-arabic), system-ui, sans-serif", fontWeight: "700" },
  radius: { xs: "4px", sm: "8px", md: "14px", lg: "18px", xl: "99px" },
  components: {
    Badge: { defaultProps: { variant: "light", radius: 8 }, styles: { label: { textTransform: "none" } } },
    Button: { defaultProps: { size: "md", radius: 99 }, styles: { root: { minHeight: 44 } } },
    ActionIcon: { defaultProps: { size: 44, variant: "subtle", radius: 99 } },
    Chip: { defaultProps: { size: "md", radius: 99, variant: "filled", color: "dark.9" } },
    TextInput: { defaultProps: { size: "md" } },
    NumberInput: { defaultProps: { size: "md" } },
    Select: { defaultProps: { size: "md", allowDeselect: false } },
    Textarea: { defaultProps: { size: "md", autosize: true, minRows: 3 } },
    Card: { defaultProps: { radius: 18, withBorder: true, padding: "lg" } },
    Paper: { defaultProps: { radius: 18 } },
    Drawer: { defaultProps: { position: "bottom", radius: 18 } },
    Tabs: { defaultProps: { color: "dark.9" } },
    SegmentedControl: { defaultProps: { radius: 99 } },
    Progress: { defaultProps: { radius: 99 } },
  },
});

const KEY = "clipping_theme";

/** Keeps the existing saved choice ("dark" or "light" under clipping_theme) so nobody loses their setting. */
export function schemeManager(): MantineColorSchemeManager {
  let listener: ((event: StorageEvent) => void) | undefined;
  return {
    get: (fallback) => {
      try { const v = localStorage.getItem(KEY); return v === "dark" || v === "light" ? v : fallback; } catch { return fallback; }
    },
    set: (value) => { try { localStorage.setItem(KEY, value); } catch { /* storage unavailable */ } },
    subscribe: (onChange) => {
      listener = (event) => { if (event.storageArea === window.localStorage && event.key === KEY && (event.newValue === "dark" || event.newValue === "light")) onChange(event.newValue); };
      window.addEventListener("storage", listener);
    },
    unsubscribe: () => { if (listener) window.removeEventListener("storage", listener); },
    clear: () => { try { localStorage.removeItem(KEY); } catch { /* storage unavailable */ } },
  };
}
