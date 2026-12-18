"use client";

import { useRouter } from "next/navigation";
import { postJson } from "@/lib/api";

export function SignOutButton() {
  const router = useRouter();

  async function signOut() {
    await postJson("/api/auth/logout");
    router.replace("/login");
  }

  return <button onClick={signOut}>Sign out</button>;
}
