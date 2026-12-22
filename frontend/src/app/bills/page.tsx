import type { Metadata } from "next";

import { BillGallery } from "@/components/bills/bill-gallery";
import { ButtonLink } from "@/components/ui";
import { BILLS } from "@/lib/bills";

export const metadata: Metadata = {
  title: "Real bill gallery",
  description:
    "Real handwritten bills, GST invoices, thermal receipts and regional-language bills, each shown with exactly what Accountimate read from it.",
};

export default function BillsPage() {
  const indian = BILLS.filter((bill) => bill.tags.includes("india")).length;
  const handwritten = BILLS.filter((bill) => bill.tags.includes("handwritten")).length;
  return (
    <div className="mx-auto max-w-6xl px-5 py-14">
      <header className="mb-10 max-w-2xl">
        <p className="mb-3 text-xs font-semibold tracking-widest text-accent uppercase">Real bill gallery</p>
        <h1 className="text-3xl font-semibold tracking-tight text-balance sm:text-4xl">
          Real bills, and exactly what we read from them
        </h1>
        <p className="mt-4 leading-relaxed text-ink-muted">
          {BILLS.length} real documents: {handwritten} handwritten, {indian} from India, in English, Hindi,
          Kannada, Malayalam and more. Nothing here is a mock-up. Open any bill to see the full result
          and the checks, or run it again yourself.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <ButtonLink href="/demo">Try your own bill</ButtonLink>
          <ButtonLink href="/pilot" variant="secondary">
            Start free pilot
          </ButtonLink>
        </div>
      </header>
      <BillGallery bills={BILLS} />
      <p className="mt-10 max-w-3xl text-xs text-ink-faint">
        Every bill was published by its author under an open licence on Wikimedia Commons and is
        credited on its own page. Results are saved from a real run of the engine, unedited.
      </p>
    </div>
  );
}
