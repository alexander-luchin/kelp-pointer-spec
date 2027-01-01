# KELP public site

Static research site for `kelp-pointer.com`, built with Astro.

## Stack

- Astro 7, static output;
- plain CSS, no UI framework and no client-side JavaScript;
- Markdown/MDX-ready content;
- cookieless aggregate analytics via GoatCounter, no cookies, no backend.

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
/feedback/    Public feedback via GitHub Issues
/about/       Project status and contact
```

Future pages: `/evidence/`, `/roadmap/`, `/faq/`, `/glossary/`, `/cite/`, `/privacy/`, `/license/`.

## Deployment

GitHub Pages is configured through `.github/workflows/deploy-site.yml`.
In the repository settings:

1. **Settings → Pages → Build and deployment**.
2. Set **Source** to **GitHub Actions**.
3. Set **Custom domain** to `kelp-pointer.com`.
4. After DNS is verified, enable **Enforce HTTPS**.

DNS at REG.RU:

- apex `kelp-pointer.com` → A records
  `185.199.108.153`, `185.199.109.153`,
  `185.199.110.153`, `185.199.111.153`;
- `www.kelp-pointer.com` → CNAME `alexander-luchin.github.io`.

The domain is currently parked at REG.RU; the old parking A record must be
replaced with the GitHub Pages records.

When adding a GitHub Actions workflow for this repository, remember that the repository uses the SHA-256 Git object format:

```yaml
env:
  GIT_DEFAULT_HASH: sha256
```
