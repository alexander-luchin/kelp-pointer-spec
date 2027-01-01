# Zenodo upload plan

Prepared 2027-01-01. The article record is published:
[10.5281/zenodo.25862695](https://doi.org/10.5281/zenodo.25862695)
(concept DOI: `10.5281/zenodo.25862694`).

The repository DOI is still pending.

## Published article identity

- Author: **Luchin, Alex**.
- ORCID: `https://orcid.org/0009-0006-8972-0945`.
- Affiliation: **KELP research project**.
- Publication date: **2027-01-01**.
- Article version: **1.0**.
- Repository version: **0.1.0**, tag `v0.1.0`.
- Article license: **CC-BY-4.0**.
- Repository license: **Apache-2.0** for code; **CC-BY-4.0** for specification,
  articles, and documentation.

### Affiliation note

The published article uses `KELP research project`. It is a project-level
identity, not a formal employer. `Independent researcher` remains a good
alternative if the article record is edited later; do not invent an institution.

## Repository DOI

The article DOI is already available and is recorded in `.zenodo.json` and
`CITATION.cff`. To obtain the repository DOI:

1. In Zenodo, open **Settings → GitHub** and connect the GitHub account.
2. Enable the repository `alexander-luchin/kelp-pointer-spec`.
3. Create a GitHub Release with tag `v0.1.0` and title
   `KELP: Knowledge Epistemic Lossless Pointer`.
4. Zenodo will archive the release and mint the repository DOI (version DOI
   plus concept DOI).

Use the **concept DOI** for "the KELP repository in general"; use the version
DOI for the exact `v0.1.0` release.

After the repository DOI is issued, update:

- `CITATION.cff` (repository DOI);
- `zenodo/README.md`;
- site `/papers/` BibTeX and status;
- root `README.md`.

## Files

| File | Purpose |
|---|---|
| `article-01.1.pdf` | PDF for the article record |
| `article-01.1-2027-01-01.zip` | Article source bundle for the record |
| `zenodo/article-01.1.json` | Article record metadata (manual UI reference) |
| `zenodo/article-01.1.md` | Human-readable metadata for copy/paste |
| `.zenodo.json` | Repository metadata for Zenodo GitHub integration |
| `CITATION.cff` | Repository citation metadata; article preferred citation |
