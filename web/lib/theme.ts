import { createTheme, type CSSVariablesResolver, type MantineColorSchemeManager } from "@mantine/core";

/** ClipMind brand tokens (docs/design/brand-tokens.md) as one Mantine theme. Ink is the primary colour, lime is the only accent. */
export const theme = createTheme({
  primaryColor: "ink",
  primaryShade: { light: 9, dark: 1 },
  autoContrast: true,
  defaultRadius: "md",
  fontFamily: "var(--f-latin), var(--f-ar), system-ui, -apple-system, 'Segoe UI', Tahoma, sans-serif",
  headings: { fontFamily: "var(--f-latin), var(--f-ar), system-ui, sans-serif", fontWeight: "700" },
  radius: { xs: "4px", sm: "8px", md: "12px", lg: "18px", xl: "28px" },
  spacing: { xs: "4px", sm: "8px", md: "12px", lg: "16px", xl: "24px" },
  colors: {
    ink: ["#F5F6F4", "#ECEDEA", "#DCDDD8", "#B8BAB4", "#8E9189", "#5C5C66", "#43434B", "#2C2C32", "#1C1C21", "#0E0E10"],
    lime: ["#F9FEE8", "#F1FBC8", "#E7F8A0", "#CCF24A", "#BFE63C", "#A9CC2E", "#8BA824", "#6B8019", "#4A5A10", "#2D3A06"],
    red: ["#FDE7E1", "#FBD3C9", "#F6B3A3", "#EE8A74", "#E5654A", "#D4482B", "#B4321A", "#8F2814", "#6B1D0E", "#3A1A14"],
    yellow: ["#FFF1D6", "#FFE6B5", "#FAD488", "#F4C56A", "#E5A93A", "#C68416", "#9A6205", "#6B4300", "#4D3000", "#33270F"],
    green: ["#EEF8D2", "#E0F2B2", "#D8F58A", "#BFE063", "#9FC53C", "#7DA420", "#5A7A10", "#2D3A06", "#23300A", "#161F05"],
    blue: ["#E3EEFF", "#C9DFFF", "#9CC4FF", "#6EA6F5", "#4A8BE0", "#2D6FC4", "#1F4E99", "#173B75", "#16243A", "#0E1726"],
  },
  components: {
    Badge: { defaultProps: { variant: "light", radius: "xl" }, styles: { label: { textTransform: "none" } } },
    Button: { defaultProps: { size: "md" }, styles: { root: { minHeight: 44 } } },
    ActionIcon: { defaultProps: { size: 44, variant: "subtle" } },
    Chip: { defaultProps: { size: "md", radius: "xl", variant: "outline", color: "ink" } },
    TextInput: { defaultProps: { size: "md" } },
    NumberInput: { defaultProps: { size: "md" } },
    Select: { defaultProps: { size: "md", allowDeselect: false } },
    Textarea: { defaultProps: { size: "md", autosize: true, minRows: 3 } },
    Card: { defaultProps: { radius: "lg", withBorder: true, padding: "lg" } },
    Switch: { defaultProps: { color: "lime.3", size: "md" } },
    Slider: { defaultProps: { color: "lime.3", size: "md" } },
    Progress: { defaultProps: { color: "lime.3" } },
    Tabs: { defaultProps: { color: "ink" }, styles: { tab: { padding: "10px 10px", fontSize: 14 } } },
    Drawer: { defaultProps: { position: "bottom", radius: "lg" } },
  },
});

/** Page ground, line colour and muted text from the tokens (Mantine's own defaults are cooler greys). */
export const cssVariablesResolver: CSSVariablesResolver = () => ({
  variables: {},
  light: {
    "--mantine-color-body": "#F5F6F4",
    "--mantine-color-default-border": "#DCDDD8",
    "--mantine-color-dimmed": "#5C5C66",
    "--mantine-color-text": "#0E0E10",
    "--mantine-color-anchor": "#0E0E10",
  },
  dark: {
    "--mantine-color-body": "#0B0D10",
    "--mantine-color-default-border": "#2C3138",
    "--mantine-color-dimmed": "#A6AEB8",
    "--mantine-color-text": "#F1F3F5",
    "--mantine-color-dark-6": "#15181D",
    "--mantine-color-anchor": "#F1F3F5",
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
