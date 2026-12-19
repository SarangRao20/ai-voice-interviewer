"use client";

import { postJson } from "@/lib/api";

export function SignOutButton({ className }: { className?: string }) {
  async function signOut() {
    await postJson("/api/auth/logout");
    window.location.assign("/login");
  }

  return (
    <button className={className} onClick={signOut}>
      Sign out
    </button>
  );
}
