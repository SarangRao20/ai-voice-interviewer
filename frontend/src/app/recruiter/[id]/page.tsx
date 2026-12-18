import { Suspense } from "react";
import { EvidenceDesk } from "@/components/review/EvidenceDesk";
import type { Review } from "@/lib/types";
import { notFound } from "next/navigation";
import { getForRecruiter } from "@/lib/server";

export default function ReviewPage({ params }: PageProps<"/recruiter/[id]">) {
  return (
    <Suspense fallback={null}>
      <GuardedReview params={params} />
    </Suspense>
  );
}

async function GuardedReview({ params }: Pick<PageProps<"/recruiter/[id]">, "params">) {
  const { id } = await params;
  if (!/^[0-9a-f-]{36}$/i.test(id)) notFound();
  const review = await getForRecruiter<Review>(`/api/reviews/${id}`);
  return <EvidenceDesk review={review} />;
}
