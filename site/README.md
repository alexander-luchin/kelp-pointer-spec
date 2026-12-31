# KELP public site

Static research site for `kelp-pointer.com`, built with Astro.

## Stack

- Astro 7, static output;
- plain CSS, no UI framework and no client-side JavaScript;
- Markdown/MDX-ready content;
- no analytics, no cookies, no backend.

## Requirements

- Node.js 22.23.4 or newer (Node 24 LTS is used in CI).

## Development

```bash
cd site
npm install
npm run dev
```

Open the local URL printed by Astro.

## Build

```bash
npm run build
npm run preview
```

The production output is written to `site/dist/`.

## Content rules

- The source of truth for definitions is `../anchor.md`.
- Do not duplicate normative definitions unless a page explicitly labels them as orientation.
- Distinguish:

  - **formalized in Lean**;
  - **checked by the validator**;
  - **proposed in an article**.

- Do not claim production readiness, universal losslessness, or absence of hallucinations.
- Keep known limitations visible.

## Pages

```text
/             Home
/model/       Model overview
/validator/   Validator and coverage
/formal/      Lean formalization
/papers/      Articles and citation
/about/       Project status and contact
```

Future pages: `/evidence/`, `/roadmap/`, `/faq/`, `/glossary/`, `/cite/`, `/privacy/`, `/license/`.

## Deployment

Deployment workflow, custom-domain DNS, and hosting are not configured yet.

The domain `kelp-pointer.com` is registered at REG.RU and currently points to the REG.RU parking page.

When adding a GitHub Actions workflow for this repository, remember that the repository uses the SHA-256 Git object format:

```yaml
env:
  GIT_DEFAULT_HASH: sha256
```
