# What to build with the killinchu live intel archive

Companion page to the [dataset card](./README.md). Everything here inherits the card's honesty boundaries: records are third-party claims or broadcast self-reports, positions and reports can be spoofed, delayed, incomplete, or wrong, and no proven or verified claim is made about any item.

The archive is append-only and content-addressed. Each row is `{schema, id, ts, source, kind, payload}`, written as one NDJSON shard per UTC day, with three stream kinds: `adsb-aircraft`, `ais-vessel`, and `osint-item`. The viewer-safe configuration is the `archive_manifest`: one row per immutable raw shard, exposing path, byte count, Git blob hash, rights state, and training eligibility.

## 1. Aggregate movement studies

Rows are coarsened to grid cells and carry rotating, secret-keyed HMAC pseudonyms, deduplicated by pseudonym, UTC hour, and cell. That makes the archive directly useful for aggregate questions: traffic density by hour and cell, diurnal and seasonal patterns, presence and flow studies over a region and time window.

The same design choice is a boundary: rotating pseudonyms mean you cannot follow one aircraft or vessel across sessions, and the archive does not become a tracking dataset. That is intentional. Studies that need persistent identity per craft are out of scope by design, not by omission.

## 2. Claim timelines for OSINT research

`osint-item` records are normalized public-web claims that preserve their source URL and host. That supports publication-timeline work in the style of open-source investigation workflows: when a claim first appears in the archived feed, on which hosts, and how the wording propagates.

The archive is evidence of publication, not of fact. A claim being present, repeated, or re-observed does not corroborate it. Use it to document what was claimed and when, never to assert what is true.

## 3. Reproducible evidence snapshots

Rows are SHA-256 content addresses and shards are immutable and append-only. You can ask: what did the stream say at time T, and can I re-derive that answer later from the same bytes? That supports reproducible research audits and after-action reviews over the archived window.

Honesty note: `id` and `prov_hash` are content addresses for deduplication and integrity. They are not a DSSE / Ed25519 signature, and re-observation does not imply independent corroboration.

## 4. A publishable pattern for messy append-only data

Historical shards contain schema drift, and mixing numbers and strings in fields such as `alt_baro` breaks strict dataset loaders. Instead of coercing the raw NDJSON into one table, the archive publishes a homogeneous manifest (one row per shard) and leaves the raw shards untouched. If you publish append-only streams with evolving schemas, this viewer-safe manifest pattern is a reusable repair that does not rewrite history.

## 5. A rights-aware governance reference

Every manifest row carries a rights state, and every raw row stays `training_eligible: false` until row-level rights and privacy admission are established. The archive is a working example of publishing mixed-license, mixed-source data without hand-waving the rights: source-specific terms are declared per stream kind in [LICENSE.md](./LICENSE.md), and nothing is silently admitted to training.

## What this archive cannot do

- It cannot verify truth. No proven or verified claim is made about any record.
- It cannot track individuals or craft across sessions; pseudonyms rotate by design.
- It cannot be used as a training corpus until row-level rights and privacy admission is established; raw rows are `training_eligible: false`.
- It does not expose legacy pre-v2 rows through the public API; historical backing shards are not rewritten.

## Attribution quick reference

- `adsb-aircraft` records originate from [adsb.lol](https://adsb.lol/) under the [Open Data Commons Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
- `ais-vessel` records originate from [Fintraffic Digitraffic](https://www.digitraffic.fi/) under [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/). Attribution: Fintraffic / digitraffic.fi. The archive is a transformed, coarsened projection.
- `osint-item` rights remain with the original publishers; inclusion here does not grant additional reuse rights.

The Apache-2.0 license for Killinchu's software and projection code does not relicense the third-party records in this dataset.

Governed asset of the SZL Holdings estate. Source of truth: [github.com/szl-holdings/killinchu](https://github.com/szl-holdings/killinchu).
