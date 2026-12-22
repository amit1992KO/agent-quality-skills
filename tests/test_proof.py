"""Prove that a ticket, its example and its query tell the same story."""

import shutil
from hashlib import sha256
from pathlib import Path

import pytest
from pyshacl import validate
from rdflib import RDF, Graph, Literal, Namespace, URIRef, Variable
from tracker_check import read_tracker

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "extras/exercises"
ASSETS = ROOT / "extras/ontology"
DECISION = "examples/library/quality/decisions/003-regular-to-checked.json"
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
def test_verified_ticket_has_a_real_subject_and_evidence(tmp_path: Path) -> None:
    # Exercise the local tracker layout without shipping a working directory.
    shutil.copytree(EXAMPLE / "hours", tmp_path / ".scratch/hours")
    (tmp_path / DECISION).parent.mkdir(parents=True)
    shutil.copyfile(ROOT / DECISION, tmp_path / DECISION)
    (ticket,) = read_tracker(tmp_path, "hours")
    assert ticket["state"] == "verified"
    assert ticket["proof"] == {"H1": DECISION}
    g = Graph().parse(ASSETS / "quality.ttl").parse(EXAMPLE / "proof.ttl")
    shapes = Graph().parse(ASSETS / "quality.shacl.ttl")
    ok, _, message = validate(g, shacl_graph=shapes)
    assert ok, message
    query = (ASSETS / "check-proof.rq").read_text()
    result = g.query(query)
    assert [[str(row[v]) for v in (result.vars or [])] for row in result.bindings] == [
        ["urn:library:ticket-01", "H1", DECISION]
    ]
    sources = list(g.subject_objects(AQ.source))
    assert len(sources) == 3
    assert {str(path) for _, path in sources} == {
        "extras/exercises/hours/spec.md",
        "extras/exercises/hours/issues/01-replies.md",
        DECISION,
    }
    for evidence, path in sources:
        source = (ROOT / str(path)).resolve(strict=True)
        assert source.is_relative_to(ROOT)
        content = source.read_bytes()
        assert str(g.value(evidence, AQ.digest)) == sha256(content).hexdigest()
    g.remove((None, AQ.proof, None))
    ok, _, _ = validate(g, shacl_graph=shapes)
    assert not ok
    assert not g.query(query).bindings


@pytest.mark.integration
def test_reconstruct_a_request_with_retries_and_late_evidence() -> None:
    graph = Graph().parse(EXAMPLE / "proof.ttl").parse(EXAMPLE / "history.ttl")
    shapes = Graph().parse(ASSETS / "quality.shacl.ttl")
    query = (ASSETS / "history.rq").read_text()
    assert validate(graph, shacl_graph=shapes)[0]
    rows = graph.query(query).bindings
    assert len(rows) == 1
    assert set(map(str, rows[0].values())) >= {"3", "1", "H1", DECISION}
    detail = (ASSETS / "decisions.rq").read_text()
    linked = graph.query(detail).bindings
    assert {
        row[Variable("decision")]
        for row in linked
        if row.get(Variable("feedback")) == LIBRARY.correction
    } == {
        LIBRARY.lookup,
        LIBRARY.refer,
    }
    graph.remove((LIBRARY.correction, AQ.addresses, LIBRARY.lookup))
    assert {
        row[Variable("decision")]
        for row in graph.query(detail).bindings
        if row.get(Variable("feedback"))
    } == {
        LIBRARY.refer,
    }
    graph.remove((LIBRARY.request, AQ.outcome, None))
    assert "0" in map(str, graph.query(query).bindings[0].values())
    assert validate(graph, shacl_graph=shapes)[0]
    graph.set((LIBRARY["ticket-01"], AQ.state, Literal("ready-for-agent")))
    assert not validate(graph, shacl_graph=shapes)[0]
    graph.set((LIBRARY["ticket-01"], AQ.state, Literal("verified")))
    graph.remove((LIBRARY.request, AQ.decision, None))
    assert not validate(graph, shacl_graph=shapes)[0]
    assert not any(graph.query(query).bindings)
