"use client";

import { type ReactNode, useMemo, useState } from "react";

import { JsonBlock, cx } from "@/components/ui";
import type { Notice } from "@/lib/api";
import type { BillReview } from "@/lib/bills";
import {
  type BillCheck,
  type BillData,
  DOCUMENT_TYPE_LABELS,
  billToCsv,
  checkBill,
  downloadText,
  formatMoney,
} from "@/lib/bill";

export function Badge({
  tone = "neutral",
  children,
}: {
  tone?: "neutral" | "accent" | "good" | "warn";
  children: ReactNode;
}) {
  return (
    <span
      className={cx(
        "inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium",
        tone === "neutral" && "bg-surface-2 text-ink-muted",
        tone === "accent" && "bg-accent-soft text-accent",
        tone === "good" && "bg-good-soft text-good",
        tone === "warn" && "bg-warn-soft text-warn",
      )}
    >
      {children}
    </span>
  );
}

function Field({ label, value, mono }: { label: string; value?: string | null; mono?: boolean }) {
  return (
    <div className="min-w-0">
      <dt className="text-xs text-ink-faint">{label}</dt>
      <dd
        className={cx(
          "mt-0.5 break-words text-sm",
          value ? "text-ink" : "text-ink-faint",
          mono && value && "font-mono",
        )}
      >
        {value || "Not on bill"}
      </dd>
    </div>
  );
}

const CHECK_STYLE: Record<BillCheck["status"], { icon: string; className: string; sr: string }> = {
  ok: { icon: "✓", className: "bg-good-soft text-good", sr: "Passed" },
  warn: { icon: "!", className: "bg-warn-soft text-warn", sr: "Check this" },
  info: { icon: "i", className: "bg-surface-2 text-ink-muted", sr: "Note" },
};

export function BillChecks({ checks }: { checks: BillCheck[] }) {
  if (checks.length === 0) return null;
  return (
    <ul className="space-y-2">
      {checks.map((check) => {
        const style = CHECK_STYLE[check.status];
        return (
          <li key={check.id} className="flex gap-2.5">
            <span
              aria-hidden="true"
              className={cx(
                "mt-0.5 grid h-5 w-5 shrink-0 place-items-center rounded-full text-[11px] font-bold",
                style.className,
              )}
            >
              {style.icon}
            </span>
            <div className="min-w-0 text-sm">
              <p className="font-medium text-ink">
                <span className="sr-only">{style.sr}: </span>
                {check.label}
              </p>
              <p className="text-xs leading-relaxed text-ink-muted">{check.detail}</p>
            </div>
          </li>
        );
      })}
    </ul>
  );
}

/**
 * A bill as an accountant wants to see it: who, what, how much, and what to
 * double-check. The raw JSON is one click away for developers.
 */
export function BillResult({
  data,
  fileStem = "bill",
  meta,
  review,
  notices = [],
  compact = false,
}: {
  data: BillData;
  fileStem?: string;
  meta?: { processingTime?: number; totalTokens?: number; note?: string };
  review?: BillReview;
  /** From a live read: the bill was too small or unclear to read reliably. */
  notices?: Notice[];
  compact?: boolean;
}) {
  const [showJson, setShowJson] = useState(false);
  const [copied, setCopied] = useState(false);
  const checks = useMemo(() => checkBill(data), [data]);
  const currency = data.currency ?? "INR";
  const items = data.line_items ?? [];
  const warnCount = checks.filter((c) => c.status === "warn").length;
  const unclear = notices.some((notice) => notice.code === "hard_to_read");

  const totals: [string, number | null | undefined][] = [
    ["Taxable value", data.taxable_value],
    ["CGST", data.cgst],
    ["SGST", data.sgst],
    ["IGST", data.igst],
    ["Other charges", data.other_charges],
  ];

  async function copyJson() {
    try {
      await navigator.clipboard.writeText(JSON.stringify(data, null, 2));
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      setShowJson(true);
    }
  }

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center gap-2">
        <Badge tone="accent">
          {data.document_type ? (DOCUMENT_TYPE_LABELS[data.document_type] ?? data.document_type) : "Bill"}
        </Badge>
        {data.handwritten ? <Badge>Handwritten</Badge> : null}
        {data.language ? <Badge>{data.language}</Badge> : null}
        {notices.length ? (
          <Badge tone="warn">{unclear ? "Too unclear to trust" : "Small photo"}</Badge>
        ) : review ? (
          <Badge tone="warn">
            {review.corrections.length} correction{review.corrections.length === 1 ? "" : "s"} in review
          </Badge>
        ) : (
          <Badge tone={warnCount ? "warn" : "good"}>
            {warnCount ? `${warnCount} thing${warnCount === 1 ? "" : "s"} to check` : "All checks passed"}
          </Badge>
        )}
      </div>

      {notices.length ? (
        <div role="alert" className="rounded-lg border-2 border-warn bg-warn-soft p-4 text-sm">
          <p className="font-semibold text-ink">
            {unclear
              ? "Don't post these values: the bill was too unclear to read reliably"
              : "Small photo: check every value against the bill"}
          </p>
          <ul className="mt-2 space-y-1 leading-relaxed text-ink-muted">
            {notices.map((notice) => (
              <li key={notice.code}>{notice.message}</li>
            ))}
          </ul>
        </div>
      ) : null}

      {review ? (
        <div className="rounded-lg border border-warn/30 bg-warn-soft p-4 text-sm">
          <p className="font-semibold text-ink">Checked by a person</p>
          <ul className="mt-2 space-y-1">
            {review.corrections.map((correction) => (
              <li key={correction.label} className="text-ink">
                {correction.label}: read as <span className="line-through">{correction.read}</span>, actually{" "}
                <strong>{correction.actual}</strong>
              </li>
            ))}
          </ul>
          <p className="mt-2 leading-relaxed text-ink-muted">{review.summary}</p>
        </div>
      ) : null}

      <dl className="grid grid-cols-2 gap-x-6 gap-y-4 sm:grid-cols-3">
        <div className="col-span-2 sm:col-span-3">
          <dt className="text-xs text-ink-faint">Supplier</dt>
          <dd className="mt-0.5 text-base font-semibold text-ink">
            {data.supplier?.name || <span className="font-normal text-ink-faint">Not on bill</span>}
          </dd>
          {data.supplier?.address && !compact ? (
            <dd className="text-xs text-ink-muted">{data.supplier.address}</dd>
          ) : null}
        </div>
        <Field label="GSTIN" value={data.supplier?.gstin} mono />
        <Field label="Bill number" value={data.bill_number} mono />
        <Field label="Date" value={data.bill_date} />
        {!compact ? (
          <>
            <Field label="Billed to" value={data.buyer_name} />
            <Field label="Payment" value={data.payment_mode} />
            <Field label="Phone" value={data.supplier?.phone} />
          </>
        ) : null}
      </dl>

      {items.length > 0 ? (
        <div className="scrollbar-slim overflow-x-auto rounded-lg border border-border">
          <table className="w-full min-w-[440px] text-sm">
            <caption className="sr-only">Line items</caption>
            <thead className="bg-surface-2 text-xs text-ink-muted">
              <tr>
                <th scope="col" className="px-3 py-2 text-left font-medium">Item</th>
                <th scope="col" className="px-3 py-2 text-left font-medium">HSN/SAC</th>
                <th scope="col" className="px-3 py-2 text-right font-medium">Qty</th>
                <th scope="col" className="px-3 py-2 text-right font-medium">Rate</th>
                <th scope="col" className="px-3 py-2 text-right font-medium">Amount</th>
              </tr>
            </thead>
            <tbody>
              {(compact ? items.slice(0, 4) : items).map((item, index) => (
                <tr key={index} className="border-t border-border">
                  <td className="px-3 py-2 text-ink">{item.description ?? "—"}</td>
                  <td className="px-3 py-2 font-mono text-xs text-ink-muted">{item.hsn_sac ?? "—"}</td>
                  <td className="px-3 py-2 text-right tabular-nums">{item.quantity ?? "—"}</td>
                  <td className="px-3 py-2 text-right tabular-nums">
                    {item.rate === null || item.rate === undefined ? "—" : formatMoney(item.rate, currency)}
                  </td>
                  <td className="px-3 py-2 text-right font-medium tabular-nums">
                    {formatMoney(item.amount, currency)}
                  </td>
                </tr>
              ))}
              {compact && items.length > 4 ? (
                <tr className="border-t border-border">
                  <td colSpan={5} className="px-3 py-2 text-xs text-ink-faint">
                    + {items.length - 4} more line{items.length - 4 === 1 ? "" : "s"}
                  </td>
                </tr>
              ) : null}
            </tbody>
          </table>
        </div>
      ) : null}

      <div className="grid gap-5 sm:grid-cols-2">
        <dl className="space-y-1.5 rounded-lg bg-surface-2 p-4 text-sm">
          {totals
            .filter(([, value]) => value !== null && value !== undefined)
            .map(([label, value]) => (
              <div key={label} className="flex justify-between gap-4">
                <dt className="text-ink-muted">{label}</dt>
                <dd className="tabular-nums">{formatMoney(value, currency)}</dd>
              </div>
            ))}
          <div className="flex justify-between gap-4 border-t border-border-strong pt-2 text-base font-semibold">
            <dt>Total</dt>
            <dd className="tabular-nums">{formatMoney(data.total_amount, currency)}</dd>
          </div>
          {data.amount_in_words && !compact ? (
            <p className="pt-1 text-xs text-ink-muted italic">{data.amount_in_words}</p>
          ) : null}
        </dl>
        <div>
          <p className="mb-2 text-xs font-semibold tracking-wide text-ink-faint uppercase">Checks</p>
          <BillChecks checks={compact ? checks.slice(0, 4) : checks} />
        </div>
      </div>

      {data.notes && !compact ? (
        <p className="rounded-lg border border-highlight bg-highlight/30 px-4 py-3 text-sm text-ink">
          <span className="font-semibold">Note for the accountant: </span>
          {data.notes}
        </p>
      ) : null}

      {!compact ? (
        <div className="flex flex-wrap items-center gap-2 border-t border-border pt-4">
          <button
            type="button"
            onClick={() => downloadText(`${fileStem}.csv`, billToCsv(data), "text/csv;charset=utf-8")}
            className="rounded-md bg-accent px-3.5 py-2 text-sm font-semibold text-white hover:bg-accent-hover"
          >
            Download for Excel
          </button>
          <button
            type="button"
            onClick={copyJson}
            className="rounded-md border border-border-strong px-3 py-2 text-sm text-ink hover:border-accent"
          >
            {copied ? "Copied" : "Copy JSON"}
          </button>
          <button
            type="button"
            onClick={() => setShowJson((value) => !value)}
            aria-expanded={showJson}
            className="rounded-md px-3 py-2 text-sm text-ink-muted hover:bg-surface-2 hover:text-ink"
          >
            {showJson ? "Hide JSON" : "Show JSON"}
          </button>
          {meta?.processingTime ? (
            <span className="ml-auto text-xs text-ink-faint">
              Read in {meta.processingTime.toFixed(1)}s{meta.note ? ` · ${meta.note}` : ""}
            </span>
          ) : null}
        </div>
      ) : null}

      {showJson ? <JsonBlock value={data} label="Extracted JSON" className="max-h-96" /> : null}
    </div>
  );
}
