"""Prove that a ticket, its example and its query tell the same story."""

from hashlib import sha256
from pathlib import Path

import pytest
from pyshacl import validate
from rdflib import RDF, Graph, Literal, Namespace, URIRef
from tracker_check import read_tracker

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples/library"
ASSETS = ROOT / ".claude/skills/trace-what-matters/assets"
AQ = Namespace("urn:agent-quality:")
LIBRARY = Namespace("urn:library:")


@pytest.mark.integration
@pytest.mark.parametrize("field", [RDF.type, AQ.specifiedIn])
def test_verified_graph_requires_a_recorded_spec(field: URIRef) -> None:
    graph = Graph().parse(ASSETS / "quality.ttl").parse(EXAMPLE / "proof.ttl")
    graph.remove((LIBRARY.spec, field, None))
    ok, _, _ = validate(graph, shacl_graph=Graph().parse(ASSETS / "quality.shacl.ttl"))
    assert not ok
    assert not graph.query((ASSETS / "check-proof.rq").read_text()).bindings


@pytest.mark.integration
@pytest.mark.parametrize("change", ["same", "population", "rubric"])
def test_reviews_require_comparable_experiments(change: str) -> None:
    graph = Graph().parse(
        data="""
        @prefix aq: <urn:agent-quality:> .
        @prefix x: <urn:library:> .
        @prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
        x:review a aq:Review ; aq:disposition "promising" ;
            aq:baseline x:base ; aq:candidate x:new .
        x:base a aq:Experiment ; aq:variant "base" ; aq:includes x:first ;
            aq:population "fixed" ; aq:rubric "v1" ;
            aq:runTime "2026-01-01T00:00:00Z"^^xsd:dateTime .
        x:new a aq:Experiment ; aq:variant "new" ; aq:includes x:second ;
            aq:population "fixed" ; aq:rubric "v1" ;
            aq:runTime "2026-01-02T00:00:00Z"^^xsd:dateTime .
        x:first a aq:Attempt ; aq:tests x:question ;
            aq:produces x:a ; aq:traceId "t1" .
        x:second a aq:Attempt ; aq:tests x:question ;
            aq:produces x:b ; aq:traceId "t2" .
        x:question a aq:Case ; aq:group "goal" .
        x:a a aq:Observation .
        x:b a aq:Observation .
    """,
        format="turtle",
    )
    shapes = Graph().parse(ASSETS / "quality.shacl.ttl")
    assert validate(graph, shacl_graph=shapes)[0]
    if change == "same":
        graph.set((LIBRARY.review, AQ.candidate, LIBRARY.base))
    else:
        graph.set((LIBRARY.new, AQ[change], Literal("other")))
    assert not validate(graph, shacl_graph=shapes)[0]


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
