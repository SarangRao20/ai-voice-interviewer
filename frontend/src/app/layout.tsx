import type { Metadata } from "next";
import { Schibsted_Grotesk, Source_Serif_4 } from "next/font/google";
import "./globals.css";

const ui = Schibsted_Grotesk({ subsets: ["latin"], variable: "--font-ui" });
const spoken = Source_Serif_4({ subsets: ["latin"], style: ["normal", "italic"], variable: "--font-spoken" });

export const metadata: Metadata = {
  title: "AI Voice Interviewer",
  description: "Structured first-round voice interviews with evidence-backed reviews.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" suppressHydrationWarning className={`${ui.variable} ${spoken.variable}`}>
      <head>
        <script dangerouslySetInnerHTML={{ __html: `try{const t=localStorage.getItem("theme");if(t==="dark"||t==="light")document.documentElement.dataset.theme=t}catch{}` }} />
      </head>
      {/* Extensions such as Grammarly add attributes to the body before React loads. */}
      <body suppressHydrationWarning>{children}</body>
    </html>
  );
}
