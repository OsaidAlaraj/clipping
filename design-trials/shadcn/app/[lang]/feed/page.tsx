import { Feed } from "@/components/feed";
export default async function P({ params }: { params: Promise<{ lang: "en" | "ar" }> }) {
  const { lang } = await params;
  return <Feed lang={lang} />;
}
