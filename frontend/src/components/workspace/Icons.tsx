import type { ReactNode } from "react";

/** One icon family: 16px grid, 1.6 stroke, coloured by the text around it. */
function Icon({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <svg className={className} width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor"
      strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">
      {children}
    </svg>
  );
}

export const ArrowRight = () => <Icon><path d="M3 8h10M9 4l4 4-4 4" /></Icon>;
export const ArrowLeft = () => <Icon><path d="M13 8H3M7 4 3 8l4 4" /></Icon>;
export const External = () => <Icon><path d="M5 11 11 5M6 5h5v5" /></Icon>;
export const Plus = () => <Icon><path d="M8 3v10M3 8h10" /></Icon>;
export const Rows = () => <Icon><path d="M3 4h10M3 8h10M3 12h6" /></Icon>;
export const Sun = ({ className }: { className?: string }) => (
  <Icon className={className}><circle cx="8" cy="8" r="2.75" /><path d="M8 1.5v1.5M8 13v1.5M1.5 8H3M13 8h1.5M3.4 3.4l1 1M11.6 11.6l1 1M12.6 3.4l-1 1M4.4 11.6l-1 1" /></Icon>
);
export const Moon = ({ className }: { className?: string }) => (
  <Icon className={className}><path d="M13.5 9.6A5.8 5.8 0 0 1 6.4 2.5a5.8 5.8 0 1 0 7.1 7.1Z" /></Icon>
);
