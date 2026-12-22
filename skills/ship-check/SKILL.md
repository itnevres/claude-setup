---
name: ship-check
description: Use before shipping or deploying a web app (especially one built by Claude or vibe-coded), or when the user asks for a pre-deploy, security, performance, accessibility, privacy or launch-polish audit. Runs one checklist across security, performance, launch polish, deploy safety, observability, accessibility and privacy, and reports pass/fail per item with file:line evidence.
---

# Ship check

Audit the app against the seven lists below. Read the code; do not assume. For each item report `pass`, `fail` or `n/a`, with `file:line` evidence on every fail. Fix only when the user says so.

Source: four reels (#68, #69, #107, #145 in the Notion "Claude" table), digested 2026-12-13. Items are the reels' own list. They are common practice, not Anthropic doc claims; the reels' numbers (for example "90% of latency", "slow at 1,000 users") were not verified and are left out.

For large apps, offload the sweep: a Haiku subagent per list (`model: "haiku"`), then check its fail items yourself.

## 1. Security

1. Misused dynamic conditions in ORM or query code (user input shaped into where/filter clauses; unparameterized SQL).
2. Bloated API responses: endpoints return only the fields the UI needs.
3. Server-side URL fetch: the backend fetches only allowlisted hosts (no SSRF to internal addresses).
4. Stored XSS: user content is escaped or sanitized on output.
5. CORS: `Access-Control-Allow-Origin` lists specific domains, not `*`.
6. Access control: every user-data route checks the session user against the record owner.
7. Password reset links expire (for example 30 minutes) and are single use.
8. Rate limiting on login and other sensitive endpoints.
9. Error pages are generic; no stack traces reach the user.
10. No secrets in the repo or client bundle. Run `gitleaks` if installed.

## 2. Performance

1. JSON responses compressed (gzip or brotli).
2. Database writes batched, not row by row in a loop.
3. No single slow dependency on the critical path; calls that can run in parallel do.
4. Optimistic UI updates where a failed write can be rolled back.
5. Pages that do not change per visitor are statically hosted or cached, not rebuilt per request.
6. Indexes on columns used in high-traffic queries only (each index slows writes). Check with `EXPLAIN ANALYZE`.
7. JS bundle size sane; source maps not exposed in production.

## 3. Launch polish

- Custom domain, not `vercel.app` preview URL.
- Real page titles, meta descriptions, canonical URLs, favicon, Open Graph image.
- Custom 404, real loading, empty and error states.
- One `H1` per page, alt text on images, `sitemap.xml`.
- No console errors or leftover `console.log`.
- Mobile and tablet layouts work; spacing, fonts and borders are consistent; no dead buttons or links.

## 4. Deploy safety

- Logging and alerts on failure spikes.
- Rollback path (blue-green or previous release one command away).
- Tests and build pass on the exact commit to deploy.

## 5. Observability and launch services (reel #178; generic, not Claude-specific)

Check the app has an answer for each gap. Suggest the example service only if the user has none; never sign up for one.

- Error tracking: unhandled errors reach a dashboard (example: Sentry).
- Transactional email deliverability: SPF, DKIM and DMARC set for the sending domain (example: Resend).
- Rate limits that survive restarts and multiple instances, not an in-memory counter (example: Upstash).
- Background jobs run outside the request cycle, with retries (example: Trigger.dev).
- Product analytics or session replay, with privacy notice and consent if users are in regulated regions (example: PostHog).

## 6. Accessibility (reel #216; WCAG 2.2 AA basics)

1. Text contrast at least 4.5:1 (3:1 for large text, icons and control borders).
2. Everything works by keyboard: logical tab order, visible focus, no traps; dialogs close on Escape and return focus.
3. Every input has a real `<label>`. Errors are text, linked with `aria-describedby`, and not signalled by color alone.
4. Icon-only buttons have an accessible name. Clickable things are `<button>` or `<a>`, not `<div>`.
5. Tap targets at least 24×24 px; aim for 44×44 on touch.
6. `prefers-reduced-motion` turns off non-essential motion.
7. `<html lang>` set, headings in order, landmarks present; status changes use a live region.

Code review alone cannot pass items 1 and 2. With a running app, tab through the main flow and measure contrast; without one, report them as not checked.

## 7. Privacy and cookies (reel #216)

1. List what the app collects and every third party that receives it: analytics, fonts, embeds, error tracking, email, AI APIs. The code is the source, not the privacy page.
2. A privacy page exists, is linked from the footer and from sign-up, and matches that list.
3. Non-essential cookies and trackers load only after consent where the audience needs it (EU/UK), and "reject" is as easy as "accept".
4. Users can delete their account and data, or the page says how to ask.
5. No personal data in URLs, logs or analytics events.

Report gaps, not legal conclusions: never say the app "is GDPR compliant". Ask which regions it serves if unknown, and suggest a lawyer for health, financial or children's data.

## Optional per-repo tools (reel #147; real OSS, install only if the user wants)

`gitleaks` (secrets), `knip` (unused code), `jscpd` (duplicates), `osv-scanner` (vulnerable dependencies), `lefthook` (git hooks). Never install without asking.

## Report

Caveman-short. Fails first, grouped by list, each with `file:line` and a one-line fix. End with counts: pass / fail / n/a. Say what you could not check (no running app, no database access).
