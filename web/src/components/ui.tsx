import type { ButtonHTMLAttributes, ReactNode } from "react";
import { AlertCircle, Loader2 } from "lucide-react";
import { LANG_NAMES } from "../api";

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <div className={`rounded-card bg-card p-5 shadow-card ${className}`}>{children}</div>;
}

type BtnProps = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" };

/** Pill button: black (primary) or white (secondary), as in the Wavelogs inspiration. */
export function Button({ variant = "primary", className = "", ...rest }: BtnProps) {
  const look =
    variant === "primary"
      ? "bg-ink text-on-ink"
      : "bg-card text-ink shadow-card ring-1 ring-line";
  return (
    <button
      className={`inline-flex h-12 items-center justify-center gap-2 rounded-full px-6 text-[15px] font-semibold transition active:scale-[0.97] disabled:opacity-40 ${look} ${className}`}
      {...rest}
    />
  );
}

export function IconButton({ className = "", ...rest }: ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      className={`grid size-11 shrink-0 place-items-center rounded-full bg-card text-ink shadow-card transition active:scale-95 ${className}`}
      {...rest}
    />
  );
}

/** Small rounded pill for metadata ("3 code-switches tagged", model name …). */
export function Pill({ children, className = "" }: { children: ReactNode; className?: string }) {
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full bg-sunken px-3 py-1.5 text-xs font-medium text-muted ${className}`}>
      {children}
    </span>
  );
}

/** Tailwind classes for each language tint (bg + ink). Unknown codes fall back to neutral. */
export const LANG_TINT: Record<string, { bg: string; ink: string }> = {
  en: { bg: "bg-en", ink: "text-en-ink" },
  tw: { bg: "bg-tw", ink: "text-tw-ink" },
  gaa: { bg: "bg-ga", ink: "text-ga-ink" },
  ee: { bg: "bg-ee", ink: "text-ee-ink" },
};
export const tintOf = (lang: string) => LANG_TINT[lang] ?? { bg: "bg-sunken", ink: "text-muted" };
export const langName = (lang: string) => LANG_NAMES[lang] ?? lang;

export function Logo({ className = "size-9" }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" className={className} aria-hidden>
      <rect width="32" height="32" rx="10" className="fill-ink" />
      <path
        d="M7 16h1.5M11 11.5v9M15 8v16M19 12v8M23 14.5v3"
        className="stroke-accent"
        strokeWidth="2.4"
        strokeLinecap="round"
        fill="none"
      />
    </svg>
  );
}

export function Spinner({ className = "size-5" }: { className?: string }) {
  return <Loader2 className={`animate-spin ${className}`} />;
}

export function ErrorCard({ message, onClose }: { message: string; onClose?: () => void }) {
  return (
    <div role="alert" className="flex items-start gap-3 rounded-2xl bg-danger p-4 text-sm text-danger-ink">
      <AlertCircle className="mt-0.5 size-4 shrink-0" />
      <p className="flex-1">{message}</p>
      {onClose && (
        <button onClick={onClose} className="text-xs font-semibold underline">
          Dismiss
        </button>
      )}
    </div>
  );
}

/** Two-or-more option segmented control on a sunken track. */
export function Segmented<T extends string>({
  value,
  options,
  onChange,
}: {
  value: T;
  options: { id: T; name: string }[];
  onChange: (v: T) => void;
}) {
  return (
    <div className="flex rounded-full bg-sunken p-1" role="radiogroup">
      {options.map((o) => (
        <button
          key={o.id}
          role="radio"
          aria-checked={value === o.id}
          onClick={() => onChange(o.id)}
          className={`h-9 flex-1 rounded-full px-3 text-[13px] font-semibold transition ${
            value === o.id ? "bg-card text-ink shadow-card" : "text-muted"
          }`}
        >
          {o.name}
        </button>
      ))}
    </div>
  );
}
