import Link from "next/link";

import { CONTACT_EMAIL, CONTACT_PHONE, WHATSAPP_HELLO, formatPhone, whatsappLink } from "@/lib/site";

const NAV = [
  { href: "/demo", label: "Try a bill" },
  { href: "/bills", label: "Real bills" },
  { href: "/security", label: "Security" },
  { href: "/developers", label: "Developers" },
];

export function Logo() {
  return (
    <Link href="/" className="flex items-center gap-2.5 font-semibold tracking-tight text-ink">
      <span
        aria-hidden="true"
        className="grid h-7 w-7 place-items-center rounded-md bg-accent font-mono text-[13px] font-bold text-white"
      >
        A
      </span>
      Accountimate
    </Link>
  );
}

export function SiteHeader() {
  return (
    <header className="sticky top-0 z-40 border-b border-border bg-canvas/90 backdrop-blur">
      <nav
        aria-label="Main"
        className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-4 px-5"
      >
        <Logo />
        <div className="flex items-center gap-1 text-sm">
          <div className="hidden items-center gap-1 md:flex">
            {NAV.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                className="rounded-md px-3 py-2 text-ink-muted transition-colors hover:bg-surface-2 hover:text-ink"
              >
                {item.label}
              </Link>
            ))}
          </div>
          <Link
            href="/pilot"
            className="ml-2 rounded-md bg-accent px-3.5 py-2 font-semibold text-white shadow-sm transition-colors hover:bg-accent-hover"
          >
            Start free pilot
          </Link>
        </div>
      </nav>
      {/* Small screens: the same links as a scrollable row under the bar. */}
      <div className="scrollbar-slim flex gap-1 overflow-x-auto border-t border-border px-3 py-1.5 text-sm md:hidden">
        {NAV.map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className="shrink-0 rounded-md px-3 py-1.5 text-ink-muted hover:bg-surface-2 hover:text-ink"
          >
            {item.label}
          </Link>
        ))}
      </div>
    </header>
  );
}

export function SiteFooter() {
  return (
    <footer className="border-t border-border bg-surface px-5 py-12">
      <div className="mx-auto grid max-w-6xl gap-8 text-sm sm:grid-cols-[1.4fr_1fr_1fr]">
        <div>
          <Logo />
          <p className="mt-3 max-w-sm text-ink-muted">
            Client bills to clean, checked entries for CA firms. Built in India.
          </p>
          {CONTACT_EMAIL || CONTACT_PHONE ? (
            <p className="mt-3 flex flex-col gap-1 text-ink-muted">
              {CONTACT_EMAIL ? (
                <a href={`mailto:${CONTACT_EMAIL}`} className="hover:text-ink">{CONTACT_EMAIL}</a>
              ) : null}
              {CONTACT_PHONE ? (
                <a href={`tel:+${CONTACT_PHONE}`} className="hover:text-ink">{formatPhone(CONTACT_PHONE)}</a>
              ) : null}
            </p>
          ) : null}
        </div>
        <div className="flex flex-col gap-2">
          <p className="font-semibold text-ink">Product</p>
          <Link href="/demo" className="text-ink-muted hover:text-ink">Try a bill</Link>
          <Link href="/bills" className="text-ink-muted hover:text-ink">Real bill gallery</Link>
          <Link href="/pilot" className="text-ink-muted hover:text-ink">Free pilot</Link>
        </div>
        <div className="flex flex-col gap-2">
          <p className="font-semibold text-ink">Company</p>
          <Link href="/#about" className="text-ink-muted hover:text-ink">About</Link>
          <Link href="/security" className="text-ink-muted hover:text-ink">Security &amp; privacy</Link>
          <Link href="/developers" className="text-ink-muted hover:text-ink">Developers &amp; API</Link>
          <a href="/health" className="text-ink-muted hover:text-ink">Status</a>
        </div>
      </div>
      <div className="mx-auto mt-10 max-w-6xl space-y-1.5 border-t border-border pt-6 text-xs text-ink-faint">
        <p>
          Bills in our gallery are real documents shared by their authors under open licences.
          Each one is credited on its page.
        </p>
        <p>
          TallyPrime is a trademark of its owner. Accountimate is an independent product and is not
          affiliated with Tally Solutions.
        </p>
      </div>
    </footer>
  );
}

/** Floating WhatsApp button, shown only when a number is configured. */
export function WhatsAppButton() {
  const href = whatsappLink(WHATSAPP_HELLO);
  if (!href) return null;
  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      aria-label="Chat with us on WhatsApp"
      className="fixed right-4 bottom-4 z-50 flex items-center gap-2 rounded-full bg-[#1f9d55] px-4 py-3 text-sm font-semibold text-white shadow-lg transition-transform hover:scale-105"
    >
      <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="currentColor">
        <path d="M12.04 2C6.58 2 2.13 6.45 2.13 11.91c0 1.75.46 3.45 1.32 4.95L2.05 22l5.25-1.38a9.9 9.9 0 0 0 4.74 1.2h.01c5.46 0 9.91-4.45 9.91-9.91A9.91 9.91 0 0 0 12.04 2Zm5.8 14.1c-.24.68-1.42 1.31-1.95 1.36-.5.05-1.13.07-1.82-.12-.42-.13-.96-.31-1.65-.61-2.9-1.25-4.8-4.18-4.94-4.37-.14-.2-1.18-1.57-1.18-3s.75-2.13 1.02-2.42c.27-.29.58-.36.78-.36h.56c.18 0 .42-.07.66.5.24.58.82 2.01.89 2.15.07.15.12.32.02.51-.1.2-.15.32-.29.49-.15.17-.31.38-.44.51-.15.15-.3.3-.13.6.17.29.76 1.25 1.63 2.03 1.12 1 2.07 1.31 2.36 1.46.29.15.46.12.63-.07.17-.2.73-.85.92-1.14.2-.29.39-.24.66-.15.27.1 1.7.8 2 .95.29.15.48.22.56.34.07.12.07.7-.17 1.38Z" />
      </svg>
      <span className="hidden sm:inline">WhatsApp us</span>
    </a>
  );
}
