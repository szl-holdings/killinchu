---
license: other
license_name: mixed-source-terms
license_link: https://github.com/szl-holdings/killinchu/blob/main/datasets/killinchu-osint-corpus/LICENSE.md
pretty_name: killinchu live intel archive
tags:
  - osint
  - adsb
  - ais
  - aviation
  - maritime
  - szl-holdings
configs:
  - config_name: archive_manifest
    default: true
    data_files:
      - split: train
        path: "viewer/archive_manifest.jsonl"
---

<p><a href="https://huggingface.co/spaces/SZLHOLDINGS/szl-command-lab"><img src="https://raw.githubusercontent.com/szl-holdings/szl-brand/27d12e77fc0f9f1a0e5fae8b34adf2380d51d070/kit/logos/orbit-v2/suite/szl-icon-32.svg" alt="SZL Holdings" width="40" height="40" /></a></p>

# Killinchu intelligence archive

Inspect aviation and maritime observations and public-web claims through a homogeneous archive manifest, with source-specific rights and privacy boundaries.

**Artifact:** Dataset and append-only archive manifest · **Stage:** Third-party claims; training not admitted

[Explore in Command Lab](https://huggingface.co/spaces/SZLHOLDINGS/szl-command-lab) · [Build](https://github.com/szl-holdings/killinchu/tree/9ff57c0e77e904835d77d0a5076846babf98a8ad/datasets/killinchu-osint-corpus) · [Evidence](https://github.com/szl-holdings/killinchu/blob/9ff57c0e77e904835d77d0a5076846babf98a8ad/datasets/killinchu-osint-corpus/README.md)

## Before you use it

- Records remain third-party claims or broadcast self-reports; publication does not attest their truth.
- Mixed source terms and row-level rights/privacy admission apply. Raw manifest rows remain training\_eligible: false.
- Historical backing shards are not rewritten; legacy pre-v2 rows may contain raw identifiers.

## Why this archive

Most OSINT dumps are static, unlabeled, and rights-ambiguous. This archive is different on purpose:

- **Content-addressed at a pinned revision.** Every record id and prov_hash is a SHA-256 content address. A shard blob is immutable once the manifest pins it at a specific Hub revision; the daily shard path itself may be appended to by later commits, so always resolve records through a pinned revision rather than a moving path.
- **Rights-gated by design.** Row-level rights and privacy admission, source-specific licenses, and training_eligible: false until established. Mixed-source terms are declared, not hidden.
- **Pseudonymized at ingestion.** Rotating HMAC pseudonyms and coarsened cells protect raw identifiers in new rows.
- **Honesty boundaries in the contract.** Records are third-party claims, never attested truth. No "verified" language anywhere.

## Quickstart

```python
from datasets import load_dataset

manifest = load_dataset("SZLHOLDINGS/killinchu-osint-corpus", split="train")
print(manifest[0])
```

The default `archive_manifest` config is viewer-safe: one row per immutable raw shard with path, byte count, Git blob hash, rights state and training eligibility. Browse it in the [Dataset Viewer](https://huggingface.co/datasets/SZLHOLDINGS/killinchu-osint-corpus/viewer) or explore it live in [Command Lab](https://huggingface.co/spaces/SZLHOLDINGS/szl-command-lab) and the [Killinchu Space](https://huggingface.co/spaces/SZLHOLDINGS/killinchu).

For what can be built on top of the archive, see the [use-cases page](https://github.com/szl-holdings/killinchu/blob/main/datasets/killinchu-osint-corpus/USE_CASES.md).

## Adoption

The estate's most-downloaded public dataset: 68,000+ downloads as of 2026-12-05, all organic (the estate has run no promotion campaigns for this dataset).

Contact: stephen@szlholdings.com

<details>
<summary>Technical details and original evidence</summary>

The retained source below is exact and may contain historical observations. Its dates, use restrictions, licenses and evidence boundaries continue to apply.

<!-- SZL-PRESERVED-TECHNICAL-BODY:START -->

# killinchu — live intel archive

Append-only, content-addressed archive of the live intelligence streams the
**killinchu** demo ingests, published by SZL Holdings. The shared
`szl_hf_bucket` client writes one NDJSON shard per UTC day under
`{{ARCHIVE_PREFIX}}/`.

Each row is `{schema, id, ts, source, kind, payload}`.

## Viewer-safe contract

The default Dataset Viewer configuration is the homogeneous
`archive_manifest`, one row per immutable raw shard. It exposes path, byte
count, Git blob hash, rights state, and training eligibility. The mixed raw
NDJSON remains available under `{{ARCHIVE_PREFIX}}/*.ndjson` but is deliberately not
coerced into one table: historical shards contain schema drift, and mixing
numbers and strings in fields such as `alt_baro` breaks strict dataset loaders.

This is a usability repair, not a rewrite of append-only history. Every raw
manifest row is `training_eligible: false` until row-level rights and privacy
admission are established.

## License and attribution

This dataset is intentionally declared `license: other` because its records come
from independent upstream sources under different terms. The complete,
source-specific contract is in [LICENSE.md](./LICENSE.md).

- `kind: adsb-aircraft` (`source: adsb`) — public aircraft data from
  [adsb.lol](https://adsb.lol/), distributed by adsb.lol under the
  [Open Data Commons Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
- `kind: ais-vessel` (`source: ais`) — vessel-position data from
  [Fintraffic Digitraffic](https://www.digitraffic.fi/), licensed under
  [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/).
  Attribution: **Fintraffic / digitraffic.fi**. The archive is a transformed,
  coarsened projection; changes are identified below.
- `kind: osint-item` (`source: <vertical>`) — normalized open-web reports. Each
  record preserves its source URL and host.
  Rights remain with the original publisher; inclusion here does not grant
  additional reuse rights.

The Apache-2.0 license for Killinchu's software and projection code does **not**
relicense the third-party records in this dataset.

## Streams

- `adsb-aircraft` — rotating-pseudonym, coarsened aircraft observations.
- `ais-vessel` — rotating-pseudonym, coarsened vessel observations.
- `osint-item` — normalized public-web claims, active only when a search key is
  configured.

## Transformation notice

For new platform rows, Killinchu:

- replaces raw aircraft/vessel identifiers with rotating, secret-keyed **HMAC pseudonyms**;
- rounds positions to approximately `{{ARCHIVE_CELL}}°` cells;
- normalizes selected kinematic fields;
- adds source, observation-window, and honesty metadata;
- deduplicates by pseudonym, UTC hour, and cell.

New platform rows declare projection schema `{{PROJECTION_SCHEMA}}`. Historical
pre-v2 rows may remain in append-only shards and may contain raw platform
identifiers. The public `/osint/archive/recent` API withholds those legacy rows;
this card does not claim that historical backing shards were rewritten.

## Honesty boundary

- No "proven" or "verified" claim is made about the truth of any item.
- Every record is a **third-party CLAIM or broadcast self-report**, not attested
  truth. Positions and reports can be spoofed, delayed, incomplete, or wrong.
- `track_id` is a rotating HMAC pseudonym. The record `id` and `prov_hash` values
  are SHA-256 content addresses for deduplication and integrity, **not a DSSE / Ed25519 signature**.
- The archive is append-only and bounded; re-observation does not imply
  independent corroboration.

<!-- SZL-PRESERVED-TECHNICAL-BODY:END -->

</details>


Artwork: SZL Orbit · © 2026 SZL Holdings / Stephen Lutar · [CC BY 4.0](https://github.com/szl-holdings/szl-brand/blob/27d12e77fc0f9f1a0e5fae8b34adf2380d51d070/kit/LICENSE).

## Governance stamp

Governed asset of the SZL Holdings estate. Source of truth: [github.com/szl-holdings/killinchu](https://github.com/szl-holdings/killinchu).
Provenance and rights records (`DATASET_PROVENANCE.json`, `SZL_ESTATE_MANAGED.json`) are published in this repository.
