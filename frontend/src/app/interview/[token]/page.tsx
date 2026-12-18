import { notFound } from "next/navigation";
import { Suspense } from "react";
import { InterviewFlow } from "@/components/interview/InterviewFlow";
import { apiGet } from "@/lib/server";
import type { PublicRole } from "@/lib/types";

export default function InterviewPage({ params }: PageProps<"/interview/[token]">) {
  return (
    <Suspense fallback={null}>
      <Interview params={params} />
    </Suspense>
  );
}

async function Interview({ params }: Pick<PageProps<"/interview/[token]">, "params">) {
  const { token } = await params;
  const response = await apiGet(`/api/public/roles/${encodeURIComponent(token)}`);
  if (response.status === 404) notFound();
  if (!response.ok) throw new Error(`Loading the interview failed with ${response.status}`);
  const role: PublicRole = await response.json();
  return <InterviewFlow token={token} role={role} />;
}
