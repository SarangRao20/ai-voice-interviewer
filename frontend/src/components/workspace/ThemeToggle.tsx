"use client";

import { Moon, Sun } from "./Icons";

export function ThemeToggle() {
  function toggle() {
    const root = document.documentElement;
    const dark = root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
    root.dataset.theme = dark ? "light" : "dark";
    try {
      localStorage.setItem("theme", root.dataset.theme);
    } catch {
      // The current page can still switch when the browser blocks storage.
    }
  }

  return <button type="button" className="theme-toggle" onClick={toggle} aria-label="Switch between light and dark mode" title="Switch appearance"><Sun className="theme-sun" /><Moon className="theme-moon" /></button>;
}
