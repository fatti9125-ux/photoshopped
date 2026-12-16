# Postiz for @beautybykrasa on Instagram

[Postiz](https://github.com/gitroomhq/postiz-app) is an open-source social media scheduler
(AGPL-3.0). With it you can plan Krasa's posts on a calendar and auto-publish
photos, carousels, Reels and Stories at set times. It also shows analytics, can reply to
comments automatically, and has an AI caption helper. It can post the same content to
Facebook, Threads, YouTube Shorts and TikTok too.

This folder is a ready-to-deploy setup, based on the official `docker-compose.yaml`:

| File | What it is |
|---|---|
| `docker-compose.yml` | Postiz + Postgres + Redis + Temporal (the job runner that fires scheduled posts) + Caddy (free automatic HTTPS) |
| `.env.example` | Every setting you fill in. Real values go in `.env`, which git ignores |
| `setup.sh` | Creates `.env` with strong random passwords and starts everything |
| `Caddyfile` | HTTPS reverse proxy for your domain |
| `GROWTH-PLAYBOOK.md` | How to use Postiz to grow @beautybykrasa (skincare, Pakistan) |
| `STORE-AUDIT.md` | Check of all 30 products on krasa.pk, with what to fix first |

---

## 1. Get a server (about 10 minutes)

Postiz has to run on a machine that is always on and has a public HTTPS address, because
Instagram sends logins back to that address.

- **VPS:** about **2 vCPU / 4 GB RAM / 40 GB disk**, Ubuntu 24.04. Hetzner CX22, DigitalOcean,
  Contabo and AWS Lightsail all work (roughly US$5–24/month).
- **Domain:** a subdomain such as `postiz.krasa.in`. In your DNS, add an **A record** that
  points to the server's IP address.
- **Docker:**

```bash
curl -fsSL https://get.docker.com | sh
```

## 2. Install Postiz

```bash
git clone https://github.com/fatti9125-ux/photoshopped.git
```

```bash
cd photoshopped/postiz && ./setup.sh postiz.krasa.in
```

Open `https://postiz.krasa.in` and **register your account**. The first account becomes the
admin. Then set `DISABLE_REGISTRATION=true` in `.env` so nobody else can sign up, and restart:

```bash
docker compose up -d
```

## 3. Connect the Krasa Instagram account

**Before you start:** in the Instagram app, open Krasa's profile and go to Settings, then
*Account type and tools*, then *Switch to professional account*. Choose **Business** or
**Creator**. Postiz can only publish to professional accounts.

### Option A: "Instagram (Standalone)" (recommended, no Facebook Page needed)

1. Go to <https://developers.facebook.com/apps>, click **Create app**, and pick the use case
   **"Manage messaging & content on Instagram"**. For the app type, choose **Business**.
2. In the left menu, open **Instagram → API setup with Instagram login**. Copy the
   **Instagram app ID** and **Instagram app secret**. These are different from the Facebook
   app ID shown at the top of the page.
3. In the same place, open step **"Set up Instagram business login" → Business login settings**.
   Add this **OAuth redirect URI**:
   `https://postiz.krasa.in/integrations/social/instagram-standalone`
4. Go to **App roles → Roles → Add people → Instagram Tester**, and enter `beautybykrasa`.
   Then accept the invite in the Instagram app under Settings →
   *Website permissions → Apps and websites → Tester invites*. If you only use Postiz for your
   own accounts, the app can stay in **Development mode**, and you don't need App Review.
5. Put the ID and secret into `.env`:
   ```
   INSTAGRAM_APP_ID=...
   INSTAGRAM_APP_SECRET=...
   ```
   Then restart:

   ```bash
   docker compose up -d
   ```
6. In Postiz, click **Add Channel → Instagram (Standalone)**, log in as Krasa, and allow the
   permissions.

### Option B: "Instagram (Facebook Business)" (if Krasa is linked to a Facebook Page)

Use this if you also want to post to the Krasa Facebook Page. Create a Business app with
**Facebook Login for Business**. Add the redirect URIs
`https://postiz.krasa.in/integrations/social/instagram` and
`https://postiz.krasa.in/integrations/social/facebook`, then put `FACEBOOK_APP_ID` and
`FACEBOOK_APP_SECRET` in `.env`. In Postiz, choose **Instagram (Facebook Business)**.

### Optional: auto-reply to comments and DMs (Automations)

1. Put any random string in `AUTOMATIONS_VERIFY_TOKEN` in `.env`, then restart:

   ```bash
   docker compose up -d
   ```
2. In the Meta app, go to **Instagram → Webhooks**. Set the callback URL to
   `https://postiz.krasa.in/api/public/automations/instagram`, use the same verify token,
   and subscribe to `comments` and `messages`.
3. Reconnect the Instagram channel in Postiz so it asks for the messaging permission. You can
   now set rules like "comment **LINK** → send a DM with the link". This is a proven way to
   grow a page.

### Optional: AI captions

Put an `OPENAI_API_KEY` in `.env` to turn on the AI assistant in the post editor.

---

## Everyday commands (run inside `postiz/`)

| What | Command |
|---|---|
| Start / apply `.env` changes | `docker compose up -d` |
| Update to the latest Postiz | `docker compose pull && docker compose up -d` |
| See logs | `docker compose logs -f postiz` |
| Stop | `docker compose down` (your data is kept in Docker volumes) |
| Back up the database | `docker compose exec postiz-postgres pg_dump -U postiz postiz > backup.sql` |

## Troubleshooting

- **The site doesn't load / there's a certificate error:** the DNS A record isn't pointing at
  the server yet, or ports 80/443 are blocked by a firewall. Check with
  `docker compose logs caddy`.
- **"Invalid redirect URI" when connecting Instagram:** the URI in the Meta app must match
  `https://<your domain>/integrations/social/instagram-standalone` exactly.
- **Instagram says "Insufficient developer role":** the Krasa account hasn't accepted the
  Instagram Tester invite (step 3.4).
- **A post failed:** Instagram needs JPG/PNG images with an aspect ratio between 4:5 and
  1.91:1. Reels must be MP4/MOV, 3 s to 15 min, ideally 1080×1920.
