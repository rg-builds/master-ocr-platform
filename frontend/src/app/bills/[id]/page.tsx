import type { Metadata } from "next";
import Image from "next/image";
import Link from "next/link";
import { notFound } from "next/navigation";

import { BillCard, BillCredit } from "@/components/bills/bill-gallery";
import { BillResult } from "@/components/bills/bill-result";
import { ButtonLink } from "@/components/ui";
import { BILLS, getBill } from "@/lib/bills";

export function generateStaticParams() {
  return BILLS.map((bill) => ({ id: bill.id }));
}

export const dynamicParams = false;

export async function generateMetadata({ params }: PageProps<"/bills/[id]">): Promise<Metadata> {
  const { id } = await params;
  const bill = getBill(id);
  if (!bill) return {};
  return {
    title: `${bill.title}, ${bill.place}`,
    description: `${bill.blurb} See what Accountimate read from this real bill.`,
    openGraph: { images: [{ url: bill.thumb }] },
  };
}

export default async function BillPage({ params }: PageProps<"/bills/[id]">) {
  const { id } = await params;
  const bill = getBill(id);
  if (!bill) notFound();

  // The next three bills in the gallery, wrapping round, so every page links onward.
  const start = BILLS.findIndex((b) => b.id === bill.id);
  const others = [1, 2, 3].map((step) => BILLS[(start + step) % BILLS.length]);

  return (
    <div className="mx-auto max-w-6xl px-5 py-10">
      <nav aria-label="Breadcrumb" className="mb-6 text-sm text-ink-faint">
        <Link href="/bills" className="hover:text-ink">
          Real bills
        </Link>{" "}
        / <span className="text-ink-muted">{bill.title}</span>
      </nav>

      <div className="grid gap-8 lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)]">
        <figure className="lg:sticky lg:top-24 lg:self-start">
          <a href={bill.image} target="_blank" rel="noopener noreferrer" title="Open full size">
            <Image
              src={bill.image}
              alt={`${bill.title}: the original bill`}
              width={bill.width}
              height={bill.height}
              unoptimized
              priority
              className="max-h-[78vh] w-full rounded-xl border border-border bg-surface object-contain shadow-sm"
            />
          </a>
          <figcaption className="mt-3">
            <BillCredit bill={bill} />
          </figcaption>
        </figure>

        <div>
          <p className="text-xs font-semibold tracking-widest text-accent uppercase">
            {bill.place} · {bill.era}
          </p>
          <h1 className="mt-2 text-2xl font-semibold tracking-tight sm:text-3xl">{bill.title}</h1>
          <p className="mt-2 leading-relaxed text-ink-muted">{bill.blurb}</p>

          <div className="mt-6 rounded-xl border border-border bg-surface p-5 shadow-sm">
            <BillResult
              data={bill.result.data}
              fileStem={bill.id}
              review={bill.review}
              meta={{ processingTime: bill.result.processingTime, note: "saved result, unedited" }}
            />
          </div>

          <div className="mt-6 flex flex-wrap gap-3">
            <ButtonLink href={`/demo?bill=${bill.id}`}>Run this bill live</ButtonLink>
            <ButtonLink href="/demo" variant="secondary">
              Try your own bill
            </ButtonLink>
          </div>
        </div>
      </div>

      <section className="mt-16 border-t border-border pt-10">
        <h2 className="mb-5 text-lg font-semibold">More real bills</h2>
        <ul className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          {others.map((other) => (
            <li key={other.id}>
              <BillCard bill={other} />
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
