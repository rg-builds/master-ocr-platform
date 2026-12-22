"use client";

import Image from "next/image";
import Link from "next/link";
import { useId, useMemo, useState } from "react";

import { BillChecks } from "@/components/bills/bill-result";
import { DOCUMENT_TYPE_LABELS, checkBill, formatMoney } from "@/lib/bill";
import { BILLS, type GalleryBill } from "@/lib/bills";

/** A random real bill and what was read from it, one click per bill. */
export function BillShuffle() {
  const [index, setIndex] = useState(0);
  const bill: GalleryBill = BILLS[index % BILLS.length];
  const data = bill.result.data;
  const checks = useMemo(() => checkBill(data).slice(0, 3), [data]);

  function next() {
    let pick = index;
    while (pick === index && BILLS.length > 1) pick = Math.floor(Math.random() * BILLS.length);
    setIndex(pick);
  }

  return (
    <div className="grid gap-6 rounded-2xl border border-border bg-surface p-5 shadow-sm md:grid-cols-[minmax(0,2fr)_minmax(0,3fr)] md:p-7">
      <Link href={`/bills/${bill.id}`} className="block h-72 overflow-hidden rounded-xl bg-surface-2 md:h-auto md:min-h-80">
        <Image
          key={bill.id}
          src={bill.thumb}
          alt={`${bill.title}, ${bill.place}`}
          width={bill.thumbWidth}
          height={bill.thumbHeight}
          unoptimized
          className="animate-rise h-full w-full object-cover object-top"
        />
      </Link>
      <div className="flex flex-col" aria-live="polite">
        <p className="text-xs text-ink-faint">
          {bill.place} · {bill.era} · read in {bill.result.processingTime.toFixed(1)}s
        </p>
        <h3 className="mt-1 text-xl font-semibold">{bill.title}</h3>
        <dl className="mt-4 grid grid-cols-2 gap-3 text-sm">
          <div className="col-span-2">
            <dt className="text-xs text-ink-faint">Supplier</dt>
            <dd className="font-medium">{data.supplier?.name ?? "Not printed"}</dd>
          </div>
          <div>
            <dt className="text-xs text-ink-faint">Type</dt>
            <dd>{data.document_type ? DOCUMENT_TYPE_LABELS[data.document_type] : "Bill"}</dd>
          </div>
          <div>
            <dt className="text-xs text-ink-faint">Total</dt>
            <dd className="font-semibold tabular-nums">{formatMoney(data.total_amount, data.currency ?? "INR")}</dd>
          </div>
          <div>
            <dt className="text-xs text-ink-faint">Date</dt>
            <dd>{data.bill_date ?? "—"}</dd>
          </div>
          <div>
            <dt className="text-xs text-ink-faint">Line items</dt>
            <dd>{data.line_items?.length || "—"}</dd>
          </div>
        </dl>
        <div className="mt-4">
          <BillChecks checks={checks} />
        </div>
        <div className="mt-auto flex flex-wrap gap-2 pt-5">
          <button
            type="button"
            onClick={next}
            className="rounded-md bg-accent px-4 py-2 text-sm font-semibold text-white hover:bg-accent-hover"
          >
            🎲 Show another bill
          </button>
          <Link
            href={`/bills/${bill.id}`}
            className="rounded-md border border-border-strong px-4 py-2 text-sm hover:border-accent"
          >
            See full result
          </Link>
        </div>
      </div>
    </div>
  );
}

function NumberField({
  label,
  value,
  onChange,
  min,
  max,
  suffix,
}: {
  label: string;
  value: number;
  onChange: (value: number) => void;
  min: number;
  max: number;
  suffix?: string;
}) {
  const id = useId();
  return (
    <div>
      <label htmlFor={id} className="text-sm text-ink-muted">
        {label}
      </label>
      <div className="mt-1 flex items-center gap-2">
        <input
          id={id}
          type="number"
          inputMode="numeric"
          min={min}
          max={max}
          value={value}
          onChange={(e) => {
            const next = Number(e.target.value);
            if (Number.isFinite(next)) onChange(Math.min(max, Math.max(min, next)));
          }}
          className="w-28 rounded-md border border-border-strong bg-surface px-3 py-2 text-base tabular-nums focus:border-accent"
        />
        {suffix ? <span className="text-sm text-ink-faint">{suffix}</span> : null}
      </div>
    </div>
  );
}

/**
 * Hours spent typing bills each month, and what's left when typing becomes a
 * quick review. The review time is an assumption, stated next to the result.
 */
export function SavingsCalculator() {
  const [clients, setClients] = useState(40);
  const [bills, setBills] = useState(60);
  const [minutes, setMinutes] = useState(3);
  const REVIEW_MINUTES = 0.5;

  const billsPerMonth = clients * bills;
  const typingHours = (billsPerMonth * minutes) / 60;
  const reviewHours = (billsPerMonth * REVIEW_MINUTES) / 60;
  const saved = Math.max(0, typingHours - reviewHours);

  return (
    <div className="grid gap-8 rounded-2xl border border-border bg-surface p-6 shadow-sm md:grid-cols-2 md:p-8">
      <div className="grid gap-5">
        <NumberField label="Clients who send you bills" value={clients} onChange={setClients} min={1} max={2000} />
        <NumberField label="Bills per client each month" value={bills} onChange={setBills} min={1} max={5000} />
        <NumberField
          label="Minutes to type one bill today"
          value={minutes}
          onChange={setMinutes}
          min={1}
          max={30}
          suffix="min"
        />
      </div>
      <div className="flex flex-col justify-center rounded-xl bg-accent-soft p-6" aria-live="polite">
        <p className="text-sm text-ink-muted">
          Your team types about <strong className="text-ink">{billsPerMonth.toLocaleString("en-IN")}</strong> bills a
          month, around <strong className="text-ink">{Math.round(typingHours).toLocaleString("en-IN")} hours</strong>.
        </p>
        <p className="mt-4 text-4xl font-semibold tracking-tight text-accent tabular-nums">
          ~{Math.round(saved).toLocaleString("en-IN")} hours
        </p>
        <p className="mt-1 font-medium">back every month</p>
        <p className="mt-4 text-xs text-ink-faint">
          Assumes about {REVIEW_MINUTES * 60} seconds to review each bill instead of typing it. Your numbers will
          vary; the pilot measures them on your own bills.
        </p>
      </div>
    </div>
  );
}
