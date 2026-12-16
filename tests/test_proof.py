"""Prove that a ticket, its example and its query tell the same story."""

from hashlib import sha256
from pathlib import Path

from pyshacl import validate
from rdflib import Graph, Namespace
from tracker_check import read_tracker

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples/library"
ASSETS = ROOT / ".claude/skills/trace-what-matters/assets"
AQ = Namespace("urn:agent-quality:")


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
    for evidence, path in g.subject_objects(AQ.source):
        content = (EXAMPLE / str(path)).read_bytes()
        assert str(g.value(evidence, AQ.digest)) == sha256(content).hexdigest()
    g.remove((None, AQ.proof, None))
    ok, _, _ = validate(g, shacl_graph=shapes)
    assert not ok
    assert not g.query(query).bindings
