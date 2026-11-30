"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense } from "react";

import Feed from "@/components/Feed";
import { FeedSkeleton } from "@/components/Skeleton";

function ReviewPage() {
  const params = useSearchParams();
  const campaign = params.get("campaign") ?? undefined;
  const view = (["accepted", "saved", "rejected"] as const).find((v) => v === params.get("view"));
  const router = useRouter();
  return <Feed campaignId={campaign} view={view} onExit={() => router.push("/")} />;
}

export default function Page() {
  return (
    <Suspense fallback={<FeedSkeleton />}>
      <ReviewPage />
    </Suspense>
  );
}
