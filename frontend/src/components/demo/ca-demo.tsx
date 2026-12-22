"use client";

import Image from "next/image";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";

import { BillCredit } from "@/components/bills/bill-gallery";
import { BillResult } from "@/components/bills/bill-result";
import { Button, cx } from "@/components/ui";
import { ApiError, extractDemo, formatBytes, type Notice } from "@/lib/api";
import { BILL_SCHEMA, type BillData } from "@/lib/bill";
import { BILLS, type GalleryBill, getBill } from "@/lib/bills";

const MAX_BYTES = 5 * 1024 * 1024;
const ACCEPT = "image/jpeg,image/png,image/webp,application/pdf";

type Source =
  | { kind: "none" }
  | { kind: "bill"; bill: GalleryBill }
  | { kind: "upload"; file: File; previewUrl: string | null };

type Result = { data: BillData; processingTime: number; saved: boolean; notices: Notice[] };

export default function CaDemo({ initialBillId }: { initialBillId?: string }) {
  const initialBill = getBill(initialBillId) ?? null;
  const [source, setSource] = useState<Source>(
    initialBill ? { kind: "bill", bill: initialBill } : { kind: "none" },
  );
  const [result, setResult] = useState<Result | null>(
    initialBill
      ? { data: initialBill.result.data, processingTime: initialBill.result.processingTime, saved: true, notices: [] }
      : null,
  );
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<{ message: string; limited: boolean } | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const resultRef = useRef<HTMLDivElement>(null);
  const [dragging, setDragging] = useState(false);

  // Free the preview URL of an upload once it is replaced.
  const previewUrl = source.kind === "upload" ? source.previewUrl : null;
  useEffect(() => () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
  }, [previewUrl]);
  useEffect(() => () => abortRef.current?.abort(), []);

  const scrollToResult = () => {
    if (window.matchMedia("(max-width: 1023px)").matches) {
      resultRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  };

  const extract = useCallback(async (file: File) => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setRunning(true);
    setError(null);
    setResult(null);
    try {
      const response = await extractDemo({ file, schema: BILL_SCHEMA, signal: controller.signal });
      setResult({
        data: response.data as BillData,
        processingTime: response.processing_time,
        saved: false,
        notices: response.notices ?? [],
      });
    } catch (caught) {
      if (controller.signal.aborted) return;
      setError(describe(caught));
    } finally {
      if (!controller.signal.aborted) setRunning(false);
    }
  }, []);

  const pickBill = useCallback((bill: GalleryBill) => {
    abortRef.current?.abort();
    setRunning(false);
    setError(null);
    setSource({ kind: "bill", bill });
    setResult({ data: bill.result.data, processingTime: bill.result.processingTime, saved: true, notices: [] });
    scrollToResult();
  }, []);

  const shuffle = useCallback(() => {
    const current = source.kind === "bill" ? source.bill.id : null;
    const pool = BILLS.filter((bill) => bill.id !== current);
    pickBill(pool[Math.floor(Math.random() * pool.length)]);
  }, [pickBill, source]);

  const handleFile = useCallback(
    (file: File) => {
      if (file.size > MAX_BYTES) {
        setError({
          message: `That file is ${formatBytes(file.size)}. The demo takes up to ${formatBytes(MAX_BYTES)}; in the pilot there's no such limit.`,
          limited: false,
        });
        return;
      }
      const preview = file.type.startsWith("image/") ? URL.createObjectURL(file) : null;
      setSource({ kind: "upload", file, previewUrl: preview });
      scrollToResult();
      void extract(file);
    },
    [extract],
  );

  const runBillLive = useCallback(async () => {
    if (source.kind !== "bill") return;
    try {
      const response = await fetch(source.bill.image);
      const blob = await response.blob();
      await extract(new File([blob], `${source.bill.id}.jpg`, { type: "image/jpeg" }));
    } catch {
      setError({ message: "Couldn't load that bill. Please try again.", limited: false });
    }
  }, [extract, source]);

  return (
    <div className="mx-auto max-w-6xl px-5 py-10">
      <header className="mb-8 max-w-2xl">
        <p className="mb-3 text-xs font-semibold tracking-widest text-accent uppercase">Try a bill</p>
        <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">
          Drop in a bill. See it as clean data.
        </h1>
        <p className="mt-3 leading-relaxed text-ink-muted">
          Upload a photo or PDF of any bill, or pick one of our real bills. You get the supplier, GSTIN,
          items and tax split, with automatic checks, ready to download for Excel.
        </p>
      </header>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
        {/* Left: choose a bill */}
        <section aria-label="Choose a bill" className="flex flex-col gap-5">
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragging(false);
              const file = e.dataTransfer.files?.[0];
              if (file) handleFile(file);
            }}
            className={cx(
              "rounded-xl border-2 border-dashed bg-surface p-6 text-center transition-colors",
              dragging ? "border-accent bg-accent-soft" : "border-border-strong",
            )}
          >
            <p className="font-semibold">Upload a bill</p>
            <p className="mt-1 text-sm text-ink-muted">
              Photo or PDF, up to {formatBytes(MAX_BYTES)}. Handwritten is fine.
            </p>
            <Button className="mt-4" disabled={running} onClick={() => inputRef.current?.click()}>
              Choose photo or PDF
            </Button>
            <input
              ref={inputRef}
              type="file"
              accept={ACCEPT}
              className="sr-only"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) handleFile(file);
                e.target.value = "";
              }}
            />
            <p className="mt-3 text-xs text-ink-faint">
              Not stored after reading. Try it with an old bill if you prefer.
            </p>
          </div>

          <div className="rounded-xl border border-border bg-surface p-4">
            <div className="mb-3 flex items-center justify-between gap-2">
              <p className="text-sm font-semibold">Or try a real bill</p>
              <button
                type="button"
                onClick={shuffle}
                className="rounded-md border border-border-strong px-2.5 py-1 text-sm hover:border-accent"
              >
                🎲 Shuffle
              </button>
            </div>
            <ul className="grid grid-cols-4 gap-2">
              {BILLS.slice(0, 8).map((bill) => {
                const active = source.kind === "bill" && source.bill.id === bill.id;
                return (
                  <li key={bill.id}>
                    <button
                      type="button"
                      onClick={() => pickBill(bill)}
                      aria-pressed={active}
                      title={bill.title}
                      className={cx(
                        "block aspect-square w-full overflow-hidden rounded-md border-2 bg-surface-2",
                        active ? "border-accent" : "border-transparent hover:border-border-strong",
                      )}
                    >
                      <Image
                        src={bill.thumb}
                        alt={bill.title}
                        width={bill.thumbWidth}
                        height={bill.thumbHeight}
                        unoptimized
                        className="h-full w-full object-cover object-top"
                      />
                    </button>
                  </li>
                );
              })}
            </ul>
            <Link href="/bills" className="mt-3 inline-block text-sm text-accent hover:underline">
              See all {BILLS.length} real bills →
            </Link>
          </div>

          <Preview source={source} />
        </section>

        {/* Right: the result */}
        <section
          ref={resultRef}
          aria-label="Result"
          aria-live="polite"
          className="scroll-mt-24 rounded-xl border border-border bg-surface p-5 shadow-sm lg:self-start"
        >
          {running ? (
            <Working />
          ) : error ? (
            <ErrorState error={error} />
          ) : result ? (
            <>
              {result.saved && source.kind === "bill" ? (
                <div className="mb-4 flex flex-wrap items-center justify-between gap-2 rounded-lg bg-surface-2 px-3 py-2 text-sm">
                  <span className="text-ink-muted">
                    Saved result for <strong className="text-ink">{source.bill.title}</strong>
                  </span>
                  <button
                    type="button"
                    onClick={runBillLive}
                    className="font-semibold text-accent hover:underline"
                  >
                    Run it live →
                  </button>
                </div>
              ) : null}
              <BillResult
                data={result.data}
                notices={result.notices}
                review={result.saved && source.kind === "bill" ? source.bill.review : undefined}
                fileStem={source.kind === "bill" ? source.bill.id : "bill"}
                meta={{
                  processingTime: result.processingTime,
                  note: result.saved ? "saved result" : "live",
                }}
              />
            </>
          ) : (
            <Empty onShuffle={shuffle} />
          )}
        </section>
      </div>

      <p className="mt-10 text-sm text-ink-muted">
        Need your own fields or raw JSON?{" "}
        <Link href="/demo/developer" className="text-accent hover:underline">
          Open the developer playground →
        </Link>
      </p>
    </div>
  );
}

function Preview({ source }: { source: Source }) {
  if (source.kind === "none") return null;
  if (source.kind === "bill") {
    const { bill } = source;
    return (
      <figure className="rounded-xl border border-border bg-surface p-3">
        <Image
          src={bill.image}
          alt={`${bill.title}: the original bill`}
          width={bill.width}
          height={bill.height}
          unoptimized
          className="max-h-[520px] w-full rounded-md object-contain"
        />
        <figcaption className="mt-2 space-y-1">
          <p className="text-sm font-medium">
            {bill.title} <span className="font-normal text-ink-faint">· {bill.place}, {bill.era}</span>
          </p>
          <BillCredit bill={bill} />
        </figcaption>
      </figure>
    );
  }
  return (
    <figure className="rounded-xl border border-border bg-surface p-3">
      {source.previewUrl ? (
        // A local object URL of the visitor's own file; next/image can't optimise it.
        // eslint-disable-next-line @next/next/no-img-element
        <img src={source.previewUrl} alt="Your uploaded bill" className="max-h-[520px] w-full rounded-md object-contain" />
      ) : (
        <div className="grid h-32 place-items-center rounded-md bg-surface-2 text-sm text-ink-muted">PDF</div>
      )}
      <figcaption className="mt-2 text-sm text-ink-muted">
        {source.file.name} · {formatBytes(source.file.size)}
      </figcaption>
    </figure>
  );
}

function Working() {
  return (
    <div className="flex min-h-[320px] flex-col items-center justify-center gap-3 text-center" role="status">
      <div className="flex gap-1.5" aria-hidden="true">
        {[0, 1, 2].map((i) => (
          <span
            key={i}
            className="h-2.5 w-2.5 animate-bounce rounded-full bg-accent"
            style={{ animationDelay: `${i * 130}ms` }}
          />
        ))}
      </div>
      <p className="font-medium">Reading the bill…</p>
      <p className="text-sm text-ink-faint">Usually 5 to 15 seconds.</p>
    </div>
  );
}

function Empty({ onShuffle }: { onShuffle: () => void }) {
  return (
    <div className="flex min-h-[320px] flex-col items-center justify-center gap-3 text-center">
      <p className="font-semibold">Your bill will appear here as a clean table</p>
      <p className="max-w-sm text-sm text-ink-muted">
        Supplier, GSTIN, bill number, items, tax split and total, with checks on the GST maths.
      </p>
      <Button variant="secondary" onClick={onShuffle}>
        Show me a random real bill
      </Button>
    </div>
  );
}

function ErrorState({ error }: { error: { message: string; limited: boolean } }) {
  return (
    <div role="alert" className="flex min-h-[320px] flex-col items-center justify-center gap-3 text-center">
      <p className="font-semibold text-ink">
        {error.limited ? "You've tried a few bills already" : "We couldn't read that one"}
      </p>
      <p className="max-w-sm text-sm text-ink-muted">{error.message}</p>
      {error.limited ? (
        <Link
          href="/pilot"
          className="rounded-md bg-accent px-4 py-2 text-sm font-semibold text-white hover:bg-accent-hover"
        >
          Start a free pilot for your firm
        </Link>
      ) : null}
    </div>
  );
}

function describe(error: unknown): { message: string; limited: boolean } {
  if (error instanceof ApiError) {
    if (error.status === 429) {
      return {
        message:
          "The public demo allows a few bills every few minutes. Browse the saved results meanwhile, or start a free pilot to run your clients' bills without limits.",
        limited: true,
      };
    }
    if (error.status === 413) return { message: `${error.message} Try a smaller photo.`, limited: false };
    if (error.status === 504) {
      return { message: "That took too long. Very long PDFs can time out in the demo.", limited: false };
    }
    return { message: error.message, limited: false };
  }
  if (error instanceof TypeError) {
    return { message: "Couldn't reach the server. Check your connection and try again.", limited: false };
  }
  return { message: error instanceof Error ? error.message : "Something went wrong.", limited: false };
}
