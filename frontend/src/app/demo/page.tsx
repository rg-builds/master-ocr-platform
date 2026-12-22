import type { Metadata } from "next";

import CaDemo from "@/components/demo/ca-demo";

export const metadata: Metadata = {
  title: "Try a bill",
  description:
    "Upload a photo or PDF of any bill, handwritten or printed, and see it as clean data with GST checks, ready for Excel. No signup.",
};

export default async function DemoPage({ searchParams }: PageProps<"/demo">) {
  const params = await searchParams;
  const raw = params?.bill;
  return <CaDemo initialBillId={typeof raw === "string" ? raw : undefined} />;
}
