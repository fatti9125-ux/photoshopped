# krasa.pk store and product audit

Checked on 16 Dec 2026. I read all 30 live products through the store's public product feed
and opened every product page. Everything below comes from what the site serves; nothing is guessed.

**Summary:** Krasa is a Pakistani skincare brand selling face washes, serums, sunscreens,
scrubs, a clay mask, a hydration gel and 4 bundles, priced **PKR 750–1,480** for single products and
**PKR 2,299–2,699** for bundles. The range is well chosen, and every product page has its own
ingredient, benefit and how-to graphics. The weak spots are **trust** (reviews), **written product
info** (22 of 30 products have no real description) and **search/SEO** (no page has a meta
description). All of these are fixable in Shopify admin in a few evenings.

---

## Fix first (these cost you sales today)

### 1. The same 20 reviews appear on every product
Every product page shows the same block of 20 five-star reviews ("Ayesha Khan – skin pe bohat
halka feel hota hai…", "Kiran Aslam – second time order kia…") and a **"TrustScore 4.72/5"**.
They appear even on bundles and on products launched last month. Meanwhile, your real review app
(**Judge.me**) shows **0 reviews** on every product: *"Be the first to write a review."*

Shoppers often open 2–3 products before buying. When they see identical reviews everywhere, they
stop trusting the store, and showing reviews that weren't written about that product can also get
you into trouble with ad platforms and consumer-protection rules.

**Fix:**
- If these are real customer messages (from WhatsApp or DMs), import each one into Judge.me
  under the product that customer actually bought, ideally with their screenshot.
- If they are sample text from the theme, remove that block.
- Turn on Judge.me's automatic review request 7–10 days after delivery, by email, plus a WhatsApp
  message for COD customers. Offer 10% off the next order for a **photo review**. Photo reviews are
  your best Instagram content too (see the playbook).

### 2. 22 of 30 products have no written description
The text under the product name is empty or a leftover placeholder. Right now, the ingredients,
benefits and how-to information exist only inside images. Google can't read those, and
neither can shoppers using "find on page" or a slow connection.

| Status | Products |
|---|---|
| **Empty** (15) | All 4 bundles, Dewy serum, Hezka serum, Mireny serum, Laska serum, Sunscreen with HA, Cervena face wash, Ozvena scrub, Rumenec scrub, Pearlet glow serum, Kvest face wash, Rose Glow gel |
| **Placeholder text** (7) | Rumenec 15% Vitamin C serum ("desription"), Jasny serum, Charcoal face wash, All in 1 serum, Honey & Rice face wash ("Product Description"), Pink Clay mask, Honey & Rice scrub (".") |
| **Written** (8) | Watermelon SPF, Multani Mitti FW, Pearlet cleanser, Koffee FW, Ozvena FW, Rumenec FW, Jasny FW, Tinted SPF |

**Fix:** copy the text from your own ingredient and benefit graphics into each description, using
the same layout: *what it does (1 line) → skin type → key ingredients → how to use → size (ml) → who
shouldn't use it*. **Bundles especially need a list of exactly which products are inside.**

### 3. The 12.12 sale banner is still up
On 16 Dec, the announcement bar still says *"12.12 SALE Flat 20% off + one free 15 mL whitening
cream sample"*. Swap it for the next offer, for example a winter-skin or wedding-season bundle.

---

## Fix next (search, ads and polish)

| # | Issue | Fix |
|---|---|---|
| 4 | **No meta description** on the homepage or on any product. The homepage title is just "Krasa – Krasa" | Online Store → Preferences: title *"KRASA – Skincare for Pakistani Skin \| Face Wash, Serum, Sunscreen"*. Then, on each product, fill in *Search engine listing* |
| 5 | **Names don't say what the product does** (JASNY, OZVENA, RUMENEC, HEZKA…). They're in ALL CAPS, some with double spaces ("RUMENEC␣␣FACEWASH", "JASNY␣␣FACE SERUM"), and most don't show the size | Keep the brand name and add the job: *"KRASA Jasny Anti-Acne Face Wash – Salicylic Acid + Centella, 100 ml"*. People search for "acne face wash", not "Jasny" |
| 6 | The Jasny face wash URL is **/products/k** | Change the handle to `jasny-anti-acne-face-wash`. tick *Create a URL redirect* so old links keep working |
| 7 | **Every product is tagged "new arrival"**, including ones from Aug 2025, so the "New Arrival" collection is your whole store | Keep the tag only on products from the last 60 days |
| 8 | The collection is named **"BUNDELS"** (spelling) | Rename it to "Bundles" with the handle `bundles` |
| 9 | Product type is blank on all 30 products | Set Face Wash / Serum / Sunscreen / Scrub / Mask / Gel / Bundle. It powers filters and Google Shopping |
| 10 | Image files are named `ChatGPT_Image_Aug_21_2026…png` | Rename them before uploading (e.g. `krasa-jasny-face-wash-ingredients.png`) and add alt text. This helps Google Images |
| 11 | Every product is permanently "on sale" (20–51% off) | That's normal in Pakistan, but rotate *real* events (11.11, 12.12, Ramadan, Eid, wedding season) so a sale still means something |
| 12 | Free shipping only starts at **PKR 5,000** (flat 200 below that). Every bundle is PKR 2,299–2,699 | Try **free shipping on any bundle** or from PKR 3,000. It pushes people from one product to a bundle |
| 13 | The TikTok handle is **@krasa805** while Instagram is **@beautybykrasa** | Use one handle everywhere if it's free (e.g. @beautybykrasa on TikTok too) |
| 14 | The banner says **"whitening"** | Use "brightening" or "even tone". It's the modern wording, and "whitening" claims are more likely to get ads rejected |

I couldn't confirm from the page code whether a Meta Pixel / Conversions API is installed. Check
Shopify → *Facebook & Instagram* channel → Data sharing = **Maximum**. You need it before running ads.

---

## Your catalogue, grouped by the skin concern it solves

This grouping is the backbone of your Instagram content: one concern = one content series = one bundle.

| Concern | Products (PKR sale price) | Bundle |
|---|---|---|
| **Acne / oily skin** | Jasny Face Wash (salicylic + centella + witch hazel) 870 · Jasny Serum 936 · Multani Mitti FW (salicylic + rose) 870 · Charcoal FW 839 · Pink Clay Mask 750 · Laska Serum (exfoliating) 1,320 | Jasny Anti-Acne Bundle 2,699 |
| **Dark spots / dullness** | Rumenec 15% Vitamin C Serum 870 · Rumenec Vit C + Collagen FW 870 · Rumenec Scrub 980 · Pearlet Cleanser (glutathione + kojic + vit C) 1,320 · Pearlet Glow Serum 1,160 · Cervena FW (azelaic acid + beetroot) 1,155 · Koffee FW 870 | Honey & Rice Bright Bundle 2,399 |
| **Dry / dehydrated skin** (winter!) | Ozvena FW (hyaluronic acid) 839 · Ozvena Scrub 980 · Rose Glow Hydration Gel 1,280 · Dewy Serum 1,320 · Kvest FW 839 · Honey & Rice FW 779 / Scrub 810 | Ozvena Hydration Bundle 2,299 |
| **Fine lines / firmness** | Hezka Serum (peptides) 1,480 · Mireny Serum (bakuchiol + retinol + ceramides) 1,480 | *No bundle yet: an "Age-Well" bundle is an easy add* |
| **Sun protection** | Watermelon Tinted SPF 50 PA++++ 870 · Tinted Sunscreen 810 · Sunscreen with Hyaluronic Acid 1,480 | Glass Skin Bundle 2,599 |
| **All-rounder** | All in 1 Serum 930 | |

## Full product list

| Product | Sale PKR | Was | Off | Launched | Description | URL |
|---|---|---|---|---|---|---|
| Glass Skin Bundle | 2,599 | 4,699 | 45% | 2026-11 | EMPTY | /products/glass-skin-bundle |
| Ozvena Hydration Bundle | 2,299 | 4,648 | 51% | 2026-11 | EMPTY | /products/ozvena-hydration-bundle |
| Jasny Anti-Acne Bundle | 2,699 | 4,360 | 38% | 2026-11 | EMPTY | /products/jasny-anti-acne-bundle |
| Honey & Rice Bright Bundle | 2,399 | 3,899 | 38% | 2026-11 | EMPTY | /products/honey-rice-bright-bundle |
| Dewy Face Serum | 1,320 | 1,650 | 20% | 2026-11 | EMPTY | /products/krasa-dewy-face-serum |
| Hezka Face Serum | 1,480 | 1,850 | 20% | 2026-10 | EMPTY | /products/krasa-hezka-face-serum |
| Mireny Face Serum | 1,480 | 1,850 | 20% | 2026-10 | EMPTY | /products/krasa-mireny-face-serum |
| Laska Serum | 1,320 | 1,650 | 20% | 2026-10 | EMPTY | /products/krasa-laska-face-serum |
| Sunscreen with Hyaluronic Acid | 1,480 | 1,850 | 20% | 2026-10 | EMPTY | /products/krasa-sunscreen-with-hyaluronic-acid |
| Cervena Face Wash | 1,155 | 1,650 | 30% | 2026-10 | EMPTY | /products/krasa-cervena-facewash |
| Ozvena Face Scrub | 980 | 1,399 | 30% | 2026-09 | EMPTY | /products/krasa-ozvena-face-scrub |
| Rumenec Face Scrub | 980 | 1,399 | 30% | 2026-08 | EMPTY | /products/krasa-rumenec-face-scrub |
| Pearlet Glow Serum | 1,160 | 1,450 | 20% | 2026-08 | EMPTY | /products/krasa-pearlet-glow-serum |
| Watermelon Sunscreen | 870 | 1,450 | 40% | 2026-08 | written | /products/krasa-watermelon-tinted-sunscreen |
| Multani Mitti Face Wash | 870 | 1,450 | 40% | 2026-08 | written | /products/krasa-multani-mitti-face-wash |
| Pearlet Face Cleanser | 1,320 | 1,650 | 20% | 2026-08 | written | /products/krasa-pearlet-face-cleanser |
| Koffee Face Wash | 870 | 1,450 | 40% | 2026-08 | written | /products/krasa-koffee-face-wash |
| Kvest Face Wash | 839 | 1,399 | 40% | 2026-05 | EMPTY | /products/kvest-facewash |
| Ozvena Face Wash | 839 | 1,399 | 40% | 2026-05 | written | /products/ozvena-facewash |
| Rumenec 15% Vitamin C Serum | 870 | 1,450 | 40% | 2025-11 | placeholder | /products/krasa-rumenec-15-vitamin-c-serum |
| Rumenec Face Wash | 870 | 1,450 | 40% | 2025-11 | written | /products/krasa-rumenec-vitamin-c-collagen-facewash |
| Jasny Face Serum | 936 | 1,560 | 40% | 2025-11 | placeholder | /products/krasa-jasny-clear-skin-face-serum |
| Jasny Face Wash | 870 | 1,450 | 40% | 2025-11 | written | /products/k |
| Tinted Sunscreen | 810 | 1,350 | 40% | 2025-08 | written | /products/krasa-tinted-sunscreen |
| Charcoal Face Wash | 839 | 1,399 | 40% | 2025-08 | placeholder | /products/krasa-charcoal-facewash |
| Rose Glow Hydration Gel | 1,280 | 1,599 | 20% | 2025-08 | EMPTY | /products/krasa-rose-glow-hydration-gel |
| All in 1 Serum | 930 | 1,550 | 40% | 2025-08 | placeholder | /products/krasa-all-in-1-serum |
| Pink Clay Mask | 750 | 1,250 | 40% | 2025-08 | placeholder | /products/krasa-pink-clay-mask |
| Honey & Rice Scrub | 810 | 1,350 | 40% | 2025-08 | placeholder | /products/krasa-rice-honey-scrub |
| Honey & Rice Face Wash | 779 | 1,299 | 40% | 2025-08 | placeholder | /products/krasa-honey-rice-facewash |

All 30 products were in stock when checked.

**Other facts from the site:** flat PKR 200 delivery, free above PKR 5,000, 3–5 business days
across Pakistan. Contact: 0309-1998888. Social links in the footer go to Facebook, Instagram
(@beautybykrasa), TikTok (@krasa805) and Snapchat.
