---
title: Killinchu
emoji: 🛰️
thumbnail: "https://huggingface.co/spaces/SZLHOLDINGS/killinchu/resolve/main/static/og-card.png"
colorFrom: gray
colorTo: indigo
sdk: docker
app_port: 7860
pinned: true
license: apache-2.0
source_repo: https://github.com/szl-holdings/killinchu
short_description: Governed autonomous-systems command surface
tags:
  - doctrine-v11
  - defense
  - drone-intelligence
  - counter-uas
  - szl-holdings
  - agentic-ai
  - dsse
  - slsa-l1
  - apache-2.0
ecosystem-stage: "operational"
fullWidth: true
header: mini
datasets: [SZLHOLDINGS/killinchu-osint-corpus, SZLHOLDINGS/szl-lake]
---

**Killinchu: the estate's OSINT and evidence-collection organ — gathering, hashing, and receipting external observations.**

Demo: https://a-11-oy.com · Verify in 60s: `git clone https://github.com/szl-holdings/killinchu && cd killinchu && python -m pytest -q`

# Killinchu

Evidence workspace for aviation, maritime and public-web observations. Each record carries its source identity and a receipt you can inspect.

| | |
|---|---|
| **Artifact** | Governed command application and source |
| **Status** | Research demonstration; capability-specific evidence required; not certified |
| **Organization** | [SZL Holdings](https://huggingface.co/SZLHOLDINGS) · [GitHub](https://github.com/szl-holdings) |

[Source](https://github.com/szl-holdings/killinchu) · [Pinned build](https://github.com/szl-holdings/killinchu/tree/9ff57c0e77e904835d77d0a5076846babf98a8ad) · [Archive dataset](https://huggingface.co/datasets/SZLHOLDINGS/killinchu-osint-corpus)

## What it does

- Ingests public ADS-B, AIS and public-web reports into an append-only archive.
- Hashes each observation and records its source and rights terms.
- Lets an operator inspect the receipt chain behind any record.

## Scope and data boundary

Killinchu gathers, hashes, and receipts external observations and provides a workspace for aviation, maritime, and public-web observations. Sensor broadcasts and public-web reports remain unverified claims. Clinical scope and acceptance of patient data, PHI, or clinical records are UNKNOWN; the excerpt does not establish that killinchu is non-clinical.

## Before you use it

- Sensor broadcasts and public-web reports remain unverified claims. Check current source identity and evidence before use.
- Physical controls are never exercised by this Space.
- Receipt integrity and signing state do not establish factual accuracy, measurement or production readiness.

## What this is NOT

- Sensor broadcasts and public-web reports remain unverified claims; current source identity and evidence must be checked before use.
- Physical effectors remain operator-owned and require separate customer authorization and hardware integration.
- Receipt integrity and signing state do not establish factual accuracy, measurement, or production readiness.
- Verification proves integrity and origin, never accuracy or performance.

## Reproduce

Use the verification command above in a prepared environment. Record the source revision and test results together. Run time depends on the environment.

Full technical documentation and historical evidence live in the [archived README](https://github.com/szl-holdings/killinchu/blob/89ab101998237727a33e17cdd9c51f62f1d7b1b6/README.md).

A verified signature links a record to a signing key. A matching hash checks the bytes against a trusted reference. Neither establishes factual accuracy or grants permission to act.
