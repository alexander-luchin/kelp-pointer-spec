# Zenodo upload plan

Prepared 2027-01-01. DOI records themselves are created in Zenodo; this
repository contains the files and metadata to publish them.

## Recommended identity

- Author: **Luchin, Alexander**.
- ORCID: `https://orcid.org/0009-0006-8972-0945`.
- Affiliation: **Independent researcher** (recommended; see alternatives below).
- Publication date: **2027-01-01**.
- Article version: **1.0**.
- Repository version: **0.1.0**, tag `v0.1.0`.
- Article license: **CC-BY-4.0**.
- Repository license: **Apache-2.0** for code; **CC-BY-4.0** for specification,
  articles, and documentation.

### Affiliation options

1. `Independent researcher` — recommended: honest, does not invent an
   institution, consistent with the site and ORCID.
2. `KELP research project` — project-level identity; acceptable, but not an
   employer or a formal organization.
3. A real university, laboratory, or company, if one actually supports the
   work.
4. Leave the field empty if the journal/Zenodo allows it.

Do not use an institution that did not employ or host the work. If the journal
asks for an "organization", ask the editorial office whether
`Independent researcher` is acceptable.

## Article DOI

Create a **separate manual Zenodo record** for the article. Do not use the
GitHub integration for this record: it would archive the whole repository.

Files to upload:

- `article-01.1.pdf`;
- `article-01.1-2027-01-01.zip` (PDF + Markdown + DOCX).

UI fields:

```text
Resource type: Publication → Preprint
Title: KELP. Часть 1. Задача сохранения эпистемического состояния
       и постановка проблемы
Creator: Luchin, Alexander
ORCID: https://orcid.org/0009-0006-8972-0945
Affiliation: Independent researcher
Publication date: 2027-01-01
Version: 1.0
Language: Russian
License: CC-BY-4.0
```

Copy the description and keywords from `article-01.1.json` or
`article-01.1.md`. Publish and copy the article DOI.

## Repository DOI

After the article DOI exists:

1. In Zenodo, open **Settings → GitHub** and connect the GitHub account.
2. Enable the repository `alexander-luchin/kelp-pointer-spec`.
3. Update `.zenodo.json` and `CITATION.cff` with the article DOI and commit.
4. Create a GitHub Release with tag `v0.1.0` and title
   `KELP: Knowledge Epistemic Lossless Pointer`.
5. Zenodo will archive the release and mint the repository DOI (version DOI
   plus concept DOI).

Use the **concept DOI** for "the KELP repository in general"; use the version
DOI for the exact `v0.1.0` release.

After both DOIs are issued, update:

- `CITATION.cff` (repository DOI and article DOI);
- `zenodo/article-01.1.json` related identifiers;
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
