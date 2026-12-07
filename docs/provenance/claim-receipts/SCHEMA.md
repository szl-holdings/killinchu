# OSINT Claim Receipts — Schema v1 (szl.osint.claimreceipt/v1)

**Status: PROPOSE-ONLY draft.** Every analytic claim extracted from the
killinchu-osint-corpus emits a receipt binding the claim to its source
artifacts by sha256, so an auditor can re-derive the claim from the pinned
corpus bytes without trusting the analyst. This is the estate's evidence-grade
OSINT move: provenance-native claims over signed receipts, aligned with the
Khipu/DSSE receipt chain and Babel-Street-class claim-to-source discipline
(round-6 leader pack, domain 6).

## Envelope

```json
{
  "schema": "szl.osint.claimreceipt/v1",
  "claim": {
    "id": "CR-<16hex of canonical (seq, item_id)>",
    "text": "...",
    "extraction_class": "mechanical_summary_head | analyst | model_generated",
    "extraction_disclosure": "how the text was derived; analyst/model classes MUST disclose model + prompt sha",
    "stream": "counter-uas | advisories | geopolitical | naval | procurement",
    "vertical": "...",
    "confidence_inputs": {"tavily_score": 0.0, "source_weight": 0.0}
  },
  "source_bindings": [
    {
      "kind": "corpus_item",
      "item_id": "<prov_hash[:16] as ingested>",
      "url": "...",
      "host": "...",
      "published": "...",
      "ingest_ts": "...",
      "item_prov_hash": "<as ingested>",
      "item_prov_hash_recomputed_match": true,
      "corpus_file": "corpus/<stream>.json",
      "corpus_file_sha256": "<recomputed sha256 of the fetched bytes>"
    }
  ],
  "verification": {
    "artifact_available": true,
    "verify_procedure": "1) fetch corpus_file at its pinned commit; 2) sha256 the bytes and compare corpus_file_sha256; 3) locate item_id; 4) re-derive claim text (mechanical class: summary head); 5) compare",
    "honesty": "UNSIGNED | DSSE_SIGNED",
    "signatures": []
  },
  "emitted_at": "ISO-8601Z",
  "receipt_sha256": "sha256 of the canonical JSON of the receipt WITHOUT the receipt_sha256 field"
}
```

## Rules (fail-closed, never fabricated)

1. A claim with zero source bindings is invalid by construction.
2. corpus_file_sha256 is ALWAYS recomputed from fetched bytes, never copied
   from metadata. The v1 sample discloses that the upstream prov_hash
   formula was not reproduced by our recompute (6 candidate formulas tried);
   the binding therefore rests on the independent byte-level sha256 plus the
   verbatim ingested fields, and item_prov_hash_recomputed_match stays false
   until the formula is documented upstream.
3. honesty mirrors the DSSE signer convention: UNSIGNED with empty
   signatures[] is disclosed, never faked.
4. Analyst-class claims carry the same envelope; the disclosure field is
   mandatory and cites model + prompt sha where applicable.
5. Canonical JSON for hashing: sorted keys, no spaces, UTF-8, ensure_ascii
   false.

## Sample

sample-claims-10.json — 10 receipts, 2 per stream, built 2026-12-06 against
the live public corpus (extraction_class=mechanical_summary_head, disclosed).

## Reference implementation

tools/claim_receipts.py (builder + verifier, stdlib only).

Merge is owner-gated per estate doctrine. Draft PR, no force, no admin.
