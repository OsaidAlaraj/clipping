"use client";

import { DirectionProvider, MantineProvider, useComputedColorScheme, useDirection } from "@mantine/core";
import { useEffect } from "react";

import { LangProvider, useLang } from "@/lib/i18n";
import { cssVariablesResolver, schemeManager, theme } from "@/lib/theme";

const manager = schemeManager();

/** The language setting drives the direction; the saved colour scheme drives the old data-theme attribute that unmigrated CSS still reads. */
function Sync() {
  const { lang } = useLang();
  const { setDirection } = useDirection();
  const scheme = useComputedColorScheme("light");
  useEffect(() => { setDirection(lang === "ar" ? "rtl" : "ltr"); }, [lang, setDirection]);
  useEffect(() => { if (scheme === "dark") document.documentElement.dataset.theme = "dark"; else delete document.documentElement.dataset.theme; }, [scheme]);
  return null;
}

/** Language, Mantine (theme, direction, colour scheme) in one place. Every screen sits under this. */
export default function Providers({ children }: { children: React.ReactNode }) {
  return (
    <LangProvider>
      <DirectionProvider initialDirection="ltr" detectDirection={false}>
        <MantineProvider theme={theme} cssVariablesResolver={cssVariablesResolver} colorSchemeManager={manager} defaultColorScheme="light">
          <Sync />
          {children}
        </MantineProvider>
      </DirectionProvider>
    </LangProvider>
  );
}
