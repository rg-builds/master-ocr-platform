"use client";

import Editor from "@monaco-editor/react";

/**
 * Monaco wrapper for the schema panel.
 *
 * Kept in its own module so the demo page can lazy-load it: Monaco is a large
 * bundle and there is no reason to ship it with the landing page.
 */
export default function SchemaEditor({
  value,
  onChange,
  disabled,
}: {
  value: string;
  onChange: (next: string) => void;
  disabled?: boolean;
}) {
  return (
    <Editor
      value={value}
      onChange={(next) => onChange(next ?? "")}
      language="json"
      theme="vs-dark"
      loading={<EditorSkeleton />}
      options={{
        readOnly: disabled,
        minimap: { enabled: false },
        fontSize: 12.5,
        fontFamily: "var(--font-geist-mono), ui-monospace, monospace",
        lineNumbers: "on",
        scrollBeyondLastLine: false,
        automaticLayout: true,
        tabSize: 2,
        renderLineHighlight: "none",
        overviewRulerLanes: 0,
        scrollbar: { verticalScrollbarSize: 9, horizontalScrollbarSize: 9 },
        padding: { top: 12, bottom: 12 },
        bracketPairColorization: { enabled: true },
        // The panel reports JSON errors itself, so Monaco's squiggles would be
        // duplicate noise in a small editor.
        renderValidationDecorations: "off",
      }}
    />
  );
}

function EditorSkeleton() {
  return (
    <div className="p-4 font-mono text-xs text-ink-faint" role="status">
      Loading editor…
    </div>
  );
}
