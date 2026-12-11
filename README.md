# GEOPRAM TECHNOLOGIES website (Flask, Vercel-ready)

Landing page + verified forms + M-Pesa support payments + admin console.

## Deploy in 5 minutes
1. Push this folder to a GitHub repo (the `.env` file is git-ignored; never commit secrets).
2. Vercel > Add New Project > import the repo. Framework preset: Other.
3. Project > Settings > Environment Variables: copy every line from `.env.example` and fill in the values
   (SECRET_KEY, TOKEN_SECRET, DATABASE_URL, SMTP_PASSWORD, Daraja keys and passkey, MPESA_CALLBACK_SECRET, CRON_SECRET).
   Leave `MPESA_CALLBACK_URL` empty. Use a lowercase `PUBLIC_BASE_URL` that matches your real domain.
4. Deploy. In your database provider's Network Access settings, allow `0.0.0.0/0` (Vercel has no fixed IPs).
5. Open `https://YOUR-DOMAIN/<ADMIN_ROUTE>` (e.g. `/YTRTRFB09U`), enter an email from `ADMIN_EMAILS`, type the 6-digit code you receive.

## What the admin can do
**Work:** Inbox (messages + service requests) · M-Pesa payments (search by phone/receipt/name, filter by date and status,
re-check or retry stuck payments, export CSV or Excel, daily/monthly revenue chart) · Visitors (page views, sources, countries,
devices, which buttons get clicked, which parts of the page are reached).

**Content:** page text, services, projects, News / Testimonials / Client logos / FAQs (drag the ⋮⋮ handle to reorder; FAQs also
feed Google's FAQ markup), extra sections, ads and offers.

**Site-wide:** Announcement bar (scheduled, e.g. "Closed 25 Dec to 2 Jan") · Holiday scheduler (calendar + presets for Christmas,
Easter, Eid, Madaraka, Mashujaa and Jamhuri Day) · custom effects · menu and footer links · Version history.

**Safety:** Backups · Team & roles · Activity log · Login security.

### Drafts, preview and undo
Every save goes to a **draft**. Use **Preview** (desktop/tablet/phone) to see the real site with your changes, then **Publish**.
Each publish keeps a copy (last 40). Version history > Restore puts an older version live in one click.

### Roles
| Role | Can do |
|---|---|
| Owner (emails in `ADMIN_EMAILS`) | everything |
| Editor | edit and publish content, see visitors |
| Bookings & payments | inbox + M-Pesa tools only. Cannot change text, prices or the site |
| Viewer | visitors only |
Add people in Team & roles. Pausing or removing someone signs them out immediately.

### Backups
Two formats: **JSON** (complete copy, can be restored into a draft) and **Excel** (easy to read). Download any time, or email
automatically **weekly** (default; also daily/monthly/off). The recipient email can be changed in Backups: a code is sent to the
new address first. Scheduled sending uses a Vercel Cron job that runs daily and sends only when a backup is due, so you must set
`CRON_SECRET`. "Email me a backup now" tests it.

### Login protection
5 wrong codes in 15 minutes lock that email for 30 minutes (and an alert is emailed). Security shows recent sign-ins and has
**Sign out of all devices**.

### Visitor analytics (private)
No cookies, no outside tracker, no IP addresses stored. Visitors are counted with a daily scrambled code. "Do Not Track" visitors,
bots and admin visits are skipped. Country comes from Vercel's request header.

## Security notes
- Every public form needs the visitor's email verified by a 6-digit code, a honeypot check, rate limits, and a phone number with a country code.
- M-Pesa needs a Kenyan (+254) number. The STK callback URL contains your secret and is `/api/pay/callback/<MPESA_CALLBACK_SECRET>`.
- The old “Holiday mode” text fields were replaced by the Holiday scheduler (Christmas is pre-loaded, 15 Dec to 5 Jan every year). Eid dates are estimates: adjust after the moon sighting.
- Custom-effect code runs on your public site. Only paste code you trust.
- Logo: replace `static/logo.png` with your logo, or paste a link in Admin > Page text > Logo image.

## Run locally
    pip install -r requirements-dev.txt
    python app.py        # uses an in-memory database; sign-in codes print in the terminal
