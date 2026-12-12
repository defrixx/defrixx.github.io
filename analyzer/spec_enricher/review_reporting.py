"""Independent, pinned documentary reports; never mutate source documents."""

from __future__ import annotations

import io
import json
import re
import uuid
import zipfile

from pydantic import Field

from .artifacts import ArtifactStore
from .catalog import canonical, digest
from .exporting import latest_output
from .runs import RunConflict, now
from .stage_contracts import Contract


class ReportExportInput(Contract):
    expected_review_revision: int = Field(ge=0)
    idempotency_key: str = Field(min_length=1, max_length=100)


def review_report(repo, project_id, run_id):
    run = repo.get(project_id, run_id)
    if run is None:
        raise LookupError("run_not_found")
    manifest = run["manifest"]
    if manifest.get("request", {}).get("mode") != "review_documents":
        raise RunConflict("document_review_mode_required")
    output = latest_output(repo, project_id, run_id, "stage.P6.output")
    if output is None:
        raise RunConflict("report_not_ready")
    catalog = latest_output(repo, project_id, run_id, "catalog.snapshot") or {}
    records = {item["id"]: item for item in catalog.get("requirements", [])}
    p2 = latest_output(repo, project_id, run_id, "stage.P2.output") or {}
    blocks = {item["id"]: item for item in p2.get("proposed_blocks", [])}
    documents = {item["id"]: item for item in manifest.get("documents", [])}

    def citation(ref):
        block = blocks.get(ref.get("block_id"))
        if not block:
            return dict(ref)
        document = documents.get(block["snapshot_id"], {})
        quote = ref.get("quote", "")
        offset = block["text"].find(quote) if quote else -1
        line = block["start_line"] + block["text"][:offset].count("\n") if offset >= 0 else block["start_line"]
        end_line = line + quote.count("\n") - int(quote.endswith("\n")) if quote else block["end_line"]
        return dict(ref, document_id=block["snapshot_id"], document_name=document.get("name"),
                    start_line=line, end_line=end_line)
    # Read immutable P6, not mutable documents or today's catalog.
    matrix = []
    for row in output.get("matrix", []):
        assessment = row.get("document", row.get("documentary_assessment", row.get("proposed", row.get("assessment"))))
        record = records.get(row["requirement_id"], {})
        clauses = assessment.get("clause_assessments", {}) if isinstance(assessment, dict) else {}
        matrix.append({"requirement_id": row["requirement_id"], "version": row.get("version"),
                       "title": record.get("title"), "statement": record.get("statement"),
                       "domain": record.get("domain"), "assessment": assessment,
                       "evidence": [citation(ref) for clause in clauses.values()
                                    for ref in clause.get("evidence", clause.get("evidence_refs", []))]})
    findings = output.get("findings", [])
    for finding in findings:
        finding["assessment"] = finding.pop("proposed_assessment", finding.get("assessment"))
        finding.pop("baseline_assessment", None)
        finding.pop("change_effect", None)
        finding["implementation_verification"] = "not_verified"
        record = records.get(finding.get("requirement_id"), {})
        finding["requirement_title"] = record.get("title")
        finding["requirement_statement"] = record.get("statement")
        finding["domain"] = record.get("domain")
        finding["evidence_refs"] = [citation(ref) for ref in finding.get("evidence_refs", [])]
    decisions = repo.store.connection.execute(
        "SELECT target_id,decision,comment,revision FROM review_decisions WHERE project_id=? AND run_id=? AND target_kind='finding' ORDER BY revision",
        (project_id, run_id),
    ).fetchall()
    by_id = {finding["id"]: finding for finding in findings}
    for target, state, comment, revision in decisions:
        if target in by_id:
            by_id[target].update(review_state=state, review_comment=comment, review_revision=revision)
    unknown = sum(isinstance(row["assessment"], dict) and row["assessment"].get("assessment") in {"unknown", "not_assessed"} for row in matrix)
    expected_requirements = len(manifest.get("requirement_ownership", {}))
    incomplete = bool(output.get("incomplete")) or len(matrix) < expected_requirements or any(
        not isinstance(row["assessment"], dict) or row["assessment"].get("incomplete", False)
        for row in matrix
    )
    return {
        "schema_version": "1.0", "mode": "review_documents", "scope": "selected_documents",
        "project_id": project_id, "run_id": run_id, "run_status": run["status"],
        "review_revision": run["review_revision"], "matrix": matrix, "findings": findings,
        "review_decisions_supported": False,
        "scope_confirmations": output.get("scope_confirmations", []),
        "partition_coverage": output.get("partition_coverage", []),
        "questions": list(dict.fromkeys(output.get("questions", []))),
        "incomplete": incomplete, "unknown_requirements": unknown,
        "coverage": {"rows": len(matrix), "active_requirements": expected_requirements},
        "implementation_verification": "not_verified",
        "notice": "Documentary assessment only. Unknown or incomplete is not a pass. The implementation has not been verified. Model output requires human review.",
        "documents": manifest.get("documents", []), "catalogs": manifest.get("catalogs", []),
        "source_snapshots": manifest.get("source_snapshots", []),
        "manifest_sha256": digest(manifest), "limitations": manifest.get("limitations", []),
    }


def report_markdown(report):
    def text(value):
        value = str(value or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", " ")
        return re.sub(r"([\\`*_{}\[\]()#!|])", r"\\\1", value)

    def evidence_lines(refs):
        result = []
        for ref in refs:
            location = ref.get("document_name") or ref.get("document_id") or ref.get("block_id", "")
            if ref.get("start_line"):
                location += ":" + str(ref["start_line"])
                if ref.get("end_line") and ref["end_line"] != ref["start_line"]:
                    location += "-" + str(ref["end_line"])
            result.append("  - Source: " + text(location))
            if ref.get("quote"):
                result.append("    Quote: " + text(ref["quote"]))
        return result

    lines = ["# Document security review", "", report["notice"], "",
             f"Run: {report['run_id']}; status: {report['run_status']}; review revision: {report['review_revision']}",
             f"Incomplete: {report['incomplete']}; unknown/not assessed: {report['unknown_requirements']}",
             "", "## Requirements", ""]
    for row in report["matrix"]:
        assessment = row["assessment"] or {}
        lines.append(f"### {text(row['requirement_id'])}: {text(row.get('title'))}")
        lines.append(text(row.get("statement")))
        lines.append(f"Status: {text(assessment.get('assessment', 'unknown'))}; applicability: {text(assessment.get('applicability', 'unknown'))}; version: {text(row.get('version'))}")
        if assessment.get("reason"):
            lines.append("Reason: " + text(assessment["reason"]))
        for clause in assessment.get("clause_assessments", {}).values():
            if clause.get("explanation"):
                lines.append("- " + text(clause["explanation"]))
        lines.extend(evidence_lines(row.get("evidence", [])))
        lines.append("")
    lines += ["", "## Findings", ""]
    for finding in report["findings"]:
        lines += [f"### {text(finding.get('requirement_id') or finding['id'])}: {text(finding.get('requirement_title'))}",
                  f"Status: {text(finding.get('assessment'))}; review: {text(finding.get('review_state', 'unreviewed'))}",
                  text(finding.get("explanation")), text(finding.get("suggested_resolution"))]
        lines.extend(evidence_lines(finding.get("evidence_refs", [])))
        lines.append("")
    lines += ["", "## Questions", ""] + ["- " + text(q) for q in report["questions"]]
    if report.get("partition_coverage"):
        lines += ["", "## Partitioned document coverage", ""]
        for coverage in report["partition_coverage"]:
            lines.append(f"- {text(coverage['requirement_id'])}, {text(coverage['stage'])}: {coverage['chunks']} parts, {coverage['covered_blocks']} blocks; consolidation: {text(coverage['merge'])}")
    lines += ["", "## Pinned sources", "", "Full source references, hashes and evidence are in review.json and run-manifest.json.",
              "Manifest SHA-256: " + report["manifest_sha256"]]
    for document in report["documents"]:
        lines.append("- " + text(document.get("name") or document.get("id")) + ": " + text(document.get("sha256")))
    return ("\n".join(lines) + "\n").encode()


def export_report(repo, project_id, run_id, request, export_root, *, validate_content=None):
    with repo.artifacts.namespace(project_id):
        return _export_report(repo, project_id, run_id, request, export_root, validate_content)


def _export_report(repo, project_id, run_id, request, export_root, validate_content):
    checksum = digest({"kind": "document_review_report", **request.model_dump()})
    existing = repo.store.connection.execute(
        "SELECT id,request_sha256,metadata FROM exports WHERE project_id=? AND run_id=? AND request_key=?",
        (project_id, run_id, request.idempotency_key),
    ).fetchone()
    if existing:
        if checksum != existing[1]:
            raise RunConflict("export_idempotency_conflict")
        return {"id": existing[0], **json.loads(existing[2]), "replayed": True}
    report = review_report(repo, project_id, run_id)
    if report["review_revision"] != request.expected_review_revision:
        raise RunConflict("review_revision_conflict")
    export_id = str(uuid.uuid4())
    manifest = repo.get(project_id, run_id)["manifest"] | {
        "run_id": run_id, "export_id": export_id, "exported_at": now(),
        "review_revision": report["review_revision"], "export_kind": "document_review_report",
    }
    files = {"review.json": canonical(report), "review.md": report_markdown(report),
             "run-manifest.json": canonical(manifest)}
    if validate_content:
        for content in files.values():
            validate_content(content)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    bundle = buffer.getvalue()
    destination = ArtifactStore(export_root).put(project_id, bundle)
    artifact = repo.add_artifact(project_id, run_id, "export.report.zip", bundle,
                                 {"export_id": export_id, "review_revision": report["review_revision"]})
    metadata = {"artifact_id": artifact["id"], "sha256": destination,
                "filename": "document-review-" + export_id + ".zip", "files": list(files),
                "sensitive": True, "implementation_verification": "not_verified"}
    with repo.store.connection:
        repo.store.connection.execute("BEGIN IMMEDIATE")
        current = repo.store.connection.execute(
            "SELECT review_revision FROM runs WHERE project_id=? AND id=?", (project_id, run_id)
        ).fetchone()
        if current is None or current[0] != request.expected_review_revision:
            raise RunConflict("review_changed_during_export")
        repo.store.connection.execute(
            "INSERT INTO exports(project_id,id,run_id,review_revision,request_key,request_sha256,artifact_id,bundle_sha256,metadata) VALUES(?,?,?,?,?,?,?,?,?)",
            (project_id, export_id, run_id, current[0], request.idempotency_key, checksum,
             artifact["id"], destination, json.dumps(metadata, ensure_ascii=False)),
        )
    repo.store.audit(project_id, "document_review_exported", export_id)
    return {"id": export_id, **metadata, "replayed": False}
