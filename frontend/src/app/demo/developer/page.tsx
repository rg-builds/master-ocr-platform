import type { Metadata } from "next";

import DemoWorkspace from "@/components/demo/demo-workspace";

export const metadata: Metadata = {
  title: "Developer playground",
  description:
    "Upload a PDF or image, define the JSON schema you want, and get structured data back. No signup required.",
};

export default async function DeveloperDemoPage({ searchParams }: PageProps<"/demo/developer">) {
  // The examples gallery links here with ?sample=<id> to preload a document and schema.
  const params = await searchParams;
  const raw = params?.sample;
  return <DemoWorkspace initialSampleId={typeof raw === "string" ? raw : undefined} />;
}
