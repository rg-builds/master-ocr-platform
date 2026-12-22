import type { Metadata } from "next";

import { PilotForm } from "@/components/pilot-form";

export const metadata: Metadata = {
  title: "Free pilot for CA firms",
  description:
    "Send us one month of your clients' bills. We process them free, set up the export to match your firm, and you tell us what works.",
};

const STEPS = [
  ["15-minute call", "We look at the bills that slow your team down and how you import into Tally or Excel."],
  ["One month-end batch", "You share a month of bills, any mix. We return clean, checked sheets in your format."],
  ["Honest review", "You tell us what saved time and what didn't. No cost, no commitment."],
] as const;

export default async function PilotPage({ searchParams }: PageProps<"/pilot">) {
  const params = await searchParams;
  const ref = typeof params?.ref === "string" ? params.ref.slice(0, 60) : undefined;

  return (
    <div className="mx-auto grid max-w-6xl gap-12 px-5 py-14 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
      <div>
        <p className="mb-3 text-xs font-semibold tracking-widest text-accent uppercase">Free pilot</p>
        <h1 className="text-3xl font-semibold tracking-tight text-balance sm:text-4xl">
          Let us take one month-end off your team&apos;s hands
        </h1>
        <p className="mt-4 leading-relaxed text-ink-muted">
          We&apos;re working closely with a small group of CA firms to shape Accountimate around real
          workflows. The pilot is free.
        </p>
        <ol className="mt-8 space-y-5">
          {STEPS.map(([title, body], index) => (
            <li key={title} className="flex gap-4">
              <span className="grid h-8 w-8 shrink-0 place-items-center rounded-full bg-accent-soft text-sm font-semibold text-accent">
                {index + 1}
              </span>
              <div>
                <p className="font-semibold">{title}</p>
                <p className="text-sm leading-relaxed text-ink-muted">{body}</p>
              </div>
            </li>
          ))}
        </ol>
      </div>
      <PilotForm refTag={ref} />
    </div>
  );
}
