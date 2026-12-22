"use client";

import Image from "next/image";
import Link from "next/link";
import { useMemo, useState } from "react";

import { cx } from "@/components/ui";
import { DOCUMENT_TYPE_LABELS, formatMoney } from "@/lib/bill";
import { BILL_FILTERS, type BillTag, type GalleryBill } from "@/lib/bills";

export function BillCard({ bill, priority = false }: { bill: GalleryBill; priority?: boolean }) {
  const data = bill.result.data;
  const type = data.document_type ? (DOCUMENT_TYPE_LABELS[data.document_type] ?? data.document_type) : "Bill";
  return (
    <Link
      href={`/bills/${bill.id}`}
      className="group flex h-full flex-col overflow-hidden rounded-xl border border-border bg-surface shadow-[0_1px_2px_rgba(23,32,51,0.04)] transition hover:-translate-y-0.5 hover:border-border-strong hover:shadow-md"
    >
      <div className="relative aspect-[4/3] overflow-hidden bg-surface-2">
        <Image
          src={bill.thumb}
          alt={`${bill.title}, ${bill.place}`}
          width={bill.thumbWidth}
          height={bill.thumbHeight}
          unoptimized
          priority={priority}
          className="h-full w-full object-cover object-top transition-transform duration-300 group-hover:scale-[1.03]"
        />
        {bill.tags.includes("handwritten") ? (
          <span className="absolute top-2 left-2 rounded-full bg-ink/85 px-2.5 py-0.5 text-[11px] font-medium text-white">
            Handwritten
          </span>
        ) : null}
      </div>
      <div className="flex flex-1 flex-col gap-2 p-4">
        <div>
          <h3 className="font-semibold text-ink">{bill.title}</h3>
          <p className="text-xs text-ink-faint">
            {bill.place} · {bill.era}
          </p>
        </div>
        <dl className="mt-auto grid grid-cols-2 gap-2 rounded-lg bg-surface-2 p-2.5 text-xs">
          <div className="min-w-0">
            <dt className="text-ink-faint">Read as</dt>
            <dd className="truncate font-medium text-ink">{type}</dd>
          </div>
          <div className="min-w-0 text-right">
            <dt className="text-ink-faint">Total</dt>
            <dd className="font-medium text-ink tabular-nums">
              {formatMoney(data.total_amount, data.currency ?? "INR")}
            </dd>
            {bill.review ? <dd className="text-[11px] text-warn">corrected in review</dd> : null}
          </div>
          <div className="col-span-2 min-w-0">
            <dt className="sr-only">Supplier</dt>
            <dd className="truncate text-ink-muted">{data.supplier?.name ?? "Supplier not printed"}</dd>
          </div>
        </dl>
      </div>
    </Link>
  );
}

export function BillGallery({ bills }: { bills: GalleryBill[] }) {
  const [filter, setFilter] = useState<BillTag | "all">("all");
  const visible = useMemo(
    () => (filter === "all" ? bills : bills.filter((bill) => bill.tags.includes(filter))),
    [bills, filter],
  );

  return (
    <div>
      <div role="group" aria-label="Filter bills" className="mb-6 flex flex-wrap gap-2">
        {BILL_FILTERS.map((option) => {
          const count =
            option.id === "all" ? bills.length : bills.filter((b) => b.tags.includes(option.id as BillTag)).length;
          if (count === 0) return null;
          const active = filter === option.id;
          return (
            <button
              key={option.id}
              type="button"
              aria-pressed={active}
              onClick={() => setFilter(option.id)}
              className={cx(
                "rounded-full border px-3.5 py-1.5 text-sm transition-colors",
                active
                  ? "border-accent bg-accent text-white"
                  : "border-border-strong bg-surface text-ink-muted hover:border-accent hover:text-ink",
              )}
            >
              {option.label} <span className={active ? "text-white/80" : "text-ink-faint"}>{count}</span>
            </button>
          );
        })}
      </div>
      <ul className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {visible.map((bill, index) => (
          <li key={bill.id}>
            <BillCard bill={bill} priority={index < 3} />
          </li>
        ))}
      </ul>
    </div>
  );
}

export function BillCredit({ bill, className }: { bill: GalleryBill; className?: string }) {
  return (
    <p className={cx("text-xs text-ink-faint", className)}>
      Photo:{" "}
      <a href={bill.credit.sourceUrl} target="_blank" rel="noopener noreferrer" className="underline hover:text-ink">
        {bill.credit.author}
      </a>
      ,{" "}
      <a href={bill.credit.licenseUrl} target="_blank" rel="noopener noreferrer" className="underline hover:text-ink">
        {bill.credit.license}
      </a>
      , via Wikimedia Commons. Resized.
    </p>
  );
}
