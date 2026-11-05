# Fixture provenance

- `pump-idl.json`: machine-readable subset of the [official Pump program IDL at commit 639b87f](https://github.com/pump-fun/pump-public-docs/blob/639b87fb45c3adeffa6f7c4a1bf0cb85e392bf22/idl/pump.json). The suite uses the published program ID, instruction account order and event layouts.
- `pump10-opening.json`: the first three result transactions, unmodified apart from JSON serialization, from the existing archive at `outputs/market-knowledge-base/raw/helius-pilot/pump10-first-page.json`. The outer archived receipt timestamp is preserved. The source cursor describes the original first page, not these three fixtures; no coverage inference should be made from it.
- Source response SHA-256: `63b184128565a1ab5b389f41715fb11cbfc1aeff4a02a4d6197e11feb77f2237`.
- Extracted fixture SHA-256: `de5abb09086ddffd41e028a97eec21ee8ad42b5c021b70904d9419df68fcb475`.

The archived launch report is `outputs/buyer-signal-research/source-snapshots/launch-study/pump10-investigation.md`. Its two outside-buy fee-inclusive amounts reconcile to the CPI trade quote plus protocol and creator fees. The archived creator amount differs by 2,402,387 lamports from the same calculation. The fixture's System CPI transfers corroborate the decoded amounts; rent top-ups and unrelated transfers are excluded. No ownership, bundle execution or overall creator profit is inferred.

- `live-v3.json`: two raw finalized transactions captured in the live smoke cohort, one `buy_exact_quote_in_v3` and one `sell_v3`. Each wrapper records the source receipt and verified launch fields. Transaction signatures identify the original raw Helius evidence. SHA-256: `5f062a81808af9331cacaec0cf18e30f7156cd1312b1119094f7bdb6d0979b83`.
