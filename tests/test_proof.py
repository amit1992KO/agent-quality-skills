"""Prove that a ticket, its example and its query tell the same story."""

from hashlib import sha256
from pathlib import Path

import pytest
from pyshacl import validate
from rdflib import Graph, Namespace
from tracker_check import read_tracker

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples/library"
ASSETS = ROOT / ".claude/skills/trace-what-matters/assets"
AQ = Namespace("urn:agent-quality:")


@pytest.mark.integration
def test_verified_ticket_has_a_real_subject_and_evidence() -> None:
    (ticket,) = read_tracker(EXAMPLE, "hours")
    assert ticket["state"] == "verified"
    assert ticket["proof"] == {"H1": "result.json"}
    g = Graph().parse(ASSETS / "quality.ttl").parse(EXAMPLE / "proof.ttl")
    shapes = Graph().parse(ASSETS / "quality.shacl.ttl")
    ok, _, message = validate(g, shacl_graph=shapes)
    assert ok, message
    query = (ASSETS / "check-proof.rq").read_text()
    result = g.query(query)
    assert [[str(row[v]) for v in (result.vars or [])] for row in result.bindings] == [
        ["urn:library:ticket-01", "H1", "result.json"]
    ]
    sources = list(g.subject_objects(AQ.source))
    assert len(sources) == 3
    assert {str(path) for _, path in sources} == {
        ".scratch/hours/spec.md",
        ".scratch/hours/issues/01-replies.md",
        "result.json",
    }
    for evidence, path in sources:
        source = (EXAMPLE / str(path)).resolve(strict=True)
        assert source.is_relative_to(EXAMPLE)
        content = source.read_bytes()
        assert str(g.value(evidence, AQ.digest)) == sha256(content).hexdigest()
    g.remove((None, AQ.proof, None))
    ok, _, _ = validate(g, shacl_graph=shapes)
    assert not ok
    assert not g.query(query).bindings
