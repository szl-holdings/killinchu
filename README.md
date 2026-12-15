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
short_description: Evidence workspace for air, sea and public-web observations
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

## Before you use it

- Sensor broadcasts and public-web reports remain unverified claims. Check current source identity and evidence before use.
- Physical effectors remain operator-owned and require separate customer authorization and hardware integration.
- Receipt integrity and signing state do not establish factual accuracy, measurement or production readiness.

## Reproduce

~~~bash
git clone https://github.com/szl-holdings/killinchu && cd killinchu && python -m pytest -q
~~~

Full technical documentation and historical evidence live in the [repository README](https://github.com/szl-holdings/killinchu/blob/9ff57c0e77e904835d77d0a5076846babf98a8ad/README.md).

A signature or receipt proves integrity and origin. It does not prove accuracy, safety, performance, compliance or authorization.
