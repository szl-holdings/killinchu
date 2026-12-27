import json
from pathlib import Path
from types import SimpleNamespace

import pytest

# The publisher runs in its own pinned environment (activate-intel-archive.yml);
# the base gate's minimal install does not carry huggingface_hub, so skip
# honestly there instead of failing collection.
pytest.importorskip("huggingface_hub", reason="publisher env not installed in base CI")

import killinchu_intel_archive_publish as publisher


class FakeApi:
    def dataset_info(self, repo_id, files_metadata=False, revision=None):
        assert repo_id == publisher.REPO_ID
        if not files_metadata:
            assert revision is None
            return SimpleNamespace(sha="a" * 40)
        assert revision == "a" * 40
        return SimpleNamespace(
            sha="a" * 40,
            siblings=[
                SimpleNamespace(
                    rfilename="README.md", size=10, blob_id="card"
                ),
                SimpleNamespace(
                    rfilename="intel/2026-07-30.ndjson",
                    size=123,
                    blob_id="b" * 40,
                ),
            ],
        )


class FakeCommitAdd:
    def __init__(self, *, path_in_repo, path_or_fileobj):
        self.path_in_repo = path_in_repo
        self.path_or_fileobj = path_or_fileobj


class PublishingApi(FakeApi):
    def __init__(self, *, commit_revision="d" * 40, create_error=None, recovery="e" * 40):
        self.commit_revision = commit_revision
        self.create_error = create_error
        self.recovery = recovery
        self.create_calls = 0
        self.uploaded = {}

    def dataset_info(self, repo_id, files_metadata=False, revision=None):
        if files_metadata:
            return super().dataset_info(
                repo_id, files_metadata=True, revision=revision
            )
        assert repo_id == publisher.REPO_ID
        assert revision is None
        return SimpleNamespace(sha=self.recovery if self.create_calls else "a" * 40)

    def create_commit(
        self, *, repo_id, repo_type, operations, commit_message, revision, parent_commit
    ):
        assert repo_id == publisher.REPO_ID
        assert repo_type == "dataset"
        assert commit_message.startswith("Bind archive snapshot to killinchu ")
        assert revision == publisher.DEFAULT_BRANCH
        assert parent_commit == "a" * 40
        self.create_calls += 1
        self.uploaded = {
            operation.path_in_repo: operation.path_or_fileobj.getvalue()
            for operation in operations
        }
        if self.create_error is not None:
            raise self.create_error
        return SimpleNamespace(oid=self.commit_revision)


class FakeResponse:
    def __init__(
        self,
        payload,
        *,
        status=200,
        chunk_size=None,
        read_error=None,
        read_error_after=None,
    ):
        self.payload = payload
        self.status = status
        self.chunk_size = chunk_size
        self.read_error = read_error
        self.read_error_after = read_error_after
        self.offset = 0

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def read(self, size):
        if self.read_error is not None and (
            self.read_error_after is None or self.offset >= self.read_error_after
        ):
            raise self.read_error
        requested = size if self.chunk_size is None else min(size, self.chunk_size)
        end = min(len(self.payload), self.offset + requested)
        chunk = self.payload[self.offset:end]
        self.offset = end
        return chunk


def github_ref_payload(
    revision="c" * 40,
    *,
    ref="refs/heads/main",
    object_type="commit",
):
    return json.dumps(
        {
            "ref": ref,
            "object": {
                "type": object_type,
                "sha": revision,
            },
        }
    ).encode()


def tip_sequence(*revisions):
    remaining = list(revisions)

    def read_tip(**kwargs):
        assert kwargs["token"] == "github-read-token"
        assert kwargs["api_url"] == "https://api.github.test"
        assert kwargs["repository"] == publisher.SOURCE_REPOSITORY
        assert kwargs["timeout_seconds"] == publisher.GITHUB_TIMEOUT_SECONDS
        return remaining.pop(0)

    return read_tip


def install_hf_mocks(monkeypatch, tmp_path, api):
    monkeypatch.setattr(publisher, "CommitOperationAdd", FakeCommitAdd)
    existing = tmp_path / "existing-provenance.json"
    existing.write_text("{}\n", encoding="utf-8")

    def download(*, filename, revision, **_kwargs):
        if revision == "a" * 40:
            assert filename == "DATASET_PROVENANCE.json"
            return str(existing)
        target = tmp_path / filename.replace("/", "-")
        target.write_bytes(api.uploaded[filename])
        return str(target)

    monkeypatch.setattr(publisher, "hf_hub_download", download)


def publish_args(tmp_path, api, tip_reader):
    return {
        "source_revision": "c" * 40,
        "token": "hf-write-token",
        "github_token": "github-read-token",
        "github_repository": publisher.SOURCE_REPOSITORY,
        "github_api_url": "https://api.github.test",
        "report_path": tmp_path / "publication.json",
        "api": api,
        "github_tip_reader": tip_reader,
    }


def test_archive_snapshot_binds_only_raw_shards():
    revision, shards = publisher.archive_snapshot(FakeApi())
    assert revision == "a" * 40
    assert shards == [
        {
            "path": "intel/2026-07-30.ndjson",
            "bytes": 123,
            "git_blob_id": "b" * 40,
            "git_blob_hash_algorithm": "sha1",
            "rights_status": "MIXED_SOURCE_ROW_LEVEL_RIGHTS_NOT_ESTABLISHED",
            "training_eligible": False,
        }
    ]


def test_payload_exposes_homogeneous_manifest_without_relicensing_raw_rows():
    payloads = publisher.build_payloads(
        source_revision="c" * 40,
        archive_revision="a" * 40,
        shards=[
            {
                "path": "intel/2026-07-30.ndjson",
                "bytes": 123,
                "git_blob_id": "b" * 40,
                "git_blob_hash_algorithm": "sha1",
                "rights_status": "MIXED_SOURCE_ROW_LEVEL_RIGHTS_NOT_ESTABLISHED",
                "training_eligible": False,
            }
        ],
    )
    assert set(payloads) == {
        "README.md",
        "LICENSE.md",
        "viewer/archive_manifest.jsonl",
        "DATASET_PROVENANCE.json",
    }
    row = json.loads(payloads["viewer/archive_manifest.jsonl"])
    provenance = json.loads(payloads["DATASET_PROVENANCE.json"])
    assert set(row) == publisher.VIEWER_ROW_FIELDS
    assert type(row["bytes"]) is int
    assert type(row["training_eligible"]) is bool
    assert all(type(row[field]) is str for field in set(row) - {"bytes", "training_eligible"})
    assert row["training_eligible"] is False
    assert provenance["license"]["blanket_training_rights"] is False
    assert provenance["claims"]["reproducible_historical_generation"] == "NOT_CLAIMED"
    assert provenance["claims"]["source_binding"] == "PRE_MUTATION_PROTECTED_MAIN_AUTHORIZED"
    assert "CURRENT" not in provenance["source"]["relation"]
    assert len(provenance["archive"]["shard_state_sha256"]) == 64
    assert "archive_manifest" in payloads["README.md"].decode("utf-8")


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("path", "intel/latest.ndjson", "invalid path"),
        ("bytes", "123", "positive integer"),
        ("bytes", True, "positive integer"),
        ("git_blob_id", "not-a-git-blob", "lowercase SHA-1"),
        ("git_blob_hash_algorithm", "sha256", "must be sha1"),
        ("rights_status", "UNKNOWN", "governed value"),
        ("training_eligible", True, "training-ineligible"),
    ],
)
def test_viewer_manifest_rejects_mixed_or_ungoverned_values(field, value, message):
    shard = {
        "path": "intel/2026-07-30.ndjson",
        "bytes": 123,
        "git_blob_id": "b" * 40,
        "git_blob_hash_algorithm": "sha1",
        "rights_status": publisher.VIEWER_RIGHTS_STATUS,
        "training_eligible": False,
    }
    shard[field] = value

    with pytest.raises(publisher.PublicationError, match=message):
        publisher.build_payloads(
            source_revision="c" * 40,
            archive_revision="a" * 40,
            shards=[shard],
        )


def test_viewer_manifest_rejects_duplicate_paths_and_sorts_rows():
    first = {
        "path": "intel/2026-07-30.ndjson",
        "bytes": 123,
        "git_blob_id": "b" * 40,
        "git_blob_hash_algorithm": "sha1",
        "rights_status": publisher.VIEWER_RIGHTS_STATUS,
        "training_eligible": False,
    }
    second = {
        **first,
        "path": "intel/2026-07-31.ndjson",
        "git_blob_id": "d" * 40,
    }
    payloads = publisher.build_payloads(
        source_revision="c" * 40,
        archive_revision="a" * 40,
        shards=[second, first],
    )
    rows = [
        json.loads(line)
        for line in payloads[publisher.VIEWER_MANIFEST_PATH].splitlines()
    ]
    assert [row["path"] for row in rows] == [first["path"], second["path"]]

    with pytest.raises(publisher.PublicationError, match="duplicate path"):
        publisher.build_payloads(
            source_revision="c" * 40,
            archive_revision="a" * 40,
            shards=[first, dict(first)],
        )


def test_unchanged_source_and_shards_are_noop_eligible():
    shards = [
        {
            "path": "intel/2026-07-30.ndjson",
            "bytes": 123,
            "git_blob_id": "b" * 40,
            "git_blob_hash_algorithm": "sha1",
            "rights_status": "MIXED_SOURCE_ROW_LEVEL_RIGHTS_NOT_ESTABLISHED",
            "training_eligible": False,
        }
    ]
    source = "c" * 40
    existing = json.dumps(
        {
            "source": {"revision": source},
            "archive": {"shard_state_sha256": publisher.shard_state_sha256(shards)},
        }
    ).encode()
    assert publisher.binding_is_current(
        existing, source_revision=source, shards=shards
    )
    assert not publisher.binding_is_current(
        existing, source_revision="d" * 40, shards=shards
    )


def test_workflow_refuses_non_main_publication_source():
    workflow = (
        Path(publisher.ROOT) / ".github/workflows/publish-intel-archive-card.yml"
    ).read_text(encoding="utf-8")
    assert "git fetch --no-tags --depth=1 origin main" in workflow
    assert "git rev-parse origin/main" in workflow


def test_activation_reauthorizes_inside_secret_step_immediately_before_mutation():
    workflow = (
        Path(publisher.ROOT) / ".github/workflows/activate-intel-archive.yml"
    ).read_text(encoding="utf-8")
    activation = workflow.split("- name: Activate and verify Space controls", 1)[1]
    read_index = activation.index("existing_secrets = api.get_space_secrets")
    guard_index = activation.index("github_request = urllib.request.Request")
    first_mutation = activation.index("api.add_space_variable")
    assert read_index < guard_index < first_mutation
    assert "GITHUB_TOKEN: ${{ github.token }}" in activation
    assert '"Authorization": f"Bearer {github_token}"' in activation
    assert "urlopen(github_request, timeout=10.0)" in activation
    assert 'r"[0-9a-f]{40}", observed_main' in activation


def test_github_tip_is_authenticated_bounded_and_strict():
    captured = {}

    def opener(request, *, timeout):
        captured["request"] = request
        captured["timeout"] = timeout
        return FakeResponse(github_ref_payload())

    revision = publisher.github_default_branch_tip(
        token="github-read-token",
        api_url="https://api.github.test",
        repository=publisher.SOURCE_REPOSITORY,
        timeout_seconds=4.5,
        opener=opener,
    )
    assert revision == "c" * 40
    assert captured["timeout"] == 4.5
    assert captured["request"].full_url.endswith(
        "/repos/szl-holdings/killinchu/git/ref/heads/main"
    )
    assert captured["request"].get_header("Authorization") == "Bearer github-read-token"


@pytest.mark.parametrize(
    "payload",
    [
        b"not-json",
        b"[]",
        github_ref_payload("short"),
        github_ref_payload("C" * 40),
        github_ref_payload(ref="refs/heads/not-main"),
        github_ref_payload(object_type="tag"),
        json.dumps({"ref": "refs/heads/main", "object": None}).encode(),
    ],
)
def test_github_tip_rejects_malformed_responses(payload):
    with pytest.raises(publisher.PublicationError):
        publisher.github_default_branch_tip(
            token="github-read-token",
            api_url="https://api.github.test",
            repository=publisher.SOURCE_REPOSITORY,
            opener=lambda _request, timeout: FakeResponse(payload),
        )


def test_github_tip_accepts_a_valid_chunked_ref_response():
    revision = publisher.github_default_branch_tip(
        token="github-read-token",
        api_url="https://api.github.test",
        repository=publisher.SOURCE_REPOSITORY,
        opener=lambda _request, timeout: FakeResponse(
            github_ref_payload(), chunk_size=3
        ),
    )
    assert revision == "c" * 40


def test_github_tip_rejects_a_chunked_response_over_the_existing_size_limit():
    with pytest.raises(publisher.PublicationError, match="exceeded the size limit"):
        publisher.github_default_branch_tip(
            token="github-read-token",
            api_url="https://api.github.test",
            repository=publisher.SOURCE_REPOSITORY,
            opener=lambda _request, timeout: FakeResponse(
                b"x" * (publisher.MAX_GITHUB_RESPONSE_BYTES + 1),
                chunk_size=1_013,
            ),
        )


def test_github_tip_rejects_http_error_without_reading_the_body():
    response = FakeResponse(github_ref_payload(), status=503)
    with pytest.raises(publisher.PublicationError, match="non-200"):
        publisher.github_default_branch_tip(
            token="github-read-token",
            api_url="https://api.github.test",
            repository=publisher.SOURCE_REPOSITORY,
            opener=lambda _request, timeout: response,
        )
    assert response.offset == 0


def test_github_tip_fails_closed_on_a_midstream_read_error():
    with pytest.raises(publisher.PublicationError, match=r"lookup failed \(OSError\)"):
        publisher.github_default_branch_tip(
            token="github-read-token",
            api_url="https://api.github.test",
            repository=publisher.SOURCE_REPOSITORY,
            opener=lambda _request, timeout: FakeResponse(
                github_ref_payload(),
                chunk_size=4,
                read_error=OSError("transport interrupted"),
                read_error_after=4,
            ),
        )


def test_tip_failure_redacts_auth():
    token = "-".join(("synthetic", "redaction", "sentinel"))

    def unavailable(_request, *, timeout):
        raise TimeoutError("transport timeout")

    with pytest.raises(publisher.PublicationError) as caught:
        publisher.github_default_branch_tip(
            token=token,
            api_url="https://api.github.test",
            repository=publisher.SOURCE_REPOSITORY,
            opener=unavailable,
        )
    assert token not in str(caught.value)


def test_pre_mutation_drift_writes_failure_without_hf_mutation(monkeypatch, tmp_path):
    api = PublishingApi()
    install_hf_mocks(monkeypatch, tmp_path, api)
    args = publish_args(tmp_path, api, tip_sequence("f" * 40))
    with pytest.raises(publisher.PublicationError, match="no longer current"):
        publisher.publish(**args)
    report = json.loads(args["report_path"].read_text(encoding="utf-8"))
    assert api.create_calls == 0
    assert report["status"] == "FAILED_BEFORE_MUTATION_STALE_SOURCE"
    assert report["mutation_outcome"] == "NOT_ENTERED"
    assert report["github_main_revision_observed"] == "f" * 40
    assert report["current_main_publication"] is False


def test_unchanged_tip_allows_commit_and_final_current_main_receipt(monkeypatch, tmp_path):
    api = PublishingApi()
    install_hf_mocks(monkeypatch, tmp_path, api)
    args = publish_args(
        tmp_path, api, tip_sequence("c" * 40, "c" * 40, "c" * 40)
    )
    report = publisher.publish(**args)
    assert api.create_calls == 1
    assert report["status"] == "PUBLISHED_AND_IMMUTABLE_READBACK_VERIFIED"
    assert report["hf_revision_after"] == "d" * 40
    assert report["current_main_publication"] is True
    assert report["source_binding"] == "EXACT_CURRENT_WRITER_REVISION"
    uploaded_provenance = json.loads(api.uploaded["DATASET_PROVENANCE.json"])
    assert uploaded_provenance["claims"]["source_binding"] != "EXACT_CURRENT_WRITER_REVISION"


def test_post_mutation_drift_preserves_revision_as_partial(monkeypatch, tmp_path):
    api = PublishingApi()
    install_hf_mocks(monkeypatch, tmp_path, api)
    args = publish_args(tmp_path, api, tip_sequence("c" * 40, "f" * 40))
    with pytest.raises(publisher.PublicationError, match="drifted"):
        publisher.publish(**args)
    report_bytes = args["report_path"].read_bytes()
    report = json.loads(report_bytes)
    assert report["status"] == "PARTIAL_AFTER_MUTATION_STALE_SOURCE"
    assert report["mutation_outcome"] == "KNOWN"
    assert report["hf_revision_observed_after_mutation"] == "d" * 40
    assert report["current_main_publication"] is False
    assert b"EXACT_CURRENT_WRITER_REVISION" not in report_bytes


def test_ambiguous_mutation_drift_preserves_observed_revision(monkeypatch, tmp_path):
    api = PublishingApi(create_error=TimeoutError("ambiguous transport"), recovery="e" * 40)
    install_hf_mocks(monkeypatch, tmp_path, api)
    args = publish_args(tmp_path, api, tip_sequence("c" * 40, "f" * 40))
    with pytest.raises(publisher.PublicationError, match="outcome is unknown"):
        publisher.publish(**args)
    report_bytes = args["report_path"].read_bytes()
    report = json.loads(report_bytes)
    assert report["status"] == "PARTIAL_AFTER_AMBIGUOUS_MUTATION_STALE_SOURCE"
    assert report["mutation_outcome"] == "UNKNOWN"
    assert report["hf_revision_observed_after_mutation"] == "e" * 40
    assert report["github_main_revision_observed"] == "f" * 40
    assert report["current_main_publication"] is False
    assert b"EXACT_CURRENT_WRITER_REVISION" not in report_bytes


def test_github_api_unavailable_before_mutation_fails_closed(monkeypatch, tmp_path):
    api = PublishingApi()
    install_hf_mocks(monkeypatch, tmp_path, api)

    def unavailable(**_kwargs):
        raise publisher.PublicationError("GitHub protected-main lookup failed (TimeoutError)")

    args = publish_args(tmp_path, api, unavailable)
    with pytest.raises(publisher.PublicationError, match="reauthorization failed"):
        publisher.publish(**args)
    report = json.loads(args["report_path"].read_text(encoding="utf-8"))
    assert api.create_calls == 0
    assert report["status"] == "FAILED_BEFORE_MUTATION"
    assert report["stage"] == "PRE_MUTATION_GITHUB_REAUTHORIZATION"
    assert report["current_main_publication"] is False


def test_source_files_are_hash_bound():
    item = publisher.source_file("datasets/killinchu-osint-corpus/LICENSE.md")
    assert item["path"].endswith("LICENSE.md")
    assert item["bytes"] == len(
        (Path(publisher.ROOT) / item["path"]).read_bytes().replace(b"\r\n", b"\n")
    )
    assert len(item["sha256"]) == 64


def test_archive_snapshot_reads_metadata_at_the_observed_tip():
    class AdvancingApi(FakeApi):
        def __init__(self):
            self.calls = []
            self.tip = "a" * 40

        def dataset_info(self, repo_id, files_metadata=False, revision=None):
            self.calls.append((files_metadata, revision))
            if not files_metadata:
                observed = self.tip
                self.tip = "e" * 40
                return SimpleNamespace(sha=observed)
            return super().dataset_info(
                repo_id, files_metadata=files_metadata, revision=revision
            )

    api = AdvancingApi()
    revision, shards = publisher.archive_snapshot(api)
    assert api.calls == [(False, None), (True, "a" * 40)]
    assert revision == "a" * 40
    assert shards[0]["bytes"] == 123


@pytest.mark.parametrize("returned_revision", ["f" * 40, None, "A" * 40])
def test_archive_snapshot_rejects_metadata_from_a_different_revision(returned_revision):
    class MismatchedApi(FakeApi):
        def dataset_info(self, repo_id, files_metadata=False, revision=None):
            info = super().dataset_info(
                repo_id, files_metadata=files_metadata, revision=revision
            )
            if files_metadata:
                info.sha = returned_revision
            return info

    with pytest.raises(publisher.PublicationError, match="observed revision"):
        publisher.archive_snapshot(MismatchedApi())


@pytest.mark.parametrize("observed_revision", ["main", None, "A" * 40])
def test_archive_snapshot_rejects_nonimmutable_tip_before_metadata_read(observed_revision):
    class InvalidTipApi:
        def dataset_info(self, repo_id, **kwargs):
            assert not kwargs
            return SimpleNamespace(sha=observed_revision)

    with pytest.raises(publisher.PublicationError, match="exact lowercase"):
        publisher.archive_snapshot(InvalidTipApi())


def test_publication_pins_provenance_and_readback_revisions(monkeypatch, tmp_path):
    api = PublishingApi()
    install_hf_mocks(monkeypatch, tmp_path, api)
    original_download = publisher.hf_hub_download
    reads = []

    def download(**kwargs):
        reads.append((kwargs["filename"], kwargs["revision"]))
        return original_download(**kwargs)

    monkeypatch.setattr(publisher, "hf_hub_download", download)
    args = publish_args(
        tmp_path, api, tip_sequence("c" * 40, "c" * 40, "c" * 40)
    )
    publisher.publish(**args)
    assert reads[0] == ("DATASET_PROVENANCE.json", "a" * 40)
    assert {revision for _, revision in reads[1:]} == {"d" * 40}
    manifest = json.loads(api.uploaded[publisher.VIEWER_MANIFEST_PATH])
    assert manifest["observed_archive_revision"] == "a" * 40


@pytest.mark.parametrize("http_status", [409, 412])
def test_competing_writer_rejects_stale_parent_without_retry_or_overwrite(
    monkeypatch, tmp_path, http_status
):
    class CompetingWriterApi(PublishingApi):
        def __init__(self):
            super().__init__()
            self.raw_shard = b"original-row\n"

        def create_commit(self, **kwargs):
            self.create_calls += 1
            assert kwargs["parent_commit"] == "a" * 40
            assert kwargs["revision"] == publisher.DEFAULT_BRANCH
            # A distinct writer grows the archive between our read and commit.
            self.raw_shard += b"competing-writer-row\n"
            self.recovery = "e" * 40
            response = SimpleNamespace(
                status_code=http_status, headers={}, request=None
            )
            raise publisher.HfHubHTTPError(
                "synthetic parent mismatch", response=response
            )

    api = CompetingWriterApi()
    install_hf_mocks(monkeypatch, tmp_path, api)
    args = publish_args(tmp_path, api, tip_sequence("c" * 40))
    with pytest.raises(publisher.PublicationError, match="conflict.*without retry"):
        publisher.publish(**args)
    report = json.loads(args["report_path"].read_text(encoding="utf-8"))
    assert api.create_calls == 1
    assert api.uploaded == {}
    assert api.raw_shard == b"original-row\ncompeting-writer-row\n"
    assert report["status"] == "REJECTED_HF_PARENT_CONFLICT"
    assert report["mutation_outcome"] == "REJECTED"
    assert report["expected_parent_revision"] == "a" * 40
    assert report["hf_revision_observed_after_rejection"] == "e" * 40
    assert report["current_main_publication"] is False


def test_other_hf_http_errors_preserve_ambiguous_mutation_evidence(monkeypatch, tmp_path):
    response = SimpleNamespace(status_code=503, headers={}, request=None)
    api = PublishingApi(
        create_error=publisher.HfHubHTTPError(
            "synthetic unavailable response", response=response
        )
    )
    install_hf_mocks(monkeypatch, tmp_path, api)
    args = publish_args(tmp_path, api, tip_sequence("c" * 40, "c" * 40))
    with pytest.raises(publisher.PublicationError, match="outcome is unknown"):
        publisher.publish(**args)
    report = json.loads(args["report_path"].read_text(encoding="utf-8"))
    assert api.create_calls == 1
    assert report["status"] == "MUTATION_OUTCOME_UNKNOWN"
    assert report["mutation_outcome"] == "UNKNOWN"
    assert report["stage"] == "HF_CREATE_COMMIT_AMBIGUOUS"


@pytest.mark.parametrize(
    "case",
    ["intact", "README.md", "LICENSE.md", "DATASET_PROVENANCE.json",
     publisher.VIEWER_MANIFEST_PATH, "moved", "missing"],
)
def test_noop_rechecks_the_immutable_binding(monkeypatch, tmp_path, case):
    """A prior source/shard match is insufficient after an independent writer."""
    api = PublishingApi()
    _, shards = publisher.archive_snapshot(api)
    before = "f" * 40
    payloads = publisher.build_payloads(
        source_revision="c" * 40, archive_revision=before, shards=shards,
    )
    if case == "DATASET_PROVENANCE.json":
        entry = json.loads(payloads[case])
        entry["license"]["blanket_training_rights"] = True
        payloads[case] = publisher.canonical_json(entry)
    elif case in payloads:
        payloads[case] += b"drift"
    if case == "moved":
        monkeypatch.setattr(publisher, "observe_hf_revision", lambda api: "e" * 40)
    seen = []

    def download(*, filename, revision, **_kwargs):
        seen.append((filename, revision))
        if filename == "LICENSE.md" and case == "missing":
            raise FileNotFoundError(filename)
        local = tmp_path / filename.replace("/", "-")
        local.write_bytes(payloads[filename])
        return str(local)

    monkeypatch.setattr(publisher, "hf_hub_download", download)
    args = publish_args(tmp_path, api, tip_sequence("c" * 40))
    if case == "intact":
        result = publisher.publish(**args)
        assert result["status"] == "ALREADY_BOUND_NO_COMMIT"
        assert set(result["files"]) == set(payloads)
        assert sorted(seen) == sorted((name, "a" * 40) for name in payloads)
    else:
        with pytest.raises(publisher.PublicationError):
            publisher.publish(**args)
        evidence = json.loads(args["report_path"].read_bytes())
        assert evidence["mutation_outcome"] == "NOT_ENTERED"
        assert evidence["stage"] == "IMMUTABLE_NOOP_READBACK"
        assert evidence["current_main_publication"] is False
    assert api.create_calls == 0
