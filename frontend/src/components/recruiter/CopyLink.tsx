"use client";

import { useState } from "react";

export function CopyLink({ path, className }: { path: string; className?: string }) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    await navigator.clipboard.writeText(new URL(path, window.location.origin).href);
    setCopied(true);
  }

  return (
    <button className={className} type="button" onClick={copy}>
      {copied ? "Link copied" : "Copy candidate link"}
    </button>
  );
}
