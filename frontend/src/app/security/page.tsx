import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Security & privacy",
  description:
    "What happens to a bill you upload to Accountimate: where it goes, who sees it, and what is kept. Written for CA firms.",
};

const SECTIONS = [
  {
    q: "What happens when I upload a bill?",
    a: [
      "The bill is sent to our server, converted to an image in memory, and passed to the AI model that reads it. The result comes straight back to your browser.",
      "We don't write the bill to disk and don't keep a copy after the result is returned. Our logs record that a request happened, whether it succeeded and how long it took, never the bill or what was on it.",
    ],
  },
  {
    q: "Who reads the bill?",
    a: [
      "The reading is done by OpenAI's API. Under OpenAI's API terms, data sent through the API is not used to train their models. OpenAI may keep API requests for up to 30 days to monitor for abuse, after which they're deleted.",
      "No person at Accountimate looks at bills you upload in the demo.",
    ],
  },
  {
    q: "Where is it processed?",
    a: [
      "Our application runs on Amazon Web Services in the Mumbai region (ap-south-1). The AI reading happens on OpenAI's infrastructure. We're working on keeping the whole chain in India for firms that need it.",
    ],
  },
  {
    q: "What about the pilot?",
    a: [
      "During a pilot you share bills with us so we can process a month-end batch for you. We use them only to produce your results, keep them only as long as the pilot needs, and delete them when you ask or when the pilot ends.",
      "We're happy to sign an NDA with your firm before you share anything. If you'd rather start with old or already-filed bills, that works too.",
    ],
  },
  {
    q: "What do you store about me?",
    a: [
      "If you apply for the pilot, we store the details you type into the form (name, firm, city, phone, number of clients and accounting software) so we can contact you. Nothing else.",
    ],
  },
  {
    q: "Is the connection encrypted?",
    a: [
      "Yes. The site and the API are served only over HTTPS (TLS 1.2 or 1.3), with a certificate from Let's Encrypt; plain HTTP links redirect to HTTPS. Bills are also encrypted on the way from our server to OpenAI's API.",
    ],
  },
];

export default function SecurityPage() {
  return (
    <div className="mx-auto max-w-3xl px-5 py-14">
      <p className="mb-3 text-xs font-semibold tracking-widest text-accent uppercase">Security &amp; privacy</p>
      <h1 className="text-3xl font-semibold tracking-tight text-balance sm:text-4xl">
        What happens to a bill you give us
      </h1>
      <p className="mt-4 text-lg leading-relaxed text-ink-muted">
        You&apos;re trusted with your clients&apos; books, so here it is in plain language. If anything here is
        unclear, ask us before you share a single bill.
      </p>

      <div className="mt-10 space-y-8">
        {SECTIONS.map((section) => (
          <section key={section.q} className="rounded-xl border border-border bg-surface p-6">
            <h2 className="text-lg font-semibold">{section.q}</h2>
            {section.a.map((paragraph) => (
              <p key={paragraph} className="mt-3 leading-relaxed text-ink-muted">
                {paragraph}
              </p>
            ))}
          </section>
        ))}
      </div>

      <div className="mt-10 rounded-xl bg-accent-soft p-6">
        <p className="font-semibold">Questions about confidentiality?</p>
        <p className="mt-1 text-sm text-ink-muted">
          Tell us what your firm needs when you apply. We&apos;ll answer before you share anything.
        </p>
        <Link
          href="/pilot"
          className="mt-4 inline-block rounded-md bg-accent px-4 py-2 text-sm font-semibold text-white hover:bg-accent-hover"
        >
          Apply for the free pilot
        </Link>
      </div>
    </div>
  );
}
