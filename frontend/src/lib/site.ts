/**
 * Site-wide settings and copy for the CA-focused site.
 *
 * Contact details come from build-time environment variables so no personal
 * number is hard-coded in the repo. When a value is missing, the UI simply
 * hides that contact option.
 */

/** WhatsApp number in international format without "+", e.g. 919876543210. */
export const WHATSAPP_NUMBER = (process.env.NEXT_PUBLIC_WHATSAPP_NUMBER ?? "").replace(/\D/g, "");

export function whatsappLink(message: string): string | null {
  if (!WHATSAPP_NUMBER) return null;
  return `https://wa.me/${WHATSAPP_NUMBER}?text=${encodeURIComponent(message)}`;
}

/** Phone number in international format without "+", e.g. 919876543210. */
export const CONTACT_PHONE = (process.env.NEXT_PUBLIC_CONTACT_PHONE ?? "").replace(/\D/g, "");
export const CONTACT_EMAIL = (process.env.NEXT_PUBLIC_CONTACT_EMAIL ?? "").trim();

/** "919876543210" -> "+91 98765 43210"; other formats are shown as "+<digits>". */
export function formatPhone(digits: string): string {
  const india = /^91(\d{5})(\d{5})$/.exec(digits);
  return india ? `+91 ${india[1]} ${india[2]}` : `+${digits}`;
}

export const FOUNDER = {
  name: "Rishi Gandhi",
  initials: "RG",
  credentials: "IIT Delhi graduate · AI engineer",
  bio: [
    "I build AI systems that read documents in production, from KYC papers and ID cards to invoices. " +
      "Accountimate brings that to CA firms, so your team checks entries instead of typing them.",
    "During the pilot you deal with me directly. Send your hardest bills, tell me what's wrong, and I'll fix it.",
  ],
} as const;

export const WHATSAPP_HELLO =
  "Hi, I'm a CA and I saw Accountimate. I'd like to try it on my clients' bills.";

export const HEADLINE = "Every bill your clients send, entered in seconds.";

export const SUBHEAD =
  "Handwritten bills, printed GST invoices, faded receipts, regional-language bills and WhatsApp photos. " +
  "Accountimate reads them, checks the GST maths, and gives your team a clean sheet to review and import.";

export const SITE_DESCRIPTION =
  "Accountimate helps CA firms turn any client bill, handwritten or printed, into a clean, checked entry " +
  "ready for TallyPrime or Excel. Free pilot for CA firms.";

export const BILL_TYPES = [
  "Handwritten bills",
  "GST tax invoices",
  "Thermal receipts",
  "Cash memos",
  "Utility bills",
  "Regional languages",
  "Phone photos",
  "Scanned PDFs",
] as const;

export const HOW_IT_WORKS = [
  {
    step: "1",
    title: "Collect",
    body: "Upload bills in bulk, or have clients send photos. Handwritten, printed, crumpled or scanned, one bill or a whole month.",
  },
  {
    step: "2",
    title: "Check",
    body: "Every bill comes back as a table: supplier, GSTIN, items, tax split and total, with automatic checks on GSTIN format and the tax maths.",
  },
  {
    step: "3",
    title: "Export",
    body: "Your team reviews what's flagged and downloads a sheet ready for Excel or TallyPrime import. Typing becomes checking.",
  },
] as const;

export const FAQ = [
  {
    q: "Which bills can it read?",
    a: "Printed and handwritten bills, GST tax invoices, cash memos, thermal receipts, utility bills and scanned PDFs, including phone photos. Bills in Hindi and other Indian languages are read too, and the fields come back in English.",
  },
  {
    q: "How accurate is it?",
    a: "Every bill in our gallery shows exactly what the engine read, so you can judge for yourself. Clear printed bills are usually read completely. On handwriting or faded paper, check the amounts that are flagged; that review takes seconds instead of typing the whole bill.",
  },
  {
    q: "Does it work with Tally?",
    a: "You get a sheet with one row per line item: date, bill number, supplier, GSTIN, HSN, quantity, rate, amount and the tax split. It opens in Excel and can be mapped for TallyPrime import. In the pilot we set the columns up to match how your firm imports.",
  },
  {
    q: "Is my clients' data safe?",
    a: "Bills are processed to read them and are not stored on our servers afterwards. They are not used to train AI models. During the pilot we're happy to sign an NDA with your firm. See the Security page for details.",
  },
  {
    q: "What does it cost?",
    a: "The pilot is free. We're working closely with a small number of CA firms first, to make sure it fits real workflows before we talk about pricing.",
  },
  {
    q: "Do I need to install anything?",
    a: "No. It runs in the browser on a laptop or phone. In the pilot, clients can also send bills by WhatsApp.",
  },
] as const;
