import { ReviewScreen } from "@/components/review";
export default async function P({ params }: { params: Promise<{ lang: "en" | "ar" }> }) {
  const { lang } = await params;
  return <ReviewScreen lang={lang} />;
}
