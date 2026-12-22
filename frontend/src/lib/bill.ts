/**
 * The bill shape CA mode asks the engine for, plus the checks and the sheet
 * export built on top of it. The checks are plain arithmetic and format rules,
 * so they are instant, free, and identical on every run.
 */
import type { OutputSchema } from "@/lib/api";

export const BILL_SCHEMA: OutputSchema = {
  document_type: {
    type: "enum",
    values: [
      "tax_invoice",
      "bill_of_supply",
      "cash_memo",
      "receipt",
      "estimate",
      "utility_bill",
      "credit_note",
      "other",
    ],
    description: "What kind of bill this is",
  },
  handwritten: {
    type: "boolean",
    description: "True if the key details (items, amounts) are handwritten",
  },
  language: {
    type: "string",
    description: "Main language(s) printed or written on the bill, e.g. English, Hindi, Kannada",
  },
  supplier: {
    type: "object",
    description: "Who issued the bill",
    properties: {
      name: { type: "string", description: "Business name" },
      address: { type: "string", description: "Address as written" },
      gstin: { type: "string", description: "Supplier GSTIN if printed, else null" },
      phone: { type: "string", description: "Phone number if printed" },
    },
  },
  buyer_name: { type: "string", description: "Customer or bill-to name, if present" },
  bill_number: { type: "string", description: "Bill, invoice or receipt number" },
  bill_date: { type: "date", description: "Date of the bill" },
  currency: { type: "string", description: "Currency code, e.g. INR" },
  line_items: {
    type: "array",
    description: "Each line item",
    items: {
      type: "object",
      properties: {
        description: { type: "string", description: "Item or service" },
        hsn_sac: { type: "string", description: "HSN or SAC code if shown" },
        quantity: { type: "number", description: "Quantity" },
        rate: { type: "number", description: "Rate per unit" },
        amount: { type: "number", description: "Line amount" },
      },
    },
  },
  taxable_value: { type: "number", description: "Total before tax" },
  cgst: { type: "number", description: "CGST amount" },
  sgst: { type: "number", description: "SGST amount" },
  igst: { type: "number", description: "IGST amount" },
  other_charges: {
    type: "number",
    description: "Service charge, round-off or other charges",
  },
  total_amount: { type: "number", description: "Grand total payable" },
  amount_in_words: { type: "string", description: "Total in words if written" },
  payment_mode: { type: "string", description: "Cash, UPI, card etc. if shown" },
  notes: {
    type: "string",
    description:
      "Anything else worth noting for the accountant (stamps, corrections, unclear parts)",
  },
};

export type LineItem = {
  description?: string | null;
  hsn_sac?: string | null;
  quantity?: number | null;
  rate?: number | null;
  amount?: number | null;
};

export type BillData = {
  document_type?: string | null;
  handwritten?: boolean | null;
  language?: string | null;
  supplier?: {
    name?: string | null;
    address?: string | null;
    gstin?: string | null;
    phone?: string | null;
  } | null;
  buyer_name?: string | null;
  bill_number?: string | null;
  bill_date?: string | null;
  currency?: string | null;
  line_items?: LineItem[] | null;
  taxable_value?: number | null;
  cgst?: number | null;
  sgst?: number | null;
  igst?: number | null;
  other_charges?: number | null;
  total_amount?: number | null;
  amount_in_words?: string | null;
  payment_mode?: string | null;
  notes?: string | null;
};

export const DOCUMENT_TYPE_LABELS: Record<string, string> = {
  tax_invoice: "Tax invoice",
  bill_of_supply: "Bill of supply",
  cash_memo: "Cash memo",
  receipt: "Receipt",
  estimate: "Estimate",
  utility_bill: "Utility bill",
  credit_note: "Credit note",
  other: "Other document",
};

/** GST state codes, from the first two digits of a GSTIN. */
const STATE_CODES: Record<string, string> = {
  "01": "Jammu & Kashmir", "02": "Himachal Pradesh", "03": "Punjab", "04": "Chandigarh",
  "05": "Uttarakhand", "06": "Haryana", "07": "Delhi", "08": "Rajasthan",
  "09": "Uttar Pradesh", "10": "Bihar", "11": "Sikkim", "12": "Arunachal Pradesh",
  "13": "Nagaland", "14": "Manipur", "15": "Mizoram", "16": "Tripura",
  "17": "Meghalaya", "18": "Assam", "19": "West Bengal", "20": "Jharkhand",
  "21": "Odisha", "22": "Chhattisgarh", "23": "Madhya Pradesh", "24": "Gujarat",
  "26": "Dadra & Nagar Haveli and Daman & Diu", "27": "Maharashtra", "29": "Karnataka",
  "30": "Goa", "31": "Lakshadweep", "32": "Kerala", "33": "Tamil Nadu",
  "34": "Puducherry", "35": "Andaman & Nicobar", "36": "Telangana",
  "37": "Andhra Pradesh", "38": "Ladakh", "97": "Other Territory",
};

const GSTIN_PATTERN = /^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$/;
const GSTIN_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ";

/** GSTIN check digit (the 15th character), per the published mod-36 scheme. */
export function gstinChecksumValid(gstin: string): boolean {
  let sum = 0;
  for (let i = 0; i < 14; i++) {
    const value = GSTIN_CHARS.indexOf(gstin[i]);
    if (value < 0) return false;
    const product = value * (i % 2 === 0 ? 1 : 2);
    sum += Math.floor(product / 36) + (product % 36);
  }
  const check = (36 - (sum % 36)) % 36;
  return GSTIN_CHARS[check] === gstin[14];
}

export type CheckStatus = "ok" | "warn" | "info";
export type BillCheck = { id: string; status: CheckStatus; label: string; detail: string };

const num = (value: unknown): number | null =>
  typeof value === "number" && Number.isFinite(value) ? value : null;

export function formatMoney(value: number | null | undefined, currency = "INR"): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return "—";
  const symbol = currency === "INR" ? "₹" : "";
  const formatted = value.toLocaleString("en-IN", {
    minimumFractionDigits: Number.isInteger(value) ? 0 : 2,
    maximumFractionDigits: 2,
  });
  return symbol ? `${symbol}${formatted}` : `${formatted} ${currency}`;
}

/** Arithmetic and format checks an accountant would do by eye. */
export function checkBill(bill: BillData): BillCheck[] {
  const checks: BillCheck[] = [];
  const close = (a: number, b: number, tolerance: number) => Math.abs(a - b) <= tolerance;
  const currency = bill.currency ?? "INR";
  // GST rules only make sense for Indian bills; a bill with no currency is assumed Indian.
  const indian = currency === "INR";
  if (!indian) {
    checks.push({
      id: "foreign",
      status: "info",
      label: `Foreign bill (${currency})`,
      detail: "Indian GST checks don't apply to this one.",
    });
  }

  // GSTIN
  const rawGstin = bill.supplier?.gstin?.replace(/\s/g, "").toUpperCase() ?? "";
  if (!indian) {
    // skip GSTIN rules
  } else if (rawGstin) {
    const formatOk = GSTIN_PATTERN.test(rawGstin);
    const checksumOk = formatOk && gstinChecksumValid(rawGstin);
    const state = STATE_CODES[rawGstin.slice(0, 2)];
    checks.push(
      checksumOk
        ? {
            id: "gstin",
            status: "ok",
            label: "GSTIN format and check digit valid",
            detail: state ? `Registered in ${state}.` : "State code not recognised.",
          }
        : {
            id: "gstin",
            status: "warn",
            label: formatOk ? "GSTIN check digit doesn't match" : "GSTIN doesn't look valid",
            detail: `Read as ${rawGstin}. Compare with the bill before claiming input tax credit.`,
          },
    );
  } else if (bill.document_type === "tax_invoice") {
    checks.push({
      id: "gstin",
      status: "warn",
      label: "No GSTIN found on a tax invoice",
      detail: "Look for the supplier's GSTIN before claiming input tax credit.",
    });
  } else {
    checks.push({
      id: "gstin",
      status: "info",
      label: "No GSTIN on this bill",
      detail: "Likely an unregistered supplier or a non-GST receipt.",
    });
  }

  // Bill number and date
  if (!bill.bill_number) {
    checks.push({
      id: "number",
      status: "warn",
      label: "No bill number",
      detail: "You'll usually need one for the voucher reference.",
    });
  }
  if (!bill.bill_date) {
    checks.push({ id: "date", status: "warn", label: "No date found", detail: "Add it before posting." });
  } else if (new Date(bill.bill_date).getTime() > Date.now() + 86_400_000) {
    checks.push({
      id: "date",
      status: "warn",
      label: "Date is in the future",
      detail: `Read as ${bill.bill_date}. Check the day and month weren't swapped.`,
    });
  }

  // Line items add up
  const items = bill.line_items ?? [];
  const amounts = items.map((item) => num(item.amount)).filter((v): v is number => v !== null);
  const itemsTotal = amounts.reduce((sum, v) => sum + v, 0);
  const taxable = num(bill.taxable_value);
  const cgst = num(bill.cgst) ?? 0;
  const sgst = num(bill.sgst) ?? 0;
  const igst = num(bill.igst) ?? 0;
  const other = num(bill.other_charges) ?? 0;
  const total = num(bill.total_amount);
  const tax = cgst + sgst + igst;

  // Utility bills list subsidies, true-ups and arrears that don't simply add up.
  if (amounts.length > 0 && bill.document_type !== "utility_bill") {
    const target = taxable ?? (tax === 0 ? total : null);
    if (target !== null) {
      checks.push(
        close(itemsTotal, target, 1)
          ? {
              id: "items",
              status: "ok",
              label: `${amounts.length} line item${amounts.length === 1 ? "" : "s"} add up`,
              detail: `Items total ${formatMoney(itemsTotal, currency)}.`,
            }
          : {
              id: "items",
              status: "warn",
              label: "Line items don't add up",
              detail: `Items total ${formatMoney(itemsTotal, currency)}, bill says ${formatMoney(target, currency)}. Check for a missed or misread line.`,
            },
      );
    }
  }

  // CGST should equal SGST on an intra-state bill.
  if (indian && (cgst > 0 || sgst > 0)) {
    checks.push(
      close(cgst, sgst, 0.02)
        ? { id: "split", status: "ok", label: "CGST equals SGST", detail: `${formatMoney(cgst)} each.` }
        : {
            id: "split",
            status: "warn",
            label: "CGST and SGST differ",
            detail: `CGST ${formatMoney(cgst)}, SGST ${formatMoney(sgst)}. They should normally match.`,
          },
    );
  }
  if (indian && igst > 0 && (cgst > 0 || sgst > 0)) {
    checks.push({
      id: "igst",
      status: "warn",
      label: "Both IGST and CGST/SGST charged",
      detail: "A bill is usually either inter-state (IGST) or intra-state (CGST + SGST).",
    });
  }

  // Grand total
  if (total !== null && taxable !== null) {
    const expected = taxable + tax + other;
    checks.push(
      close(expected, total, 1)
        ? {
            id: "total",
            status: "ok",
            label: "Tax maths matches the total",
            detail: `${formatMoney(taxable)} + tax ${formatMoney(tax)}${other ? ` + other ${formatMoney(other)}` : ""} = ${formatMoney(total)}.`,
          }
        : {
            id: "total",
            status: "warn",
            label: "Totals don't reconcile",
            detail: `Taxable + tax + other = ${formatMoney(expected)}, bill total ${formatMoney(total)}.`,
          },
    );
  } else if (total === null) {
    checks.push({ id: "total", status: "warn", label: "No total found", detail: "Check the amount payable." });
  }

  if (bill.handwritten) {
    checks.push({
      id: "handwritten",
      status: "info",
      label: "Handwritten bill",
      detail: "Give the amounts a quick look against the photo.",
    });
  }

  return checks;
}

/** One row per line item, with the bill-level fields repeated, as CSV for Excel. */
export function billToCsv(bill: BillData): string {
  const header = [
    "Bill date",
    "Bill number",
    "Document type",
    "Supplier",
    "Supplier GSTIN",
    "Buyer",
    "Item",
    "HSN/SAC",
    "Quantity",
    "Rate",
    "Amount",
    "Taxable value",
    "CGST",
    "SGST",
    "IGST",
    "Other charges",
    "Bill total",
    "Payment mode",
  ];
  const base = [
    bill.bill_date,
    bill.bill_number,
    bill.document_type ? (DOCUMENT_TYPE_LABELS[bill.document_type] ?? bill.document_type) : "",
    bill.supplier?.name,
    bill.supplier?.gstin,
    bill.buyer_name,
  ];
  const tail = [
    bill.taxable_value,
    bill.cgst,
    bill.sgst,
    bill.igst,
    bill.other_charges,
    bill.total_amount,
    bill.payment_mode,
  ];
  const items: LineItem[] = bill.line_items?.length ? bill.line_items : [{}];
  const rows = items.map((item) => [
    ...base,
    item.description,
    item.hsn_sac,
    item.quantity,
    item.rate,
    item.amount,
    ...tail,
  ]);
  const cell = (value: unknown) => {
    const text = value === null || value === undefined ? "" : String(value);
    // Quote everything that needs it, and neutralise spreadsheet formulas.
    const safe = /^[=+\-@]/.test(text) && !/^-?\d/.test(text) ? `'${text}` : text;
    return /[",\n]/.test(safe) ? `"${safe.replace(/"/g, '""')}"` : safe;
  };
  // A byte-order mark makes Excel open Hindi and other scripts correctly.
  return "\uFEFF" + [header, ...rows].map((row) => row.map(cell).join(",")).join("\r\n");
}

export function downloadText(filename: string, text: string, type: string): void {
  const blob = new Blob([text], { type });
  const href = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = href;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(href), 1000);
}
