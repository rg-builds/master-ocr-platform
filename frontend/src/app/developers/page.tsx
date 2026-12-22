import type { Metadata } from "next";

import { API_BASE } from "@/lib/api";
import {
  DIFFERENTIATORS,
  DOCUMENT_TYPES,
  HOW_IT_WORKS,
  SCHEMA_WORKFLOW,
  WORKED_EXAMPLE,
} from "@/lib/content";
import { Arrow, ButtonLink, Card, JsonBlock, Section } from "@/components/ui";

export const metadata: Metadata = {
  title: "Developers & API",
  description:
    "Schema-driven document extraction API: send a PDF or image and the JSON shape you want, get validated structured data back.",
};

export default function DevelopersPage() {
  return (
    <>
      <Hero />
      <SupportedDocuments />
      <HowItWorks />
      <WhyMasterOcr />
      <SchemaWorkflow />
      <WorkedExample />
      <ClosingCta />
    </>
  );
}

function Hero() {
  return (
    <section className="relative overflow-hidden px-6 pt-20 pb-16">
      {/* Soft radial wash behind the headline. */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-x-0 top-0 h-[420px] bg-[radial-gradient(60%_100%_at_50%_0%,rgba(79,156,249,0.13),transparent)]"
      />
      <div className="relative mx-auto max-w-3xl text-center">
        <p className="mb-5 inline-flex items-center gap-2 rounded-full border border-border bg-surface px-3 py-1 font-mono text-xs text-ink-muted">
          <span className="h-1.5 w-1.5 rounded-full bg-good" aria-hidden="true" />
          For developers
        </p>
        <h1 className="text-4xl font-semibold tracking-tight text-balance sm:text-6xl">
          Turn any document into structured JSON
        </h1>
        <p className="mx-auto mt-6 max-w-2xl text-lg leading-relaxed text-ink-muted">
          Define the schema you want. Accountimate reads your PDFs and images and returns
          production-ready structured data, validated against that schema.
        </p>
        <div className="mt-9 flex flex-col justify-center gap-3 sm:flex-row">
          <ButtonLink href="/demo/developer" className="px-6 py-3 text-base">
            Try Demo
          </ButtonLink>
          <a
            href={`${API_BASE}/docs`}
            className="inline-flex items-center justify-center gap-2 rounded-md border border-border-strong bg-surface-2 px-6 py-3 text-base font-medium transition-colors hover:border-accent"
          >
            API Docs
          </a>
        </div>
        <p className="mt-5 font-mono text-xs text-ink-faint">
          The same engine behind the CA product, as an API. Playground needs no signup.
        </p>
      </div>
    </section>
  );
}

function SupportedDocuments() {
  return (
    <Section
      eyebrow="Supported documents"
      title="One API across document types"
      lead="These are starting points, not a fixed list. Anything readable works, because the output shape comes from your request rather than a per-type parser."
    >
      <ul className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {DOCUMENT_TYPES.map((doc) => (
          <li key={doc.name}>
            <Card className="h-full hover:border-border-strong">
              <h3 className="font-medium">{doc.name}</h3>
              <p className="mt-1.5 text-sm leading-relaxed text-ink-muted">{doc.detail}</p>
            </Card>
          </li>
        ))}
      </ul>
    </Section>
  );
}

function HowItWorks() {
  return (
    <Section eyebrow="How it works" title="Three steps, one request">
      <ol className="grid grid-cols-1 gap-5 md:grid-cols-3">
        {HOW_IT_WORKS.map((item) => (
          <li key={item.step}>
            <Card className="h-full">
              <span className="font-mono text-xs tracking-widest text-accent">{item.step}</span>
              <h3 className="mt-3 text-lg font-medium">{item.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-ink-muted">{item.body}</p>
            </Card>
          </li>
        ))}
      </ol>
    </Section>
  );
}

function WhyMasterOcr() {
  return (
    <Section eyebrow="Why Accountimate" title="Built to be integrated, not demoed once">
      <ul className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
        {DIFFERENTIATORS.map((item) => (
          <li key={item.title}>
            <Card className="h-full">
              <h3 className="font-medium">{item.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-ink-muted">{item.body}</p>
            </Card>
          </li>
        ))}
      </ul>
    </Section>
  );
}

function SchemaWorkflow() {
  return (
    <Section
      eyebrow="The differentiator"
      title="Change the schema, not the code"
      lead="Traditional pipelines hard-code a parser per document type, so the backlog grows with every new layout. Here the contract lives in the request."
    >
      <div className="grid grid-cols-1 items-center gap-6 lg:grid-cols-[1fr_auto_1fr]">
        <figure>
          <figcaption className="mb-2 font-mono text-xs tracking-widest text-ink-faint uppercase">
            Input schema
          </figcaption>
          <JsonBlock
            value={SCHEMA_WORKFLOW.input}
            label="Input schema"
            className="border border-border"
          />
        </figure>

        <div className="hidden text-ink-faint lg:block" aria-hidden="true">
          <svg width="34" height="18" viewBox="0 0 34 18" fill="none">
            <path
              d="M1 9h31m0 0l-7-7m7 7l-7 7"
              stroke="currentColor"
              strokeWidth="1.5"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </div>
        <Arrow className="lg:hidden" />

        <figure>
          <figcaption className="mb-2 font-mono text-xs tracking-widest text-ink-faint uppercase">
            Output
          </figcaption>
          <JsonBlock
            value={SCHEMA_WORKFLOW.output}
            label="Extracted output"
            className="border border-border"
          />
        </figure>
      </div>

      <p className="mt-8 text-sm text-ink-muted">
        No retraining. No template creation. Simply modify the schema.
      </p>
    </Section>
  );
}

function WorkedExample() {
  const { document, schema, output } = WORKED_EXAMPLE;
  return (
    <Section
      eyebrow="Example"
      title="Document, schema, result"
      lead="A real invoice extraction, end to end. Note that the line item table becomes a typed array of objects, and the total arrives as a number rather than the string on the page."
    >
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        <figure className="flex flex-col">
          <figcaption className="mb-2 font-mono text-xs tracking-widest text-ink-faint uppercase">
            1. Document
          </figcaption>
          <div className="scrollbar-slim flex-1 overflow-auto rounded-md border border-border bg-surface p-4">
            <p className="mb-3 border-b border-border pb-2 font-mono text-sm font-semibold">
              {document.title}
            </p>
            <pre className="font-mono text-[11.5px] leading-relaxed whitespace-pre-wrap text-ink-muted">
              {document.lines.join("\n")}
            </pre>
          </div>
        </figure>

        <figure className="flex flex-col">
          <figcaption className="mb-2 font-mono text-xs tracking-widest text-ink-faint uppercase">
            2. Schema
          </figcaption>
          <JsonBlock
            value={schema}
            label="Requested schema"
            className="h-full border border-border"
          />
        </figure>

        <figure className="flex flex-col">
          <figcaption className="mb-2 font-mono text-xs tracking-widest text-accent uppercase">
            3. Output JSON
          </figcaption>
          <JsonBlock
            value={output}
            label="Extracted JSON"
            className="h-full border border-accent/30"
          />
        </figure>
      </div>
    </Section>
  );
}

function ClosingCta() {
  return (
    <Section className="text-center">
      <h2 className="text-3xl font-semibold tracking-tight text-balance sm:text-4xl">
        Run it on your own document
      </h2>
      <p className="mx-auto mt-4 max-w-xl text-ink-muted">
        The playground is open and works on the document sitting in your downloads folder right
        now. For an API key, apply via the pilot form.
      </p>
      <div className="mt-8 flex flex-col justify-center gap-3 sm:flex-row">
        <ButtonLink href="/demo/developer" className="px-6 py-3 text-base">
          Try Live Demo
        </ButtonLink>
        <a
          href={`${API_BASE}/docs`}
          className="inline-flex items-center justify-center rounded-md border border-border-strong bg-surface-2 px-6 py-3 text-base font-medium transition-colors hover:border-accent"
        >
          View API Documentation
        </a>
      </div>
    </Section>
  );
}
