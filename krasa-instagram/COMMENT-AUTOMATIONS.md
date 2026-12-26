# Comment auto-replies for @beautybykrasa (Postiz Automations)

When someone comments a keyword on **any** of your posts or Reels, Postiz:
1. replies publicly under the comment (one of 3 variations, chosen at random so it doesn't look like spam), and
2. sends them a **DM with the product links**. Links in DMs are clickable; links in public replies are not.

People who reply **STOP** in DMs never get another automated message (Postiz handles this itself).

---

## What runs automatically and what stays with you

| Job | Who | Why |
|---|---|---|
| Replies + DMs on comments with keywords (OILY, PRICE, GIFT…) | 🤖 Postiz, 24/7 | Official Instagram API, allowed |
| Complaints, reactions, "order nahi mila" | 👩 You | The rules **ignore** these words on purpose. An upset customer needs a real person |
| Normal comments ("so pretty 😍") | 👩 You, 2 min | A real reply or a ❤️ |
| Liking / commenting on **other** accounts' posts | 👩 You, 15 min/day | Instagram's API has no way to do this. Apps and bots that do it break Instagram's rules and get accounts **action-blocked or banned** |

### Your 15 minutes a day (after 9 pm)
1. ❤️ + reply to every comment the bot didn't answer (Postiz shows which ones it handled).
2. Open 5 posts in **#skincarepakistan** and write a real comment on each (a full sentence, not just an emoji).
3. Reply to Story replies and DMs.
4. On posting days: the 30 + 60 rule from `POSTING-SCHEDULE.md`.

---

## Before the rules work (one-time, ~1 week because of Meta review)
1. Postiz is running on your server (`postiz/README.md` → setup) with `AUTOMATIONS_VERIFY_TOKEN` set in `.env`.
2. Meta app → **Instagram → Webhooks**: callback `https://postiz.krasa.pk/api/public/automations/instagram`, the same verify token, and subscribe to **comments** and **messages**.
3. Meta app → **App Review**: request `instagram_business_manage_comments` and `instagram_business_manage_messages`, then switch the app to **Live**. Until Meta approves this, Instagram only sends webhooks for accounts that have a role on the app, so the public's comments won't trigger anything. Meta asks for a privacy policy URL (`https://krasa.pk/policies/privacy-policy`) and a short screen recording showing the auto-reply.
4. Postiz → reconnect the Instagram channel, so it asks for the comment and message permissions.

## How to add each rule in Postiz
**Automations → New automation**, then for every rule below:
- **When someone comments on:** *Every post of a channel* → @beautybykrasa
- **And the comment:** *Has a keyword* → **Matches when the keyword is:** *a whole word in the comment*
- Paste the **Keywords** and **Ignore comments with these words**
- **Then they get:** *Reply to the comment* (add the 3 variations) + *Send a private message*
- **Save and turn on**

> ⚠️ Don't attach an automation to a single post ("Posts I pick"). A post with its own automation **skips all the channel-wide rules below**, and one post can only have one rule.

**Ignore list (paste into every rule):**
```
reaction, allergy, allergic, rash, jalan, burn, itching, kharish, fake, refund, return, complain, complaint, worst, bekar, bakwas, scam, not received, nahi mila, damage, broken
```

---

## Rule 1: OILY
**Keywords:** `oily, oily skin, acne, pimple, pimples, daane, dane, breakout, breakouts`

**Public replies:**
1. `Oily skin ke liye perfect picks aap ke DM mein bhej diye hain 💜 Check karein!`
2. `DM check karein 💌 Oily & acne-prone skin ke liye hamari favourites wahan hain ✨`
3. `Aap ke liye oily skin guide DM mein hai 💜 Koi sawal ho to poochein!`

**DM:**
```
Hi! 💜 Oily & acne-prone skin ke liye KRASA picks:

🟣 Jasny Clear Skin Face Wash
https://krasa.pk/products/k

🟣 Multani Mitti Face Wash
https://krasa.pk/products/krasa-multani-mitti-face-wash

🟣 Charcoal Face Wash
https://krasa.pk/products/krasa-charcoal-facewash

🎁 Pura routine chahiye? Jasny Anti-Acne Bundle
https://krasa.pk/products/jasny-anti-acne-bundle

Din mein 2 baar use karein, aur subah sunscreen zaroor lagayein ☀️
🚚 Cash on Delivery all over Pakistan
```

## Rule 2: DRY
**Keywords:** `dry, dry skin, rukhi, khushk, dehydrated, flaky, tight skin`

**Public replies:**
1. `Your dry skin hydration picks are in your DMs 💙 Check them out!`
2. `Check your DMs 💌 We've sent you the full winter routine for dry skin ✨`
3. `We've sent our dry skin favourites to your DMs 💙`

**DM:**
```
Hi! 💙 Here's your KRASA winter routine for dry skin:

☀️ MORNING
1. Ozvena Face Wash (with lukewarm water)
https://krasa.pk/products/ozvena-facewash
2. Dewy Serum, on damp skin
https://krasa.pk/products/krasa-dewy-face-serum
3. Sunscreen with Hyaluronic Acid SPF 50+
https://krasa.pk/products/krasa-sunscreen-with-hyaluronic-acid

🌙 NIGHT
Ozvena Face Wash → Dewy Serum → Rose Glow Hydration Gel (best at night, on damp skin)
https://krasa.pk/products/krasa-rose-glow-hydration-gel

🎁 Ozvena Hydration Bundle (face wash + scrub + SPF 50+ sunscreen with hyaluronic acid)
https://krasa.pk/products/ozvena-hydration-bundle

🚚 Cash on Delivery all over Pakistan
```

## Rule 3: DULL
**Keywords:** `dull, dull skin, dullness, bejaan, bejan, uneven, uneven tone, tired skin`

**Public replies:**
1. `Dull skin ke liye glow picks aap ke DM mein hain 🧡 Check karein!`
2. `DM check karein 💌 Fresh, glowing look ke liye hamari favourites wahan hain ✨`
3. `Aap ke liye dull skin guide DM mein bhej di hai 🧡`

**DM:**
```
Hi! 🧡 Dull skin & uneven tone ke liye KRASA picks:

🟠 Rumenec Vitamin C Face Wash
https://krasa.pk/products/krasa-rumenec-vitamin-c-collagen-facewash

🟠 Pearlet Face Cleanser
https://krasa.pk/products/krasa-pearlet-face-cleanser

🟠 Koffee Face Wash
https://krasa.pk/products/krasa-koffee-face-wash

🎁 Honey & Rice Bright Bundle
https://krasa.pk/products/honey-rice-bright-bundle

Subah sunscreen zaroor lagayein ☀️
🚚 Cash on Delivery all over Pakistan
```

## Rule 4: MARKS
**Keywords:** `marks, acne marks, daag, dagh, nishan, spots, dark spots, scars`

**Public replies:**
1. `Acne marks ke liye hamari pick aap ke DM mein hai ❤️ Check karein!`
2. `DM check karein 💌 Marks ke liye routine bhej diya hai ✨`
3. `Aap ke liye marks guide DM mein bhej di hai ❤️`

**DM:**
```
Hi! ❤️ Acne marks ke liye KRASA pick:

🔴 Cervena Face Wash
https://krasa.pk/products/krasa-cervena-facewash

Tip: marks dheere dheere fade hote hain, isliye roz use karein aur din mein sunscreen lazmi lagayein. Sun marks ko aur dark karta hai ☀️

Sunscreen SPF 50+ with Hyaluronic Acid
https://krasa.pk/products/krasa-sunscreen-with-hyaluronic-acid

🚚 Cash on Delivery all over Pakistan
```

## Rule 5: PRICE
Pakistani followers comment "pp" or "price?" a lot, so this rule matters most.

**Keywords:** `price, prices, pp, rate, rates, kitne ka, kitne ki, kitnay ka, kitny ka, how much, qeemat`

**Public replies:**
1. `Price aur details aap ke DM mein bhej di hain 💌`
2. `DM check karein 💗 Price + order link wahan hai!`
3. `Aap ko DM kar diya hai 💌 Cash on Delivery available hai!`

**DM:** (no prices typed here, so it never goes out of date; the website always shows the current price)
```
Hi! 💗 Shukriya poochne ka!

Saare products aur latest prices yahan dekhein:
https://krasa.pk/collections/shop-all

🎁 Bundles (zyada bachat):
https://krasa.pk/collections/bundels

🚚 Cash on Delivery all over Pakistan
Kisi bhi product ka naam reply karein, hum aap ki skin ke hisaab se guide karenge ✨
```

## Rule 6: ORDER
**Keywords:** `order, cod, delivery, link, how to buy, kaise mangwayen, kahan se milega, available`

**Public replies:**
1. `Order link aap ke DM mein hai 💌 Cash on Delivery all over Pakistan!`
2. `DM check karein 💗 Order karna bohat asaan hai!`
3. `Link DM kar diya hai 💌`

**DM:**
```
Hi! 💗 Order karna bohat asaan hai:

1️⃣ krasa.pk par product chunein
https://krasa.pk/collections/shop-all
2️⃣ Add to cart → Checkout
3️⃣ Payment: Cash on Delivery 🚚 (all over Pakistan)

Koi sawal ho to yahin reply karein ✨
```

## Rule 7: GIFT (for Reel 01)
**Keywords:** `gift, gifts, bundle, bundles, deal, deals, set`

**Public replies:**
1. `Gift bundles ka link aap ke DM mein hai 🎁`
2. `DM check karein 💌 Hamare saare bundles wahan hain!`
3. `Gift ideas DM mein bhej diye hain 🎁✨`

**DM:**
```
Hi! 🎁 KRASA gift bundles:

✨ Glass Skin Bundle
https://krasa.pk/products/glass-skin-bundle
💙 Ozvena Hydration Bundle
https://krasa.pk/products/ozvena-hydration-bundle
🧡 Honey & Rice Bright Bundle
https://krasa.pk/products/honey-rice-bright-bundle
💜 Jasny Anti-Acne Bundle
https://krasa.pk/products/jasny-anti-acne-bundle

Saare bundles: https://krasa.pk/collections/bundels
🚚 Cash on Delivery all over Pakistan
```

## Rule 8: CLAY (for Reel 04)
**Keywords:** `clay, clay mask, pink clay, pink mask, mask, link`

**Public replies:**
1. `Pink Clay Mask ka link aap ke DM mein hai 🩷`
2. `DM check karein 💌 Link aur how-to-use wahan hai ✨`
3. `Sent! 🩷 Weekly clay reset day mubarak 😄`

**DM:**
```
Hi! 🩷 Here's the KRASA Pink Clay Mask:
https://krasa.pk/products/krasa-pink-clay-mask

Rs 1,250 · Cash on Delivery all over Pakistan 🚚

How to use (1–2 times a week):
1️⃣ Wash your face and pat dry
2️⃣ Spread a thin, even layer. Skip the eyes & lips
3️⃣ Leave on for about 10 minutes (don't let it crack)
4️⃣ Rinse with lukewarm water, then moisturise 💧

Tip: in winter, follow with Rose Glow Hydration Gel at night 🌙
https://krasa.pk/products/krasa-rose-glow-hydration-gel
```

---

## Checks
- After setting up, comment **oily** on your own post from a friend's account and confirm both the reply and the DM arrive.
- Every 2 weeks, open the links in the DMs once. If a product handle changes on Shopify, update the DM.
- If one comment has two keywords ("oily skin price?"), only one rule fires. Both DMs carry a shop link, so that's fine.
