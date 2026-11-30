import "../globals.css";
import { Geist, IBM_Plex_Sans_Arabic } from "next/font/google";
import { DirectionProvider } from "@base-ui/react/direction-provider";
const geist = Geist({ subsets: ["latin"], variable: "--f-latin" });
const plex = IBM_Plex_Sans_Arabic({ subsets: ["arabic"], weight: ["400", "500", "600", "700"], variable: "--f-ar" });
export default async function L({ children, params }: { children: React.ReactNode; params: Promise<{ lang: string }> }) {
  const { lang } = await params;
  const dir = lang === "ar" ? "rtl" : "ltr";
  return (
    <html lang={lang} dir={dir} className={`${geist.variable} ${plex.variable}`}>
      <body style={{ fontFamily: "var(--f-latin), var(--f-ar), system-ui" }}>
        <DirectionProvider direction={dir}>{children}</DirectionProvider>
      </body>
    </html>
  );
}
