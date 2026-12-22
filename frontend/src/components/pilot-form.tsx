"use client";

import Link from "next/link";
import { type FormEvent, type ReactNode, useId, useState } from "react";

import { Button } from "@/components/ui";
import { API_BASE } from "@/lib/api";
import { WHATSAPP_HELLO, whatsappLink } from "@/lib/site";

const CLIENT_OPTIONS = ["1-20", "21-50", "51-150", "150+"] as const;
const SOFTWARE_OPTIONS = ["TallyPrime", "Tally ERP 9", "Busy", "Zoho Books", "Marg", "Other"] as const;

type Status = { kind: "idle" } | { kind: "sending" } | { kind: "done" } | { kind: "error"; message: string };

const INPUT =
  "mt-1 w-full rounded-md border border-border-strong bg-surface px-3 py-2.5 text-base text-ink focus:border-accent";

function Field({
  label,
  hint,
  children,
}: {
  label: string;
  hint?: string;
  children: (id: string) => ReactNode;
}) {
  const id = useId();
  return (
    <div>
      <label htmlFor={id} className="text-sm font-medium text-ink">
        {label}
      </label>
      {children(id)}
      {hint ? <p className="mt-1 text-xs text-ink-faint">{hint}</p> : null}
    </div>
  );
}

export function PilotForm({ refTag }: { refTag?: string }) {
  const [status, setStatus] = useState<Status>({ kind: "idle" });
  const whatsapp = whatsappLink(WHATSAPP_HELLO);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const body: Record<string, string> = {};
    form.forEach((value, key) => {
      if (typeof value === "string" && value.trim()) body[key] = value.trim();
    });
    if (refTag) body.ref = refTag;

    setStatus({ kind: "sending" });
    try {
      const response = await fetch(`${API_BASE}/pilot-requests`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (response.ok) {
        setStatus({ kind: "done" });
        return;
      }
      let message = "Something went wrong. Please try again.";
      try {
        const data = await response.json();
        if (typeof data?.message === "string") {
          const text = data.message.replace(/Value error, /g, "");
          message = response.status === 422 ? `Please check: ${text}` : text;
        }
      } catch {
        // keep the default message
      }
      setStatus({ kind: "error", message });
    } catch {
      setStatus({ kind: "error", message: "Couldn't reach the server. Check your connection and try again." });
    }
  }

  if (status.kind === "done") {
    return (
      <div role="status" className="rounded-xl border border-good/30 bg-good-soft p-6">
        <p className="text-lg font-semibold text-ink">Thank you, we&apos;ve got it.</p>
        <p className="mt-2 text-ink-muted">
          We&apos;ll message you on WhatsApp shortly to set up a 15-minute call.
          Meanwhile, try a few of your trickiest bills in the demo.
        </p>
        <Link href="/demo" className="mt-4 inline-block font-semibold text-accent hover:underline">
          Try a bill →
        </Link>
      </div>
    );
  }

  return (
    <form onSubmit={submit} className="grid gap-5 rounded-xl border border-border bg-surface p-6 shadow-sm">
      <div className="grid gap-5 sm:grid-cols-2">
        <Field label="Your name">
          {(id) => <input id={id} name="name" required minLength={2} maxLength={80} autoComplete="name" className={INPUT} />}
        </Field>
        <Field label="Firm name">
          {(id) => <input id={id} name="firm" required minLength={2} maxLength={120} autoComplete="organization" className={INPUT} />}
        </Field>
        <Field label="City">
          {(id) => <input id={id} name="city" required minLength={2} maxLength={60} autoComplete="address-level2" className={INPUT} />}
        </Field>
        <Field label="WhatsApp number" hint="We'll message you here, nothing else.">
          {(id) => (
            <input
              id={id}
              name="phone"
              required
              type="tel"
              inputMode="tel"
              pattern="[+0-9 ()-]{10,20}"
              autoComplete="tel"
              placeholder="98765 43210"
              className={INPUT}
            />
          )}
        </Field>
        <Field label="Clients who send you bills">
          {(id) => (
            <select id={id} name="clients" required defaultValue="" className={INPUT}>
              <option value="" disabled>
                Choose
              </option>
              {CLIENT_OPTIONS.map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </select>
          )}
        </Field>
        <Field label="Accounting software you use most">
          {(id) => (
            <select id={id} name="software" required defaultValue="" className={INPUT}>
              <option value="" disabled>
                Choose
              </option>
              {SOFTWARE_OPTIONS.map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </select>
          )}
        </Field>
      </div>
      <Field label="Email (optional)">
        {(id) => <input id={id} name="email" type="email" maxLength={120} autoComplete="email" className={INPUT} />}
      </Field>
      <Field label="Which bills take your team the longest? (optional)">
        {(id) => <textarea id={id} name="message" rows={3} maxLength={1000} className={INPUT} />}
      </Field>
      {/* Honeypot for bots: hidden from people and screen readers. */}
      <div aria-hidden="true" className="hidden">
        <label>
          Website
          <input name="website" tabIndex={-1} autoComplete="off" />
        </label>
      </div>

      {status.kind === "error" ? (
        <p role="alert" className="rounded-md bg-warn-soft px-3 py-2 text-sm text-warn">
          {status.message}
        </p>
      ) : null}

      <div className="flex flex-wrap items-center gap-4">
        <Button type="submit" disabled={status.kind === "sending"} className="px-6 py-3 text-base">
          {status.kind === "sending" ? "Sending…" : "Apply for the free pilot"}
        </Button>
        {whatsapp ? (
          <a href={whatsapp} target="_blank" rel="noopener noreferrer" className="text-sm font-semibold text-accent hover:underline">
            Or message us on WhatsApp
          </a>
        ) : null}
      </div>
      <p className="text-xs text-ink-faint">
        We store these details only to contact you about the pilot. See{" "}
        <Link href="/security" className="underline">
          Security &amp; privacy
        </Link>
        .
      </p>
    </form>
  );
}
