import Link from "next/link";
import type { ComponentProps, ReactNode } from "react";

export function cx(...parts: Array<string | false | null | undefined>): string {
  return parts.filter(Boolean).join(" ");
}

const BUTTON_BASE =
  "inline-flex items-center justify-center gap-2 rounded-md px-4 py-2.5 text-sm " +
  "font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-50";

const VARIANTS = {
  primary: "bg-accent text-white hover:bg-accent-hover font-semibold shadow-sm",
  secondary: "border border-border-strong bg-surface text-ink hover:border-accent",
  ghost: "text-ink-muted hover:text-ink hover:bg-surface-2",
} as const;

type Variant = keyof typeof VARIANTS;

export function Button({
  variant = "primary",
  className,
  ...props
}: ComponentProps<"button"> & { variant?: Variant }) {
  return <button className={cx(BUTTON_BASE, VARIANTS[variant], className)} {...props} />;
}

export function ButtonLink({
  variant = "primary",
  className,
  ...props
}: ComponentProps<typeof Link> & { variant?: Variant }) {
  return <Link className={cx(BUTTON_BASE, VARIANTS[variant], className)} {...props} />;
}

/** Button-styled plain link, for wa.me, tel: and mailto: targets. */
export function ButtonAnchor({
  variant = "primary",
  className,
  ...props
}: ComponentProps<"a"> & { variant?: Variant }) {
  return <a className={cx(BUTTON_BASE, VARIANTS[variant], className)} {...props} />;
}

export function Card({
  className,
  children,
}: {
  className?: string;
  children: ReactNode;
}) {
  return (
    <div
      className={cx(
        "rounded-xl border border-border bg-surface p-5 shadow-[0_1px_2px_rgba(23,32,51,0.04)] transition-colors",
        className,
      )}
    >
      {children}
    </div>
  );
}

export function Section({
  id,
  eyebrow,
  title,
  lead,
  children,
  className,
}: {
  id?: string;
  eyebrow?: string;
  title?: string;
  lead?: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section id={id} className={cx("border-t border-border px-6 py-20", className)}>
      <div className="mx-auto max-w-6xl">
        {(eyebrow || title || lead) && (
          <header className="mb-12 max-w-2xl">
            {eyebrow && (
              <p className="mb-3 text-xs font-semibold tracking-widest text-accent uppercase">
                {eyebrow}
              </p>
            )}
            {title && (
              <h2 className="text-3xl font-semibold tracking-tight text-balance sm:text-4xl">
                {title}
              </h2>
            )}
            {lead && <p className="mt-4 text-base leading-relaxed text-ink-muted">{lead}</p>}
          </header>
        )}
        {children}
      </div>
    </section>
  );
}

/** Syntax-highlighted JSON block. Keys, strings, and numbers get their own hue. */
export function JsonBlock({
  value,
  className,
  label,
}: {
  value: unknown;
  className?: string;
  label?: string;
}) {
  const text = typeof value === "string" ? value : JSON.stringify(value, null, 2);
  return (
    <pre
      aria-label={label}
      className={cx(
        "scrollbar-slim overflow-auto rounded-md bg-code p-4 font-mono text-[12.5px] leading-relaxed text-code-ink",
        className,
      )}
    >
      <code>{highlight(text)}</code>
    </pre>
  );
}

/**
 * Minimal JSON tokenizer for display. Splitting on a single regex keeps this
 * dependency-free; the input is always JSON we produced via stringify or text the
 * user typed into the editor, and it is rendered as React children rather than
 * HTML, so there is no injection surface.
 */
function highlight(text: string): ReactNode[] {
  const pattern =
    /("(?:\\.|[^"\\])*"\s*:)|("(?:\\.|[^"\\])*")|(\b-?\d+\.?\d*(?:[eE][+-]?\d+)?\b)|(\btrue\b|\bfalse\b)|(\bnull\b)/g;

  const nodes: ReactNode[] = [];
  let lastIndex = 0;
  let key = 0;
  let match: RegExpExecArray | null;

  while ((match = pattern.exec(text)) !== null) {
    if (match.index > lastIndex) {
      nodes.push(text.slice(lastIndex, match.index));
    }
    const [token, propKey, str, num, bool, nul] = match;
    let color = "";
    if (propKey) color = "text-[#79c0ff]";
    else if (str) color = "text-[#a5d6ff]";
    else if (num) color = "text-[#f0b072]";
    else if (bool) color = "text-[#d2a8ff]";
    else if (nul) color = "text-[#8b949e]";

    nodes.push(
      <span key={key++} className={color}>
        {token}
      </span>,
    );
    lastIndex = match.index + token.length;
  }

  if (lastIndex < text.length) nodes.push(text.slice(lastIndex));
  return nodes;
}

export function Arrow({ className }: { className?: string }) {
  return (
    <div className={cx("flex justify-center py-3 text-ink-faint", className)} aria-hidden="true">
      <svg width="18" height="26" viewBox="0 0 18 26" fill="none">
        <path
          d="M9 1v20m0 0l-7-7m7 7l7-7"
          stroke="currentColor"
          strokeWidth="1.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </div>
  );
}
