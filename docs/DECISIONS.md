# Decisions

This project's decisions live in the llm-wiki: `projects/skeuo-ui/decisions.md`, one page per decision, ids `SKU-D<n>`.
Add one with `~/dev/central/scripts/todo decide SKU "<title>" --body-file -`; read with `todo decision SKU-D<n>` / `todo decisions SKU`.
Commits that implement a decision cite its id, e.g. `(… SKU-D12)`.

The 12 entries that were in this file were migrated on 2026-12-14; the old-heading -> new-id map is
central `docs/plans/decision-migration-map.tsv`, and this file's earlier content is in git history.
