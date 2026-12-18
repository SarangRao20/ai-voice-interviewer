"use client";

import { useState } from "react";

export function CopyLink({ path }: { path: string }) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    await navigator.clipboard.writeText(new URL(path, window.location.origin).href);
    setCopied(true);
  }

  return <button onClick={copy}>{copied ? "Link copied" : "Copy candidate link"}</button>;
}
