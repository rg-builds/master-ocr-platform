"use client";

import type { ReactNode } from "react";

import { cx } from "@/components/ui";

/** A single column of the demo workspace. */
export function Panel({
  step,
  title,
  actions,
  children,
  className,
}: {
  step: string;
  title: string;
  actions?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section
      aria-label={title}
      className={cx(
        "flex min-h-0 flex-col overflow-hidden rounded-lg border border-border bg-surface",
        className,
      )}
    >
      <header className="flex h-11 shrink-0 items-center justify-between gap-2 border-b border-border px-4">
        <h2 className="flex items-center gap-2 text-sm font-medium">
          <span className="font-mono text-xs text-accent">{step}</span>
          {title}
        </h2>
        {actions ? <div className="flex items-center gap-1.5">{actions}</div> : null}
      </header>
      <div className="flex min-h-0 flex-1 flex-col">{children}</div>
    </section>
  );
}

export function PanelMessage({
  tone = "muted",
  children,
}: {
  tone?: "muted" | "error";
  children: ReactNode;
}) {
  return (
    <div
      className={cx(
        "px-4 py-3 text-xs leading-relaxed",
        tone === "error" ? "text-bad" : "text-ink-faint",
      )}
    >
      {children}
    </div>
  );
}

/** Small square icon button used in panel headers. */
export function IconButton({
  label,
  onClick,
  disabled,
  children,
}: {
  label: string;
  onClick: () => void;
  disabled?: boolean;
  children: ReactNode;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      title={label}
      aria-label={label}
      className="rounded border border-border-strong bg-surface-2 px-2 py-1 text-xs text-ink-muted transition-colors hover:border-accent hover:text-ink disabled:cursor-not-allowed disabled:opacity-40"
    >
      {children}
    </button>
  );
}
