import type { Metadata } from "next";

import DemoWorkspace from "@/components/demo/demo-workspace";

export const metadata: Metadata = {
  title: "Live demo",
  description:
    "Upload a PDF or image, define the JSON schema you want, and get structured data back. No signup required.",
};

export default async function DemoPage({ searchParams }: PageProps<"/demo">) {
  // The gallery links here with ?sample=<id> to preload a document and schema.
  const params = await searchParams;
  const raw = params?.sample;
  const sample = typeof raw === "string" ? raw : undefined;

  return <DemoWorkspace initialSampleId={sample} />;
}
