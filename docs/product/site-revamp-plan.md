# MasterOCR site revamp: product plan for winning CA firms

*Revised 22 Dec 2026: positive positioning only (we never criticise other tools), and examples are real bills found online under open licences, not generated.*

## 1. The one-line version

Turn the site from **"a document-extraction API for developers"** into **"the easiest way for a CA firm to turn any client bill into a clean, checked entry"**. Lead with a large, browsable wall of *real bills* (handwritten, printed, thermal, regional-language, phone photos), each converted into clean, GST-checked data ready for accounting software. Every page pushes towards one action: **"Try your worst bill"**. Then comes a free pilot, with the follow-up on WhatsApp.

## 2. Why change: what the current site says vs what a CA needs

| Today's site says | A CA thinks | The new site should say |
|---|---|---|
| "Schema-driven Document Intelligence API" | "What is a schema? Not for me." | "Bills in, Tally entries out." |
| JSON output, nested objects, enums | "I don't read JSON." | A table of GST lines with ✓ checks, and a **Download for TallyPrime** button |
| A clean printed invoice sample | "My clients' bills don't look like that." | Real bills of every kind (handwritten, crumpled, faded, regional-language, multi-invoice), *what actually lands on their desk* |
| Dark, developer-style theme | "Is this a real company? Is my client's data safe?" | A light, trustworthy, paper-and-ledger feel, with security and confidentiality up front |
| "No signup, no API key" | "OK… what do I do next?" | "Free pilot for CA firms: we process your next month's bills" and a WhatsApp button |

The developer API stays, but moves to a **"For developers"** page.

## 3. Market facts the plan is built on

- **Size of the prize:** about **1,00,138 registered CA firms** (ICAI data as of Oct 2025, [The Finance Story](https://thefinancestory.com/mid-sized-indian-ca-firms-employing-20-percent-audit-workforce)). Of the 98,967 firms counted in March 2025, **68,125 were proprietary firms** ([Careers360 summarising ICAI](https://finance.careers360.com/articles/icai-student-and-member-report-2025)). Most buyers are small firms where the owner decides.
- **When the pain peaks:** GSTR-1 is due on the **11th** and GSTR-3B on the **20th** of each month for monthly filers. Secondary sources say GSTR-2B is generated around the **14th** ([ClearTax calendar](https://cleartax.in/s/gst-calendar), [IndiaFilings](https://www.indiafilings.com/gst-return-filing/due-dates); not checked against the GST portal). Bills pile up in the first 10 days of every month. **Campaigns, WhatsApp nudges and the pilot offer should land between the 1st and the 10th.**
- **Why messy bills persist:** e-invoicing (IRN and QR code) is mandatory only above **₹5 crore** turnover ([Tally](https://tallysolutions.com/gst/e-invoicing-threshold/)). The long tail of small suppliers still issues printed, handwritten or cash-memo bills, and they land on the CA's desk as photos.
- **The market is active:** accounting software vendors and several startups already offer bill reading for CAs *(detail in `reports/Document AI competitor analysis India.md`, internal only)*. That's validation, not a threat to talk about. **Site rule: we never name, compare against or criticise another product.** We win by showing our own results on real bills, our workflow (WhatsApp, bulk, checks, multi-client) and our service.
- **ICAI's own AI portal** lists cloud tools as a privacy concern for CA practices ([ICAI](https://ai.icai.org/usecases_details.php?id=173)). **Confidentiality is a top-3 objection** and must be answered on the homepage, not buried.
- **Interactive demos work:** vendor research says 18% of B2B SaaS sites now have one, and visitors who engage with one convert at about 10%. The median SaaS landing page converts at about 3.8% ([Storylane citing Navattic](https://www.storylane.io/blog/cro-best-practices-demo-pages); [Unbounce](https://unbounce.com/?p=148105)). These are vendor figures, so treat them as direction, not promises. **In India, WhatsApp often beats contact forms** for small-business leads (vendor claims, [MyOperator](https://myoperator.com/blog/why-whatsapp-converts-better-than-b2b-websites-2026)).

## 4. Who we are designing for

| Persona | Role in the sale | What they need to see | Their objection |
|---|---|---|---|
| **CA partner / proprietor** (decision-maker) | Approves the pilot | Time saved during GST season, accuracy on *their* clients' bills, confidentiality | "Is my clients' data safe? Will it fit our Tally workflow?" |
| **Accountant / article assistant** (daily user) | Uploads, checks, imports | Fast review screen, correct GST split, a Tally import that doesn't break | "Will I have to fix everything anyway?" |
| **The CA's client** (shop owner, trader) | Sends the bills | "Just WhatsApp a photo" | Won't install anything |
| **Developer / fintech** (secondary) | API customer | Docs, pricing per page, Swagger | Moves to the "For developers" page |

**Jobs to be done (CA firm):** "During the first 10 days of the month, get every client's purchase bills into Tally correctly, without my staff typing them, so GSTR-3B and ITC are right."

## 5. Positioning and messaging

**Positioning statement:** For CA firms handling hundreds of client bills, MasterOCR turns *any* bill (handwritten, crumpled, faded, regional-language, multi-page) into a checked, ready-to-import entry in seconds, so the team spends its time reviewing instead of typing.

**Tone rule:** confident and positive. Talk about what *we* do and what *the CA* gains. No comparisons, no "other tools fail", no naming of other products.

**Headline options to A/B test:**
1. **"Every bill your clients send, entered in seconds."** *(recommended)*
2. "Handwritten bill in. Clean entry out."
3. "Your clients' messiest bills, read in seconds."
4. "Stop typing bills. Start reviewing them."

**Sub-headline:** "Kachha bills, carbon copies, faded receipts, WhatsApp photos, 20 invoices in one PDF. MasterOCR reads them, checks the GST maths, and gives you a file TallyPrime can import."

**Proof points to show (only real ones, see §13):**
- Accuracy measured on our public sample library, per document type. Show the misses too.
- Seconds per bill, measured live in the demo.
- "Processed in India, never used for AI training, deleted after X days." Only claim this once it's true (§10).

**Words to use:** bill, voucher, purchase entry, ledger, GSTIN, HSN, CGST/SGST/IGST, ITC, GSTR-2B, kachha bill, cash memo, client, month-end, TallyPrime import.
**Words to avoid on CA pages:** schema, JSON, API, LLM, payload, extraction pipeline.

## 6. Site map

```
Home  ─ "Try your worst bill"
├─ Live demo (CA mode by default; developer view behind a toggle)
├─ Bill gallery: "The Messy Bill Museum" (100+ samples, filterable)
├─ Use cases
│   ├─ Handwritten & kachha bills
│   ├─ Purchase bills → TallyPrime
│   ├─ Multi-invoice PDFs & bulk month-end batches
│   ├─ Bank statements → vouchers          (when built)
│   └─ Expense receipts (fuel, travel, restaurant)
├─ Security & confidentiality  (ICAI-focused)
├─ Free pilot for CA firms  (application form + WhatsApp)
├─ For developers  (API, Swagger, examples, per-page pricing later)
└─ About / Contact
```

Navigation: **Demo · Bill gallery · Use cases · Security · For developers**, plus a persistent primary button: **"Start free pilot"**, and a floating **WhatsApp** button on mobile.

## 7. Homepage, section by section

```
┌──────────────────────────────────────────────────────────────────────┐
│ LOGO   Demo  Bill gallery  Use cases  Security  Developers  [Start free pilot] │
├──────────────────────────────────────────────────────────────────────┤
│ HERO                                                                  │
│  "Every bill your clients send, entered in seconds."                  │
│  sub-headline                                                         │
│  [ Try your worst bill → ]   [ See 100+ messy bills ]                 │
│                                                                       │
│  ┌─ animated before/after ──────────────────────────────────────┐    │
│  │ crumpled handwritten  ──scan line──▶  table: party, GSTIN ✓,  │    │
│  │ kachha bill photo                     HSN, taxable, CGST/SGST ✓│    │
│  │                                       [Download for TallyPrime]│    │
│  └───────────────────────────────────────────────────────────────┘    │
│  Small print: bill source + licence credit                            │
├──────────────────────────────────────────────────────────────────────┤
│ STRIP: bill types we handle (icons) ─ Handwritten · Carbon copy ·     │
│  Thermal · Hindi/Gujarati · Multi-invoice PDF · Phone photo · E-invoice│
├──────────────────────────────────────────────────────────────────────┤
│ "HARD BILLS, HANDLED" ─ 3 cards, each a real bill from the gallery:   │
│  Handwritten bill → every line read                                   │
│  Regional-language bill → fields in English                           │
│  Faded thermal receipt → totals and tax read                          │
├──────────────────────────────────────────────────────────────────────┤
│ HOW IT WORKS (3 steps) ─ Collect (upload / WhatsApp / bulk ZIP) →     │
│  Check (review grid with ✓/⚠ per field) → Import (Excel/XML for Tally)│
├──────────────────────────────────────────────────────────────────────┤
│ INTERACTIVE MINI-DEMO ─ pick "Your client's business": Kirana ·       │
│  Pharma distributor · Hardware · Textile · Restaurant · Transport     │
│  → [Shuffle a sample bill] → result appears inline                    │
├──────────────────────────────────────────────────────────────────────┤
│ TIME-SAVED CALCULATOR ─ clients × bills/month × min per bill          │
│  → "Your team spends ~62 hours/month typing bills."                   │
├──────────────────────────────────────────────────────────────────────┤
│ SECURITY & ICAI CONFIDENTIALITY ─ 4 tiles: India processing · Never   │
│  used for AI training · Auto-delete · NDA/DPA on request → [Read more]│
├──────────────────────────────────────────────────────────────────────┤
│ PROOF ─ accuracy table on public sample library (incl. misses);       │
│  later: pilot firm quotes WITH permission                             │
├──────────────────────────────────────────────────────────────────────┤
│ FREE PILOT OFFER ─ "We'll process your next month-end batch free."    │
│  [Apply for pilot] [WhatsApp us]                                      │
├──────────────────────────────────────────────────────────────────────┤
│ FAQ ─ Tally/Busy? accuracy? handwriting? data? cost? languages?       │
├──────────────────────────────────────────────────────────────────────┤
│ FOOTER ─ For developers · Security · Privacy · Contact · "Not         │
│  affiliated with Tally Solutions." ·                                  │
└──────────────────────────────────────────────────────────────────────┘
```

**Design notes per section:**
- **Hero animation:** a real photo of a handwritten bill. A scan line passes over it; fields light up in highlighter yellow and fly into a clean table. It should loop slowly, and respect "reduced motion" settings.
- **"Hard bills, handled":** each card links to the exact bill in the gallery, so a sceptic can run it themselves.
- **Mini-demo:** the shuffle draws from the gallery with cached results (§9), so it's instant and costs nothing per click. It also invites play: "Shuffle again".
- **Calculator:** the default inputs (40 clients, 60 bills each, 2 minutes per bill) should come from pilot conversations, not guesses, and get replaced with real averages once we have them.

## 8. Demo revamp: "CA mode"

The current demo is a three-panel developer tool (document → schema editor → JSON). Keep that as **Developer view**; make **CA view** the default.

```
┌ 1. Choose a bill ───────────┬ 2. What we read ─────────────────────────────────┐
│ [Upload / drag]  [WhatsApp →]│  Supplier: Shree Ganesh Traders   GSTIN 24AB… ✓  │
│ Or pick a sample:           │  Bill no. 1187   Date 03-12-2026                 │
│  Business: [Kirana ▾]       │  ┌──────────────┬─────┬────┬─────────┬────────┐  │
│  Bill type: [Handwritten ▾] │  │ Item         │ HSN │ Qty│ Taxable │ GST    │  │
│  Messiness: ●●●○○           │  │ Toor dal 1kg │1006 │ 25 │ 3,250.00│ 5%     │  │
│  [🎲 Shuffle]               │  └──────────────┴─────┴────┴─────────┴────────┘  │
│                             │  CGST 81.25 + SGST 81.25 = 162.50  ✓ maths ok    │
│ ┌ document preview ───────┐ │  ⚠ Total on bill 3,412 vs computed 3,412.50     │
│ │ (zoomable; hovering a    │ │    (round-off)                                  │
│ │  field highlights where  │ │                                                  │
│ │  it was read on the bill)│ │  [Download for TallyPrime (Excel)] [Copy] [JSON]│
│ └──────────────────────────┘ │  "Was anything wrong? [Flag a field]"           │
└─────────────────────────────┴──────────────────────────────────────────────────┘
```

Key elements:
- **Bill health checks, shown as ✓/⚠ badges:** GSTIN format and checksum, state code matching place of supply, CGST = SGST (or IGST for inter-state), line totals adding up to taxable value, tax maths, round-off, possible duplicate bill number. These are deterministic, cheap, and *visibly* smart. They also stand in for confidence scores in version 1.
- **Field-to-source highlighting:** hover a value and see where it sits on the bill. That builds trust fast. *Needs a technical spike: the model must return rough positions, or we match OCR text afterwards.*
- **"Download for TallyPrime (Excel)":** this is the moment that converts. *Depends on the Tally export from the build plan; until then, show a clearly labelled "Excel (Tally template coming soon)" download.*
- **"Flag a field":** collects corrections. It's the best learning signal from pilots and visitors.
- **Auto mode stays** for unknown documents (already built). In CA view, show `document_type` as a friendly label: "Looks like: Cash memo".
- **Rate-limit message, reworded:** "You've tried 5 bills. Want to run your clients' bills? Start a free pilot" instead of a bare error.

## 9. The example library: real bills, found online, openly licensed

This is the centrepiece. **Messy-bill samples are both the product demo and the marketing content.**

### 9.1 What to show (initial library: 120 samples, about 30 at launch)

| Category | Variants (each a separate sample) | Why CAs care |
|---|---|---|
| **Handwritten kachha bills / estimates** | Bill-book (carbon copy, blue/black ink), loose paper, rubber-stamped, with overwriting/corrections, Hindi numerals, Hinglish items | The most common hard case |
| **Cash memos** | Pre-printed shop header + handwritten lines; partial GST info | Very common from small suppliers |
| **Printed GST tax invoices** | Single/multi-page, 1–40 line items, intra- vs inter-state (CGST/SGST vs IGST), with cess, with discounts, with round-off | Baseline; shows GST correctness |
| **E-invoices** | IRN + QR code, as issued by >₹5 Cr suppliers | Shows we read IRN/QR fields |
| **Thermal receipts** | Fresh, faded, curled, folded (fuel pump, restaurant, pharmacy, supermarket) | Expense bookkeeping |
| **Phone photos** | Tilted, shadowed, low light, crumpled, on a table with other items, half-folded | How clients actually send bills (WhatsApp) |
| **Multi-invoice PDFs** | A supplier's month of bills in one PDF (5–20 invoices) | Saves splitting files by hand |
| **Regional language bills** | Hindi, Gujarati, Marathi, Tamil, Bengali headers/items | Beats "English only" |
| **Credit / debit notes** | Returns, rate differences | Purchase-return entries |
| **Transport & logistics** | Lorry receipt (LR), freight bill, delivery challan | Common for traders |
| **Utility & rent** | Electricity, telephone, rent receipt with revenue stamp | Expense entries |
| **Bank statements** *(when built)* | SBI/HDFC/ICICI-*style* layouts (no real bank branding), scanned and digital | Second-largest CA time sink |

**Industries for the "Your client's business" picker:** kirana/FMCG distributor, pharma distributor, hardware & building material, textile & garments, auto parts, restaurant/café, transport & logistics, electronics retail, construction contractor, clinic/medical. Each has realistic items, HSN codes and GST rates. For example, pharma uses 12%/5% medicines, hardware has 18% items, and textiles carry 5% under ₹1,000 per piece. *Check rates against the current GST schedule when building.*

### 9.2 Where the bills come from (real, not generated)

1. **Openly licensed real bills found online.** Wikimedia Commons and similar sources host real photographed bills (Indian restaurant bills, mess bills, autorickshaw receipts, electricity bills, handwritten receipts) under public domain, CC0, CC BY or CC BY-SA licences. These can be used commercially as long as we credit the author and licence.
   - Every sample keeps its **source link, author and licence**, shown on the card.
   - We don't use images from Google results whose licence we can't confirm: most are copyrighted, and many show real businesses' and people's details.
2. **Pilot firms' bills, with written permission.** The best examples will come from pilot CAs. With their client's consent, mask names, GSTINs and phone numbers, then add them to the gallery tagged by industry.
3. **Our own photographed bills** (optional, later): bills from our own purchases, photographed in different conditions.

Each sample stores the cached extraction (and later a checked "correct answer"), which also becomes an accuracy test set.

### 9.3 "Random examples based on their use case"

- **Version 1 (launch):** a pool of real bills tagged by `bill type × language × condition`. "Shuffle" picks a random matching sample and shows its **cached** result instantly; "Run it live" re-runs it for real. That's zero cost per shuffle and no wait.
- **Version 2:** grow the pool with permissioned pilot bills (masked) and more openly licensed finds.
- **Personalised link for sales:** `/demo?industry=pharma&type=handwritten`, used in outreach messages so each CA lands on bills that look like *their* clients'.

### 9.4 Gallery page: "The Messy Bill Museum"

- A grid of thumbnails with filters (industry, bill type, language, messiness), sorted "messiest first" by default.
- Each card shows: before image → three key extracted fields → ✓ checks → "Run this bill".
- **Source credit** on every card (author, licence, link).
- Shareable per-sample URLs, which work well in WhatsApp groups and LinkedIn posts.

## 10. Trust, security and compliance (must be true before it goes on the site)

| Claim on the site | What must be true first |
|---|---|
| 🔒 "Secure connection" | **Domain + HTTPS** (the site is HTTP only today). *Blocker for asking anyone to upload real bills.* |
| 🇮🇳 "Processed in India" | OpenAI India-residency project in use (gpt-6-luna; image input needs approval), and server in Mumbai (true) |
| 🧠 "Never used for AI training" | True for the OpenAI API by default. State the 30-day abuse-monitoring retention honestly, or get zero retention approved |
| 🗑️ "Auto-deleted after N days" | Implement and verify a deletion job; today we don't store documents, so "not stored" may already be true. Verify and word it exactly |
| 📄 "DPA / NDA on request" | A one-page processor agreement drafted |
| ICAI confidentiality note | A plain-language one-pager: what we see, who can access it, where it goes, when it's deleted |

The **Security page** should be written for a CA partner, not a security engineer: five questions with plain answers, plus a "Download our one-page confidentiality note (PDF)" button.

**Trademark and fairness:**
- Say "export ready for **TallyPrime** import" and add "Not affiliated with Tally Solutions" in the footer.
- Don't use other companies' logos, and don't name or compare against other products anywhere on the site.

## 11. Visual design direction

- **Mood:** "a modern accountant's desk": paper, ink, ledger lines, a highlighter. Trustworthy and calm, not neon-AI.
- **Theme:** light by default (white and warm off-white paper tones), with dark mode optional. The current dark developer theme moves to the Developers page.
- **Colour roles:**
  - deep ink navy for text and the primary colour,
  - ledger green for "✓ checked",
  - amber for "⚠ check this",
  - highlighter yellow for "extracted field" highlights.
- **Type:** a clean, friendly sans for UI and headlines, with **Noto Sans Devanagari** (and Gujarati) for regional text in samples and future Hindi pages. A handwriting-style font only in small decorative touches. Never fake the samples with fonts.
- **Imagery:** real bills, real phone photos, real desks. **No stock photos of people in suits**, and no robot or brain imagery.
- **Motion:** the scan-line reveal, field-to-table "fly in", and the ✓ ticking in. Keep it subtle, under 400 ms, with reduced-motion support.
- **Mobile first:** many CAs and all of their clients will open the link from WhatsApp on a phone. The demo must work one-handed: upload from the camera, results stacked vertically.
- **Language:** English first. Add a **Hindi landing page** in phase 3, plus Hinglish microcopy where natural ("Kachha bill? Koi baat nahi.") once tested.

## 12. Sales and marketing system around the site

**Funnel:**
```
LinkedIn / WhatsApp groups / referrals / Google search
   → Personalised demo link (/demo?industry=…&ref=…)
   → Runs a sample → Uploads own bill
   → "Start free pilot" form or WhatsApp chat
   → 15-min call → Pilot: we process next month-end batch
   → Weekly check-in → Day-30 "would you keep it at ₹X?"
```

**Pilot application form** (short; 6 fields): name, firm name, city, WhatsApp number, number of clients (dropdown), accounting software (TallyPrime / Busy / Zoho / Other). Optional: "Upload 3 sample bills". Send each submission to a Google Sheet and a WhatsApp notification to the founder.

**Pilot offer wording:** "Free for the first 20 CA firms: we'll process up to 1,000 of your clients' bills during one month-end, deliver Tally-ready files, and you tell us honestly what worked." The cap is real scarcity and limits your workload.

**Content that doubles as marketing:**
- **"Messy bill of the week"** post on LinkedIn: before/after GIF plus a link to the sample.
- A **60-second screen recording** of a WhatsApp photo going to a Tally import, made once, reused everywhere.
- **Month-start reminder** to pilot firms on WhatsApp (1st–3rd): "Send this month's bills here."
- **SEO pages** (one per use case), for searches like "handwritten bill to Tally", "purchase bill entry automation", "convert bill photo to Excel", "kachha bill entry in Tally", "PDF invoice to Tally Excel import", "GST bill reader".
- **Referral ask at day 30:** "Know another CA who'd want this?" Later, a free month for both firms.

**Sales enablement on the site:**
- `?ref=` tracking so you know which outreach message brought whom.
- A printable **one-page leave-behind** (PDF) for walk-in visits to CA offices.

## 13. Honesty rules (credibility matters more than polish)

- **No fake testimonials, client logos, "trusted by 500+ firms" or invented numbers.** Until pilots give permission, show **measured accuracy on the public sample library** instead.
- **Every gallery bill shows its source, author and licence.**
- **Accuracy numbers:** say exactly what they were measured on, and show misses.
- **No competitor mentions at all** on the site.
- **Security claims:** only claim what is implemented (see §10).

## 14. Technical plan (how it would be built; no code in this phase)

| Area | Plan |
|---|---|
| Framework | Keep the existing Next.js frontend and FastAPI backend; restructure pages per §6. Read the repo's Next.js version notes (`frontend/AGENTS.md`) before building |
| Prerequisites | Domain + HTTPS (nginx + Let's Encrypt), OpenAI India-residency project, analytics |
| Sample library | Images and PDFs stored with a JSON catalogue (industry, type, language, messiness), source/licence credit and cached results. Served statically; thumbnails resized in advance |
| Shuffle | Client-side random pick from the catalogue → show cached result → optional "Run live" calls `/demo/extract` |
| CA view | New result renderer: GST table, ✓/⚠ checks (validation logic in the backend so the API gets it too), Tally Excel download |
| Field highlighting | Spike: ask the model for rough positions per field, or match OCR text afterwards. Ship without it if it isn't reliable |
| Forms & leads | Pilot form → backend endpoint → Google Sheet (Workspace connector already set up) + WhatsApp/email notification |
| WhatsApp | Click-to-chat link (`wa.me`) first; WhatsApp Business API later for bill intake |
| Analytics | Privacy-friendly (Plausible or PostHog). Events: `demo_sample_run`, `demo_shuffle`, `demo_upload`, `field_flagged`, `tally_download`, `pilot_form_submit`, `whatsapp_click`, plus `ref` and `industry` on each |
| Performance | Mobile Lighthouse ≥ 90, images in WebP/AVIF, demo usable on 4G, everything deferred except the hero |
| Accessibility | Colour contrast for ✓/⚠ that doesn't rely on colour alone, keyboard-operable demo, alt text on every sample |
| SEO | Server-rendered use-case pages, per-sample pages with descriptive titles, sitemap, Open Graph images (before/after) for WhatsApp/LinkedIn previews |
| Server | The current t3a.micro is fine for the site; heavier demo traffic may need t3.micro/small. Watch memory during builds |

## 15. Success metrics

| Stage | Metric | Initial target (first 30 days) |
|---|---|---|
| Attention | Unique visitors from outreach | 300+ |
| Engagement | Visitors who run ≥1 sample | ≥ 40% |
| Intent | Visitors who upload their own bill | ≥ 10% of demo users |
| Conversion | Pilot applications or WhatsApp chats | 20–30 |
| Activation | Pilots that process a real month-end batch | 5–8 |
| Retention | Pilots still sending bills in week 3–4 | 3+ |
| Learning | Fields flagged as wrong, by category | Tracked weekly → fixes |

These targets are guesses to beat, not forecasts. Replace them after the first two weeks of data.

## 16. Phased roadmap

**Phase 0: Prerequisites (2–3 days)**
- Domain + HTTPS
- Security page content, confidentiality one-pager, privacy policy
- Analytics events
- OpenAI India-residency project

**Phase 1: "CA launch" (about 1–1.5 weeks)**
- New homepage (§7), light theme, new copy
- Demo CA view with GST table + ✓/⚠ checks + Excel download
- Sample library: 30 samples (15 handwritten, 5 multi-invoice, 5 thermal/photo, 5 printed GST), ground truth and cached results
- Shuffle by industry and type; gallery page
- Pilot form → Sheet + WhatsApp alert; floating WhatsApp button
- "For developers" page (move the current content)

**Phase 2: depth (weeks 3–5)**
- Library to 120 samples (regional languages, credit notes, LR, utilities)
- Use-case pages ×5 (SEO), time-saved calculator
- Tally Excel template export (real), "Flag a field" loop, accuracy table
- Personalised demo links, leave-behind PDF, 60-second video

**Phase 3: scale (month 2+)**
- Bank statement samples and use-case page (when the feature exists)
- Hindi landing page; weekly "messy bill" content; referral programme
- Field-to-source highlighting
- Pilot case studies, with permission

## 17. Risks and open questions

| Risk / question | Mitigation |
|---|---|
| Our accuracy on real handwritten bills is unknown; the sample wall might expose weaknesses | Build the handwritten set **first**, measure, fix prompts, and show honest misses; pick hero samples from proven wins |
| Other products add the same features | Position on the *whole workflow* (WhatsApp intake, bulk, checks, multi-client) and service, never on attacking others |
| CAs won't upload real client data to a new vendor | HTTPS, India processing, deletion, DPA, NDA; pilots can start with old or already-public bills |
| Licence or privacy issues with gallery bills | Only openly licensed or permissioned bills; credit every one; mask personal details on pilot bills |
| Tally trademark issues | Text-only "TallyPrime import" wording, no logo, an "unaffiliated" footer |
| Shuffle pool gets stale | Weekly batch of 20 new samples; visitor-requested categories |
| Is Busy / Zoho demand real? | Ask in every pilot call; add exports only if 3+ firms ask |
| **Open:** do CAs prefer Excel import or XML? Which bill type hurts most? What would they pay? | Ask in the first 10 CA conversations; record answers in the pilot sheet |

## 18. Next steps (decisions for the founder)

1. **Approve the headline** (option 1 recommended) and the CA-first homepage.
2. **Buy a domain** so HTTPS can go in (Phase 0 blocker).
3. **Ask the first pilot firms** for permission to show a few masked client bills in the gallery.
4. Decide the **pilot cap** (20 firms recommended) and who answers WhatsApp.
5. Then start Phase 1 build.
