import "@mantine/core/styles.css";
import "@mantine/notifications/styles.css";
import { ColorSchemeScript, DirectionProvider, MantineProvider, mantineHtmlProps } from "@mantine/core";
import { Notifications } from "@mantine/notifications";
import { Geist, IBM_Plex_Sans_Arabic } from "next/font/google";
const geist = Geist({ subsets: ["latin"], variable: "--f-latin" });
const plex = IBM_Plex_Sans_Arabic({ subsets: ["arabic"], weight: ["400", "500", "600", "700"], variable: "--f-ar" });
export default async function L({ children, params }: { children: React.ReactNode; params: Promise<{ lang: string }> }) {
  const { lang } = await params;
  const dir = lang === "ar" ? "rtl" : "ltr";
  return (
    <html lang={lang} dir={dir} className={`${geist.variable} ${plex.variable}`} {...mantineHtmlProps}>
      <head><ColorSchemeScript defaultColorScheme="light" /></head>
      <body>
        <DirectionProvider initialDirection={dir} detectDirection={false}>
          <MantineProvider defaultColorScheme="light" theme={{ fontFamily: "var(--f-latin), var(--f-ar), system-ui", primaryColor: "dark", defaultRadius: "md" }}>
            <Notifications position={dir === "rtl" ? "bottom-left" : "bottom-right"} />
            {children}
          </MantineProvider>
        </DirectionProvider>
      </body>
    </html>
  );
}
