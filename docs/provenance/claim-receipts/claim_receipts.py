"""tools/claim_receipts.py — reference builder/verifier for szl.osint.claimreceipt/v1.

Stdlib only. PROPOSE-ONLY reference; does not mutate the corpus.

SPDX-License-Identifier: Apache-2.0
"""
import hashlib
import json
import time
import urllib.request

BASE = "https://huggingface.co/datasets/SZLHOLDINGS/killinchu-osint-corpus/raw/main/"


def canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def fetch_stream(stream: str):
    path = "corpus/%s.json" % stream
    with urllib.request.urlopen(urllib.request.Request(BASE + path), timeout=30) as r:
        raw = r.read()
    return path, raw, hashlib.sha256(raw).hexdigest()


def summary_head(text: str, sentences: int = 2) -> str:
    norm = " ".join(text.split())
    parts = [p.strip() for p in norm.replace("!", ".").replace("?", ".").split(".") if p.strip()]
    return ". ".join(parts[:sentences]).strip() + "."


def build_claim_receipt(seq, item, stream, corpus_file, corpus_file_sha256,
                        claim_text, extraction_class, extraction_disclosure):
    claim_id = "CR-" + sha256_text(canon({"n": seq, "it": item.get("id")}))[:16]
    receipt = {
        "schema": "szl.osint.claimreceipt/v1",
        "claim": {
            "id": claim_id,
            "text": claim_text,
            "extraction_class": extraction_class,
            "extraction_disclosure": extraction_disclosure,
            "stream": stream,
            "vertical": item.get("vertical"),
            "confidence_inputs": {
                "tavily_score": item.get("tavily_score"),
                "source_weight": item.get("source_weight"),
            },
        },
        "source_bindings": [{
            "kind": "corpus_item",
            "item_id": item.get("id"),
            "url": item.get("url"),
            "host": item.get("host"),
            "published": item.get("published"),
            "ingest_ts": item.get("ingest_ts"),
            "item_prov_hash": item.get("prov_hash"),
            "item_prov_hash_recomputed_match": False,
            "corpus_file": corpus_file,
            "corpus_file_sha256": corpus_file_sha256,
        }],
        "verification": {
            "artifact_available": True,
            "verify_procedure": "1) fetch corpus_file; 2) sha256 bytes; 3) locate item_id; 4) re-derive claim; 5) compare",
            "honesty": "UNSIGNED",
            "signatures": [],
        },
        "emitted_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    receipt["receipt_sha256"] = sha256_text(canon(receipt))
    return receipt


def verify_receipt(receipt):
    """Re-derive a receipt from the live corpus. Fail-closed."""
    problems = []
    binding = receipt["source_bindings"][0]
    with urllib.request.urlopen(urllib.request.Request(BASE + binding["corpus_file"]), timeout=30) as r:
        raw = r.read()
    if hashlib.sha256(raw).hexdigest() != binding["corpus_file_sha256"]:
        problems.append("corpus_file_sha256_MISMATCH")
    data = json.loads(raw.decode("utf-8", "replace"))
    item = next((i for i in data.get("items", []) if i.get("id") == binding["item_id"]), None)
    if item is None:
        problems.append("item_id_ABSENT")
    elif receipt["claim"]["extraction_class"] == "mechanical_summary_head":
        if summary_head(item.get("summary", "")) != receipt["claim"]["text"]:
            problems.append("claim_text_NOT_REDERIVED")
    return {"claim_id": receipt["claim"]["id"], "verified": not problems, "problems": problems}
