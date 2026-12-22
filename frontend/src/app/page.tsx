import Image from "next/image";
import Link from "next/link";

import { BillCard } from "@/components/bills/bill-gallery";
import { BillShuffle, SavingsCalculator } from "@/components/home/interactive";
import { ButtonAnchor, ButtonLink, Section } from "@/components/ui";
import { checkBill, formatMoney } from "@/lib/bill";
import { BILLS, FEATURED_IDS, HERO_BILL_ID, getBill } from "@/lib/bills";
import {
  BILL_TYPES,
  CONTACT_EMAIL,
  CONTACT_PHONE,
  FAQ,
  FOUNDER,
  HEADLINE,
  HOW_IT_WORKS,
  SUBHEAD,
  WHATSAPP_HELLO,
  formatPhone,
  whatsappLink,
} from "@/lib/site";

export default function HomePage() {
  return (
    <>
      <Hero />
      <BillTypeStrip />
      <HardBills />
      <HowItWorks />
      <Shuffle />
      <Savings />
      <Trust />
      <About />
      <PilotOffer />
      <Faq />
    </>
  );
}

function Hero() {
  const bill = getBill(HERO_BILL_ID)!;
  const data = bill.result.data;
  const checks = checkBill(data).filter((check) => check.status === "ok").slice(0, 3);
  const handwrittenCount = BILLS.filter((b) => b.tags.includes("handwritten")).length;

  return (
    <section className="ledger relative overflow-hidden px-5 pt-14 pb-16 sm:pt-20">
      <div className="mx-auto grid max-w-6xl items-center gap-12 lg:grid-cols-[minmax(0,6fr)_minmax(0,5fr)]">
        <div>
          <p className="mb-5 inline-flex items-center gap-2 rounded-full border border-border bg-surface px-3 py-1 text-xs font-medium text-ink-muted">
            <span className="h-1.5 w-1.5 rounded-full bg-good" aria-hidden="true" />
            Free pilot for CA firms
          </p>
          <h1 className="text-4xl leading-[1.08] font-semibold tracking-tight text-balance sm:text-5xl lg:text-6xl">
            {HEADLINE}
          </h1>
          <p className="mt-6 max-w-xl text-lg leading-relaxed text-ink-muted">{SUBHEAD}</p>
          <div className="mt-8 flex flex-col gap-3 sm:flex-row">
            <ButtonLink href="/demo" className="px-6 py-3 text-base">
              Try it on a bill
            </ButtonLink>
            <ButtonLink href="/bills" variant="secondary" className="px-6 py-3 text-base">
              See {BILLS.length} real bills
            </ButtonLink>
          </div>
          <p className="mt-5 text-sm text-ink-faint">
            No signup. Includes {handwrittenCount} handwritten bills, and bills in Hindi, Kannada and Malayalam.
          </p>
        </div>

        {/* Before and after: a real bill photo, and what was read from it. */}
        <div className="relative mx-auto w-full max-w-md lg:max-w-none">
          <div className="relative w-[72%] -rotate-2 overflow-hidden rounded-xl border border-border bg-surface p-2 shadow-lg">
            <div className="relative overflow-hidden rounded-lg [--scan-distance:340px] sm:[--scan-distance:400px]">
              <Image
                src={bill.thumb}
                alt="A real restaurant GST tax invoice from Navi Mumbai, photographed in hand"
                width={bill.thumbWidth}
                height={bill.thumbHeight}
                unoptimized
                priority
                className="h-[360px] w-full object-cover object-top sm:h-[420px]"
              />
              <span
                aria-hidden="true"
                className="animate-scan absolute inset-x-0 top-0 h-10 bg-gradient-to-b from-transparent via-accent/25 to-transparent"
              />
            </div>
          </div>

          <div className="animate-rise absolute right-0 bottom-[-28px] w-[78%] rounded-xl border border-border bg-surface p-4 shadow-xl sm:p-5">
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <p className="text-xs text-ink-faint">Tax invoice · read in {bill.result.processingTime.toFixed(1)}s</p>
                <p className="truncate font-semibold">{data.supplier?.name}</p>
                <p className="font-mono text-xs text-ink-muted">GSTIN {data.supplier?.gstin}</p>
              </div>
              <span className="shrink-0 rounded-full bg-good-soft px-2 py-0.5 text-xs font-medium text-good">
                Checked
              </span>
            </div>
            <table className="mt-3 w-full text-xs">
              <tbody>
                {(data.line_items ?? []).slice(0, 4).map((item, i) => (
                  <tr key={i} className="border-t border-border">
                    <td className="py-1 pr-2 text-ink">{item.description}</td>
                    <td className="py-1 text-right tabular-nums">{formatMoney(item.amount)}</td>
                  </tr>
                ))}
                <tr className="border-t border-border text-ink-muted">
                  <td className="py-1 pr-2">CGST + SGST</td>
                  <td className="py-1 text-right tabular-nums">
                    {formatMoney((data.cgst ?? 0) + (data.sgst ?? 0))}
                  </td>
                </tr>
                <tr className="border-t border-border-strong font-semibold">
                  <td className="py-1.5 pr-2">Total</td>
                  <td className="py-1.5 text-right tabular-nums">{formatMoney(data.total_amount)}</td>
                </tr>
              </tbody>
            </table>
            <ul className="mt-2 space-y-0.5 text-[11px] text-good">
              {checks.map((check) => (
                <li key={check.id}>✓ {check.label}</li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </section>
  );
}

function BillTypeStrip() {
  return (
    <div className="border-y border-border bg-surface px-5 py-5">
      <ul className="mx-auto flex max-w-6xl flex-wrap items-center justify-center gap-x-6 gap-y-2 text-sm text-ink-muted">
        {BILL_TYPES.map((type) => (
          <li key={type} className="flex items-center gap-2">
            <span className="text-good" aria-hidden="true">✓</span>
            {type}
          </li>
        ))}
      </ul>
    </div>
  );
}

function HardBills() {
  const featured = FEATURED_IDS.map((id) => getBill(id)).filter((b) => b !== undefined);
  return (
    <Section
      eyebrow="Hard bills, handled"
      title="The bills that take longest to type"
      lead="Handwritten receipts, long regional-language utility bills, ten handwritten lines with a stamp across them. These are real bills, and each card shows what was read from it."
    >
      <ul className="grid grid-cols-1 gap-5 md:grid-cols-3">
        {featured.map((bill) => (
          <li key={bill.id}>
            <BillCard bill={bill} />
          </li>
        ))}
      </ul>
      <div className="mt-8">
        <Link href="/bills" className="font-semibold text-accent hover:underline">
          Browse all {BILLS.length} real bills →
        </Link>
      </div>
    </Section>
  );
}

function HowItWorks() {
  return (
    <Section eyebrow="How it works" title="Typing becomes checking">
      <ol className="grid grid-cols-1 gap-5 md:grid-cols-3">
        {HOW_IT_WORKS.map((item) => (
          <li key={item.step} className="rounded-xl border border-border bg-surface p-6 shadow-sm">
            <span className="grid h-9 w-9 place-items-center rounded-full bg-accent-soft font-semibold text-accent">
              {item.step}
            </span>
            <h3 className="mt-4 text-lg font-semibold">{item.title}</h3>
            <p className="mt-2 text-sm leading-relaxed text-ink-muted">{item.body}</p>
          </li>
        ))}
      </ol>
    </Section>
  );
}

function Shuffle() {
  return (
    <Section
      eyebrow="See for yourself"
      title="Pick a bill, any bill"
      lead="Every click shows a different real bill and what the engine read from it, unedited."
    >
      <BillShuffle />
    </Section>
  );
}

function Savings() {
  return (
    <Section
      eyebrow="Time back"
      title="How many hours does your team spend typing bills?"
      lead="Put in your own numbers."
    >
      <SavingsCalculator />
    </Section>
  );
}

const TRUST = [
  {
    title: "Not stored",
    body: "Bills are read in memory and not saved on our servers afterwards.",
  },
  {
    title: "Not used for training",
    body: "Your clients' bills are never used to train AI models.",
  },
  {
    title: "NDA on request",
    body: "For the pilot we're happy to sign an NDA with your firm before you share anything.",
  },
  {
    title: "A clear processing chain",
    body: "Our app runs on AWS in Mumbai. The reading itself is done through OpenAI's API. Nothing else touches the bill.",
  },
];

function Trust() {
  return (
    <Section
      eyebrow="Your clients' data"
      title="Built for client confidentiality"
      lead="You're trusted with your clients' books. Here's exactly what happens to a bill."
    >
      <ul className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {TRUST.map((item) => (
          <li key={item.title} className="rounded-xl border border-border bg-surface p-5">
            <p className="font-semibold">{item.title}</p>
            <p className="mt-1.5 text-sm leading-relaxed text-ink-muted">{item.body}</p>
          </li>
        ))}
      </ul>
      <Link href="/security" className="mt-6 inline-block font-semibold text-accent hover:underline">
        Read the details →
      </Link>
    </Section>
  );
}

function About() {
  const whatsapp = whatsappLink(WHATSAPP_HELLO);
  return (
    <Section id="about" eyebrow="Who's behind Accountimate">
      <div className="flex flex-col gap-6 rounded-2xl border border-border bg-surface p-6 sm:flex-row sm:items-start sm:p-8">
        <div
          aria-hidden
          className="flex h-20 w-20 shrink-0 items-center justify-center rounded-full bg-accent-soft text-2xl font-semibold text-accent"
        >
          {FOUNDER.initials}
        </div>
        <div className="max-w-2xl">
          <h2 className="text-2xl font-semibold tracking-tight">{FOUNDER.name}</h2>
          <p className="mt-1 text-sm font-medium text-ink-muted">{FOUNDER.credentials}</p>
          {FOUNDER.bio.map((paragraph) => (
            <p key={paragraph.slice(0, 24)} className="mt-4 leading-relaxed text-ink-muted">
              {paragraph}
            </p>
          ))}
          <div className="mt-6 flex flex-wrap gap-3">
            {whatsapp ? (
              <ButtonAnchor href={whatsapp} target="_blank" rel="noopener noreferrer">
                WhatsApp me
              </ButtonAnchor>
            ) : null}
            {CONTACT_PHONE ? (
              <ButtonAnchor variant="secondary" href={`tel:+${CONTACT_PHONE}`}>
                Call {formatPhone(CONTACT_PHONE)}
              </ButtonAnchor>
            ) : null}
            {CONTACT_EMAIL ? (
              <ButtonAnchor variant="secondary" href={`mailto:${CONTACT_EMAIL}`}>
                {CONTACT_EMAIL}
              </ButtonAnchor>
            ) : null}
          </div>
        </div>
      </div>
    </Section>
  );
}

function PilotOffer() {
  return (
    <section className="px-5 py-20">
      <div className="mx-auto max-w-4xl rounded-2xl bg-ink px-6 py-12 text-center text-white sm:px-12">
        <p className="text-xs font-semibold tracking-widest text-white/70 uppercase">Free pilot</p>
        <h2 className="mt-3 text-3xl font-semibold tracking-tight text-balance sm:text-4xl">
          Send us one month of your clients&apos; bills
        </h2>
        <p className="mx-auto mt-4 max-w-2xl text-white/80">
          We&apos;re working closely with a small group of CA firms. We process a month-end batch for you, set
          up the export to match how your firm imports, and you tell us honestly what works. No cost.
        </p>
        <div className="mt-8 flex flex-col justify-center gap-3 sm:flex-row">
          <Link
            href="/pilot"
            className="rounded-md bg-white px-6 py-3 font-semibold text-ink hover:bg-white/90"
          >
            Apply for the free pilot
          </Link>
          <Link
            href="/demo"
            className="rounded-md border border-white/30 px-6 py-3 font-semibold text-white hover:bg-white/10"
          >
            Try a bill first
          </Link>
        </div>
      </div>
    </section>
  );
}

function Faq() {
  return (
    <Section eyebrow="Questions" title="What CAs ask us">
      <div className="divide-y divide-border rounded-xl border border-border bg-surface">
        {FAQ.map((item) => (
          <details key={item.q} className="group px-5 py-4">
            <summary className="flex cursor-pointer list-none items-center justify-between gap-4 font-medium">
              {item.q}
              <span aria-hidden="true" className="text-ink-faint transition-transform group-open:rotate-45">
                +
              </span>
            </summary>
            <p className="mt-3 max-w-3xl text-sm leading-relaxed text-ink-muted">{item.a}</p>
          </details>
        ))}
      </div>
    </Section>
  );
}
