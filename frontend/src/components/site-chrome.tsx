import Link from "next/link";

import { API_BASE } from "@/lib/api";

const NAV = [
  { href: "/demo", label: "Demo" },
  { href: "/examples", label: "Examples" },
];

export function Logo() {
  return (
    <Link href="/" className="flex items-center gap-2.5 font-semibold tracking-tight">
      <span
        aria-hidden="true"
        className="grid h-7 w-7 place-items-center rounded bg-accent font-mono text-[13px] font-bold text-canvas"
      >
        M
      </span>
      MasterOCR
    </Link>
  );
}

export function SiteHeader() {
  return (
    <header className="sticky top-0 z-40 border-b border-border bg-canvas/85 backdrop-blur">
      <nav
        aria-label="Main"
        className="mx-auto flex h-14 max-w-6xl items-center justify-between px-6"
      >
        <Logo />
        <div className="flex items-center gap-1 text-sm">
          {NAV.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="rounded px-3 py-1.5 text-ink-muted transition-colors hover:bg-surface-2 hover:text-ink"
            >
              {item.label}
            </Link>
          ))}
          <a
            href={`${API_BASE}/docs`}
            className="rounded px-3 py-1.5 text-ink-muted transition-colors hover:bg-surface-2 hover:text-ink"
          >
            API Docs
          </a>
        </div>
      </nav>
    </header>
  );
}

export function SiteFooter() {
  return (
    <footer className="border-t border-border px-6 py-10">
      <div className="mx-auto flex max-w-6xl flex-col gap-4 text-sm text-ink-faint sm:flex-row sm:items-center sm:justify-between">
        <Logo />
        <div className="flex flex-wrap gap-x-5 gap-y-2">
          <Link href="/demo" className="hover:text-ink">
            Live demo
          </Link>
          <Link href="/examples" className="hover:text-ink">
            Examples
          </Link>
          <a href={`${API_BASE}/docs`} className="hover:text-ink">
            API reference
          </a>
          <a href={`${API_BASE}/health`} className="hover:text-ink">
            Status
          </a>
        </div>
      </div>
      <p className="mx-auto mt-6 max-w-6xl text-xs text-ink-faint">
        Sample documents shown across this site are synthetic. No real personal data.
      </p>
    </footer>
  );
}
