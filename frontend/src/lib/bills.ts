/**
 * The real-bill gallery. Every bill is a real document its author published
 * under an open licence (credited per bill); the result is what the engine
 * returned for it, saved so the gallery loads instantly and costs nothing.
 * Rebuild the catalogue by re-running the bills through /extract with BILL_SCHEMA.
 */
import catalogue from "@/data/bills.json";
import type { BillData } from "@/lib/bill";

export type BillTag = "india" | "handwritten" | "gst" | "thermal" | "regional" | "utility" | "photo" | "printed" | "old";

export type GalleryBill = {
  id: string;
  title: string;
  blurb: string;
  place: string;
  era: string;
  tags: BillTag[];
  image: string;
  thumb: string;
  width: number;
  height: number;
  thumbWidth: number;
  thumbHeight: number;
  credit: { author: string; license: string; licenseUrl: string; sourceUrl: string };
  result: { data: BillData; processingTime: number; totalTokens: number };
  /** Set when a person checked the result against the bill and found a misread. */
  review?: BillReview;
};

export type BillReview = {
  summary: string;
  corrections: { label: string; read: string; actual: string }[];
};

export const BILLS = catalogue as GalleryBill[];

export const BILL_FILTERS: { id: BillTag | "all"; label: string }[] = [
  { id: "all", label: "All bills" },
  { id: "india", label: "From India" },
  { id: "handwritten", label: "Handwritten" },
  { id: "gst", label: "With GST" },
  { id: "thermal", label: "Thermal receipts" },
  { id: "regional", label: "Other languages" },
  { id: "photo", label: "Phone photos" },
  { id: "old", label: "Old & faded" },
];

export function getBill(id: string | undefined | null): GalleryBill | undefined {
  return id ? BILLS.find((bill) => bill.id === id) : undefined;
}

/** The three bills the homepage leads with. */
export const FEATURED_IDS = [
  "invoice-with-handwritten-receipt-puducherry",
  "electricity-bill-kannada-bengaluru",
  "handwritten-grocer-bill-1970",
];

export const HERO_BILL_ID = "restaurant-gst-invoice-navi-mumbai";
