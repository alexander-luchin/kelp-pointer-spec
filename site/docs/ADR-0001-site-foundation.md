# ADR-0001: Public research site foundation

- Status: accepted
- Date: 2026-12-31
- Scope: `kelp-pointer.com`

## Context

KELP has a public repository, an anchor/specification, Lean formalization,
validator, and article drafts. The project needs a public research portal that
separates:

- what is proposed;
- what is formalized in Lean;
- what is checked by the executable validator;
- what remains open.

The domain `kelp-pointer.com` is registered at REG.RU and currently points to
its parking page. The site must remain cheap to host, fast, accessible, and
easy to audit.

## Decision

1. Build the site as a static Astro project in `site/` inside this repository.
2. Use plain CSS and no client-side application framework.
3. Keep the source of truth in the repository: link or generate from
   `anchor.md`, `formal/Formal.lean`, `validator/`, and the articles.
4. Use English as the primary language. Russian is a planned full translation,
   not machine translation.
5. Deploy without a backend. No forms, no accounts, no cookies, no analytics.
6. Decide hosting later between GitHub Pages and Cloudflare Pages; the site
   build is independent of that decision.
7. Add custom-domain DNS only after the first production build works.

## Consequences

- The site is versioned with the specification and releases.
- A site build can run in CI without a server.
- The repository uses SHA-256 Git object format, so every checkout in a site
  workflow must set `GIT_DEFAULT_HASH: sha256`.
- A future blog or interactive validator may require a separate decision; they
  are not part of this foundation.
- The site can launch before the domain is migrated from parking.

## Open items

- Choose hosting: GitHub Pages or Cloudflare Pages.
- Configure DNS at REG.RU.
- Add HTTPS and `www` redirect.
- Add Russian pages.
- Add `/evidence/`, `/roadmap/`, `/faq/`, `/glossary/`, `/cite/`.
- Add privacy/license pages.
- Add deploy and preview workflows.
