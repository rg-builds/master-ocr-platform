"use client";

import dynamic from "next/dynamic";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { Button, JsonBlock, cx } from "@/components/ui";
import { IconButton, Panel, PanelMessage } from "@/components/demo/panels";
import {
  ApiError,
  type DemoInfo,
  type ExtractionResult,
  type GalleryExample,
  extractDemo,
  fetchDemoInfo,
  fetchExamples,
  fetchSampleFile,
  formatBytes,
} from "@/lib/api";

// Monaco is heavy and browser-only, so it loads on demand and never on the server.
const SchemaEditor = dynamic(() => import("@/components/demo/schema-editor"), {
  ssr: false,
  loading: () => (
    <div className="p-4 font-mono text-xs text-ink-faint" role="status">
      Loading editor…
    </div>
  ),
});

/** Sample ids the demo offers, in the order the PRD lists them. */
const SAMPLE_ORDER = ["invoice", "resume", "pan", "aadhaar", "passport", "driver_license"];

/** An empty schema means auto mode: the model chooses the fields itself. */
const AUTO_SCHEMA_TEXT = "{}";

/**
 * Where the schema in the editor came from. An upload switches to auto mode
 * unless the visitor typed their own schema, which is never overwritten.
 */
type SchemaSource = "auto" | "sample" | "custom";

type Selection =
  | { kind: "none" }
  | { kind: "upload"; file: File }
  | { kind: "sample"; id: string; title: string };

export default function DemoWorkspace({ initialSampleId }: { initialSampleId?: string }) {
  const [demoInfo, setDemoInfo] = useState<DemoInfo | null>(null);
  const [samples, setSamples] = useState<GalleryExample[]>([]);
  const [metaError, setMetaError] = useState<string | null>(null);

  const [selection, setSelection] = useState<Selection>({ kind: "none" });
  const [schemaText, setSchemaText] = useState(AUTO_SCHEMA_TEXT);
  const [schemaSource, setSchemaSource] = useState<SchemaSource>("auto");

  const [running, setRunning] = useState(false);
  const [result, setResult] = useState<ExtractionResult | null>(null);
  const [runError, setRunError] = useState<string | null>(null);

  const abortRef = useRef<AbortController | null>(null);

  // Load demo limits and the sample list once.
  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const [info, examples] = await Promise.all([fetchDemoInfo(), fetchExamples()]);
        if (!active) return;
        setDemoInfo(info);
        setSamples(examples);

        // Arriving from the gallery with ?sample=<id> preselects that document
        // and its schema, so the visitor lands ready to hit Extract.
        const preselected = initialSampleId
          ? examples.find((example) => example.id === initialSampleId)
          : undefined;

        if (preselected) {
          setSelection({
            kind: "sample",
            id: preselected.id,
            title: preselected.title,
          });
          setSchemaText(JSON.stringify(preselected.schema, null, 2));
          setSchemaSource("sample");
        }
        // Otherwise stay in auto mode, so any document can be dropped straight in.
      } catch (error) {
        if (!active) return;
        setMetaError(
          error instanceof Error
            ? `Could not reach the API: ${error.message}`
            : "Could not reach the API.",
        );
      }
    })();
    return () => {
      active = false;
    };
  }, [initialSampleId]);

  // Abort an in-flight extraction if the component unmounts.
  useEffect(() => () => abortRef.current?.abort(), []);

  const sampleButtons = useMemo(() => {
    const byId = new Map(samples.map((s) => [s.id, s]));
    return SAMPLE_ORDER.map((id) => byId.get(id)).filter(
      (s): s is GalleryExample => s !== undefined,
    );
  }, [samples]);

  const schemaState = useParsedSchema(schemaText);
  const isAuto = schemaState.valid && Object.keys(schemaState.value).length === 0;

  const switchToAuto = useCallback(() => {
    setSchemaText(AUTO_SCHEMA_TEXT);
    setSchemaSource("auto");
  }, []);

  const editSchema = useCallback((text: string) => {
    setSchemaText(text);
    setSchemaSource("custom");
  }, []);
  const maxBytes = demoInfo?.limits.max_upload_bytes ?? 5 * 1024 * 1024;

  const canRun =
    selection.kind !== "none" && schemaState.valid && !running && demoInfo !== null;

  const handleFile = useCallback(
    (file: File) => {
      setResult(null);
      if (file.size > maxBytes) {
        setRunError(
          `That file is ${formatBytes(file.size)}. The demo accepts up to ${formatBytes(maxBytes)}.`,
        );
        setSelection({ kind: "none" });
        return;
      }
      setRunError(null);
      setSelection({ kind: "upload", file });
      // A visitor's own document is unknown, so a sample's schema would not fit
      // it: extract in auto mode. A schema the visitor typed is kept.
      if (schemaSource !== "custom") switchToAuto();
    },
    [maxBytes, schemaSource, switchToAuto],
  );

  const handleSample = useCallback((example: GalleryExample) => {
    setRunError(null);
    setResult(null);
    setSelection({ kind: "sample", id: example.id, title: example.title });
    // Requirement 5.5: picking a sample loads the schema that matches it.
    setSchemaText(JSON.stringify(example.schema, null, 2));
    setSchemaSource("sample");
  }, []);

  const run = useCallback(async () => {
    if (!schemaState.valid || selection.kind === "none") return;

    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setRunning(true);
    setRunError(null);
    setResult(null);

    try {
      const file =
        selection.kind === "upload"
          ? selection.file
          : await fetchSampleFile(selection.id);

      const extraction = await extractDemo({
        file,
        schema: schemaState.value,
        signal: controller.signal,
      });
      setResult(extraction);
    } catch (error) {
      if (controller.signal.aborted) return;
      setRunError(describeError(error));
    } finally {
      if (!controller.signal.aborted) setRunning(false);
    }
  }, [schemaState, selection]);

  return (
    <div className="mx-auto flex max-w-[1500px] flex-col gap-4 px-4 py-6">
      <Header demoInfo={demoInfo} />

      {metaError ? (
        <p
          role="alert"
          className="rounded-md border border-bad/40 bg-bad/10 px-4 py-3 text-sm text-bad"
        >
          {metaError} Is the API running?
        </p>
      ) : null}

      <div className="grid grid-cols-1 gap-4 lg:h-[calc(100vh-15rem)] lg:min-h-[560px] lg:grid-cols-3">
        <DocumentPanel
          selection={selection}
          samples={sampleButtons}
          maxBytes={maxBytes}
          disabled={running}
          onFile={handleFile}
          onSample={handleSample}
          onClear={() => {
            setSelection({ kind: "none" });
            setRunError(null);
          }}
        />

        <Panel
          step="02"
          title="Schema"
          actions={
            <div className="flex items-center gap-2">
              <span
                className={cx(
                  "font-mono text-[11px]",
                  !schemaState.valid ? "text-bad" : isAuto ? "text-accent" : "text-ink-faint",
                )}
              >
                {!schemaState.valid ? "invalid JSON" : isAuto ? "auto mode" : "valid JSON"}
              </span>
              {!isAuto ? (
                <button
                  type="button"
                  onClick={switchToAuto}
                  disabled={running}
                  title="Clear the schema and let the model choose the fields"
                  className="rounded border border-border px-1.5 py-0.5 font-mono text-[11px] text-ink-muted hover:text-ink disabled:opacity-50"
                >
                  Auto
                </button>
              ) : null}
            </div>
          }
        >
          <div className="min-h-[240px] flex-1 overflow-hidden">
            <SchemaEditor value={schemaText} onChange={editSchema} disabled={running} />
          </div>
          {isAuto ? (
            <PanelMessage>
              Auto mode: the model reads the document, works out what it is, and returns every field
              it can find as JSON it structures itself. Add fields here to get exactly the keys you
              want.
            </PanelMessage>
          ) : schemaState.valid ? (
            <PanelMessage>
              Field names become the keys in your response. Press <strong>Auto</strong> to let the
              model choose the structure.
            </PanelMessage>
          ) : (
            <PanelMessage tone="error">{schemaState.error}</PanelMessage>
          )}
          <div className="border-t border-border p-3">
            <Button onClick={run} disabled={!canRun} className="w-full">
              {running ? "Extracting…" : "Extract JSON"}
            </Button>
            {!canRun && !running ? (
              <p className="mt-2 text-center text-[11px] text-ink-faint">
                {selection.kind === "none"
                  ? "Choose a document to continue"
                  : !schemaState.valid
                    ? "Fix the schema to continue"
                    : "Connecting to the API…"}
              </p>
            ) : null}
          </div>
        </Panel>

        <OutputPanel running={running} result={result} error={runError} />
      </div>
    </div>
  );
}

function Header({ demoInfo }: { demoInfo: DemoInfo | null }) {
  return (
    <div className="flex flex-col gap-1">
      <h1 className="text-2xl font-semibold tracking-tight">Developer playground</h1>
      <p className="text-sm text-ink-muted">
        Upload a document or pick a sample, describe the JSON you want, and run it. No signup, no
        API key.
        {demoInfo ? (
          <span className="text-ink-faint">
            {" "}
            Up to {formatBytes(demoInfo.limits.max_upload_bytes)} and{" "}
            {demoInfo.limits.max_pdf_pages} pages per request.
          </span>
        ) : null}
      </p>
    </div>
  );
}

function DocumentPanel({
  selection,
  samples,
  maxBytes,
  disabled,
  onFile,
  onSample,
  onClear,
}: {
  selection: Selection;
  samples: GalleryExample[];
  maxBytes: number;
  disabled: boolean;
  onFile: (file: File) => void;
  onSample: (example: GalleryExample) => void;
  onClear: () => void;
}) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);

  return (
    <Panel
      step="01"
      title="Document"
      actions={
        selection.kind !== "none" ? (
          <IconButton label="Clear selection" onClick={onClear} disabled={disabled}>
            Clear
          </IconButton>
        ) : null
      }
    >
      <div className="scrollbar-slim flex-1 overflow-auto p-4">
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
            if (file) onFile(file);
          }}
          className={cx(
            "rounded-lg border border-dashed p-6 text-center transition-colors",
            dragging ? "border-accent bg-accent-soft" : "border-border-strong",
          )}
        >
          <p className="text-sm font-medium">Drop a PDF or image here</p>
          <p className="mt-1 text-xs text-ink-faint">
            PDF, JPEG, PNG, or WebP up to {formatBytes(maxBytes)}
          </p>
          <Button
            variant="secondary"
            className="mt-4"
            disabled={disabled}
            onClick={() => inputRef.current?.click()}
          >
            Choose file
          </Button>
          <input
            ref={inputRef}
            type="file"
            accept="application/pdf,image/jpeg,image/png,image/webp"
            className="sr-only"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) onFile(file);
              // Reset so picking the same file twice still fires a change.
              e.target.value = "";
            }}
          />
        </div>

        <div className="my-5 flex items-center gap-3 text-xs text-ink-faint">
          <span className="h-px flex-1 bg-border" />
          OR
          <span className="h-px flex-1 bg-border" />
        </div>

        <p className="mb-2.5 font-mono text-[11px] tracking-widest text-ink-faint uppercase">
          Use a sample
        </p>
        {samples.length === 0 ? (
          <p className="text-xs text-ink-faint">Loading samples…</p>
        ) : (
          <ul className="grid grid-cols-2 gap-2">
            {samples.map((sample) => {
              const active = selection.kind === "sample" && selection.id === sample.id;
              return (
                <li key={sample.id}>
                  <button
                    type="button"
                    disabled={disabled}
                    onClick={() => onSample(sample)}
                    aria-pressed={active}
                    className={cx(
                      "w-full rounded-md border px-3 py-2.5 text-left text-xs transition-colors disabled:opacity-50",
                      active
                        ? "border-accent bg-accent-soft text-ink"
                        : "border-border bg-surface-2 text-ink-muted hover:border-border-strong hover:text-ink",
                    )}
                  >
                    {sample.title}
                  </button>
                </li>
              );
            })}
          </ul>
        )}

        <SelectionSummary selection={selection} />
      </div>
    </Panel>
  );
}

function SelectionSummary({ selection }: { selection: Selection }) {
  if (selection.kind === "none") return null;
  const label =
    selection.kind === "upload"
      ? `${selection.file.name} (${formatBytes(selection.file.size)})`
      : `${selection.title} sample`;

  return (
    <p className="mt-5 flex items-start gap-2 rounded-md border border-accent/30 bg-accent-soft px-3 py-2.5 text-xs">
      <span aria-hidden="true" className="mt-0.5 text-accent">
        ✓
      </span>
      <span className="min-w-0 break-words text-ink">{label}</span>
    </p>
  );
}

function OutputPanel({
  running,
  result,
  error,
}: {
  running: boolean;
  result: ExtractionResult | null;
  error: string | null;
}) {
  const [copied, setCopied] = useState(false);

  const json = result ? JSON.stringify(result.data, null, 2) : "";

  const copy = useCallback(async () => {
    try {
      await navigator.clipboard.writeText(json);
      setCopied(true);
      setTimeout(() => setCopied(false), 1600);
    } catch {
      // Clipboard is unavailable outside a secure context; the download still works.
    }
  }, [json]);

  const download = useCallback(() => {
    const blob = new Blob([json], { type: "application/json" });
    const href = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = href;
    link.download = "extraction.json";
    link.click();
    URL.revokeObjectURL(href);
  }, [json]);

  return (
    <Panel
      step="03"
      title="Output"
      actions={
        result ? (
          <>
            <IconButton label="Copy JSON to clipboard" onClick={copy}>
              {copied ? "Copied" : "Copy"}
            </IconButton>
            <IconButton label="Download JSON file" onClick={download}>
              Download
            </IconButton>
          </>
        ) : null
      }
    >
      <div className="scrollbar-slim min-h-[240px] flex-1 overflow-auto">
        {running ? (
          <Working />
        ) : error ? (
          <div role="alert" className="p-4">
            <p className="text-sm font-medium text-bad">Extraction failed</p>
            <p className="mt-2 text-xs leading-relaxed text-ink-muted">{error}</p>
          </div>
        ) : result ? (
          <JsonBlock value={json} label="Extracted JSON" className="min-h-full rounded-none" />
        ) : (
          <p className="p-4 text-xs text-ink-faint">
            Your structured JSON will appear here.
          </p>
        )}
      </div>

      {result ? <ResultMeta result={result} /> : null}
    </Panel>
  );
}

function Working() {
  return (
    <div className="flex h-full flex-col items-center justify-center gap-3 p-8" role="status">
      <div className="flex gap-1.5" aria-hidden="true">
        {[0, 1, 2].map((i) => (
          <span
            key={i}
            className="h-2 w-2 animate-bounce rounded-full bg-accent"
            style={{ animationDelay: `${i * 130}ms` }}
          />
        ))}
      </div>
      <p className="text-sm text-ink-muted">Reading the document…</p>
      <p className="text-xs text-ink-faint">Usually 5 to 20 seconds.</p>
    </div>
  );
}

function ResultMeta({ result }: { result: ExtractionResult }) {
  return (
    <div className="shrink-0 border-t border-border">
      {result.notices?.length ? (
        <ul role="alert" className="space-y-1 border-b border-border bg-warn-soft px-4 py-2.5">
          {result.notices.map((notice) => (
            <li key={notice.code} className="text-xs text-warn">
              <code className="font-semibold">{notice.code}</code>: {notice.message}
            </li>
          ))}
        </ul>
      ) : null}
      {result.warnings.length > 0 ? (
        <details className="border-b border-border px-4 py-2.5">
          <summary className="cursor-pointer text-xs text-warn">
            {result.warnings.length} field
            {result.warnings.length === 1 ? "" : "s"} did not match the declared type
          </summary>
          <ul className="mt-2 space-y-1.5">
            {result.warnings.map((warning, i) => (
              <li key={`${warning.field}-${i}`} className="text-xs text-ink-muted">
                <code className="text-ink">{warning.field || "(root)"}</code> expected{" "}
                {warning.expected}. {warning.message}
              </li>
            ))}
          </ul>
        </details>
      ) : null}
      <dl className="flex flex-wrap gap-x-5 gap-y-1 px-4 py-2.5 font-mono text-[11px] text-ink-faint">
        <div className="flex gap-1.5">
          <dt>time</dt>
          <dd className="text-ink-muted">{result.processing_time}s</dd>
        </div>
        <div className="flex gap-1.5">
          <dt>tokens</dt>
          <dd className="text-ink-muted">{result.usage.total_tokens}</dd>
        </div>
        <div className="flex gap-1.5">
          <dt>source</dt>
          <dd className="text-ink-muted">{result.source_type}</dd>
        </div>
      </dl>
    </div>
  );
}

/** Parse the editor contents, exposing either the schema or a readable error. */
function useParsedSchema(text: string) {
  return useMemo(() => {
    const trimmed = text.trim();
    if (!trimmed) {
      return { valid: false as const, error: "The schema is empty. Use {} for auto mode." };
    }
    try {
      const parsed = JSON.parse(trimmed);
      if (parsed === null || typeof parsed !== "object" || Array.isArray(parsed)) {
        return {
          valid: false as const,
          error: "The schema must be a JSON object mapping field names to definitions.",
        };
      }
      return { valid: true as const, value: parsed as Record<string, never> };
    } catch (error) {
      return {
        valid: false as const,
        error: error instanceof Error ? error.message : "That is not valid JSON.",
      };
    }
  }, [text]);
}

function describeError(error: unknown): string {
  if (error instanceof ApiError) {
    switch (error.status) {
      case 413:
        return `${error.message} Try a smaller file or a narrower page range.`;
      case 429:
        return `${error.message}`;
      case 504:
        return `${error.message} Very dense or many-page documents can exceed the demo timeout.`;
      case 502:
        return `${error.message}`;
      default:
        return error.message;
    }
  }
  if (error instanceof TypeError) {
    return "Could not reach the API. Check that the backend is running and reachable.";
  }
  return error instanceof Error ? error.message : "Something went wrong.";
}
