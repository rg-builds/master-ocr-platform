import type { Metadata } from "next";

import { ButtonLink, JsonBlock, Section } from "@/components/ui";
import { API_BASE, type GalleryExample, fetchExamples } from "@/lib/api";

export const metadata: Metadata = {
  title: "Examples",
  description:
    "Worked extractions across invoices, resumes, identity documents, bank statements, and medical reports. Each shows the document, the schema, and the JSON returned.",
};

export default async function ExamplesPage() {
  let examples: GalleryExample[] = [];
  let error: string | null = null;

  try {
    examples = await fetchExamples();
  } catch (caught) {
    // The gallery is served by the API, so render a useful message instead of a
    // 500 when the backend is down.
    error = caught instanceof Error ? caught.message : "The examples API is unreachable.";
  }

  return (
    <>
      <Section
        eyebrow="Example gallery"
        title="Every one of these is the same endpoint"
        lead="No per-document code, no templates. The only thing that changes between these examples is the schema in the request. All sample documents are synthetic."
        className="border-t-0"
      >
        {error ? (
          <p
            role="alert"
            className="rounded-md border border-bad/40 bg-bad/10 px-4 py-3 text-sm text-bad"
          >
            Could not load examples: {error}
          </p>
        ) : (
          <p className="font-mono text-xs text-ink-faint">
            {examples.length} documents, {examples.length} schemas, one API.
          </p>
        )}
      </Section>

      {examples.map((example, index) => (
        <ExampleBlock key={example.id} example={example} index={index} />
      ))}
    </>
  );
}

function ExampleBlock({ example, index }: { example: GalleryExample; index: number }) {
  return (
    <Section id={example.id}>
      <div className="mb-6 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="mb-2 font-mono text-xs tracking-widest text-accent uppercase">
            {String(index + 1).padStart(2, "0")}
          </p>
          <h2 className="text-2xl font-semibold tracking-tight">{example.title}</h2>
          <p className="mt-2 max-w-xl text-sm leading-relaxed text-ink-muted">
            {example.summary}
          </p>
        </div>
        <div className="flex shrink-0 gap-2">
          <a
            href={`${API_BASE}${example.document_url}`}
            className="inline-flex items-center rounded-md border border-border-strong bg-surface-2 px-3.5 py-2 text-sm text-ink-muted transition-colors hover:border-accent hover:text-ink"
          >
            View document
          </a>
          {/* Requirement 6.3: one action to carry this example into the demo. */}
          <ButtonLink href={`/demo/developer?sample=${example.id}`} className="text-sm">
            Open in demo
          </ButtonLink>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <figure className="flex flex-col">
          <figcaption className="mb-2 font-mono text-[11px] tracking-widest text-ink-faint uppercase">
            Input schema
          </figcaption>
          <JsonBlock
            value={example.schema}
            label={`${example.title} schema`}
            className="max-h-96 flex-1 border border-border"
          />
        </figure>
        <figure className="flex flex-col">
          <figcaption className="mb-2 font-mono text-[11px] tracking-widest text-accent uppercase">
            Extracted JSON
          </figcaption>
          <JsonBlock
            value={example.output}
            label={`${example.title} output`}
            className="max-h-96 flex-1 border border-accent/30"
          />
        </figure>
      </div>
    </Section>
  );
}
