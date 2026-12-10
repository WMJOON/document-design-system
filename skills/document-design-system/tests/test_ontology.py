from _util import EXAMPLE, SKILL  # noqa: F401  (sets sys.path)

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import OWL, RDF, RDFS

from dds_lib.graph import DDS, load_data, load_shapes, load_tbox, validate_graph

TOP = ["Document", "DesignSystem", "Component", "Structure", "Semantic", "Presentation", "PresentationBinding",
       # v0.3.0, approved by the user (DDS work-memory UD-01a1ee9790e7)
       "DocumentFrame", "FrameRequirement", "SemanticBinding", "Column", "TableKind", "ColumnUse", "ColumnLabel", "SectionKind", "Slot", "TableView"]  # v0.2 typed tables (user-approved)
SUB = {
    "Structure": ["Section", "Heading", "Paragraph", "List", "ListItem", "Table", "TableRow", "TableCell",
                  "CodeBlock"],  # CodeBlock v0.4.0 (user-approved)
    "Semantic": ["Requirement", "Policy", "Constraint", "Decision", "Evidence", "Assumption", "Description",
                 "Problem", "Goal", "Scope", "DecisionQuestion", "Criterion", "Alternative", "Claim",
                 "Counterargument", "Perspective", "Risk", "Rationale", "Critique", "UnresolvedIssue"],
    "Presentation": ["Typography", "Layout", "Style"],
}
OBJ_PROPS = ["usesDesignSystem", "hasComponent", "supportsStructure", "supportsSemantic", "supportsPresentation",
             "hasDefaultPresentation", "forStructure", "presentation", "hasStructure", "hasSemantic",
             "hasPresentation", "hasChild",
             "usesFrame", "hasRequirement", "definesPresentationMapping", "compatibleDesignSystem",
             "requiredSemantic", "forSemantic", "mappedPresentation", "relatesTo", "elaboratedBy",
             "supportedBy", "basedOn", "counters", "targets", "resolution",
             "hasDescendant", "dependsOn", "elaboratedByTransitively"]  # v0.4.x RBox closures
DATA_PROPS = ["hasOrder", "hasContent", "ordered", "token", "requiresTraceability", "frameQuestion", "minOccurs"]


def test_each_ontology_file_parses():
    for f in sorted((SKILL / "ontology").glob("*.ttl")):
        assert len(Graph().parse(f)) > 0, f


def test_shapes_parse():
    assert len(load_shapes()) > 0


def test_classes_and_properties_declared():
    g = load_tbox()
    for c in TOP:
        assert (DDS[c], RDF.type, OWL.Class) in g, c
    for parent, subs in SUB.items():
        for s in subs:
            assert (DDS[s], RDFS.subClassOf, DDS[parent]) in g, s
    for p in OBJ_PROPS:
        assert (DDS[p], RDF.type, OWL.ObjectProperty) in g, p
    for p in DATA_PROPS:
        assert (DDS[p], RDF.type, OWL.DatatypeProperty) in g, p


def test_only_approved_top_level_classes():
    g = load_tbox()
    classes = set(g.subjects(RDF.type, OWL.Class))
    top = {c for c in classes if not set(g.objects(c, RDFS.subClassOf))}
    assert top == {DDS[c] for c in TOP}


def test_no_punning_in_abox():
    """ABox individuals must not reuse TBox class IRIs (no OWL punning)."""
    classes = set(load_tbox().subjects(RDF.type, OWL.Class))
    abox = (Graph().parse(SKILL / "instances" / "design-system.ttl")
            .parse(SKILL / "instances" / "frames.ttl").parse(EXAMPLE))
    subjects = set(abox.subjects())
    assert not (subjects & classes)


def test_example_document_conforms():
    r = validate_graph(load_data([EXAMPLE]))
    assert r.conforms, r.violations


def test_ontology_version():
    g = load_tbox()
    assert (URIRef("https://example.org/ontology/dds"), OWL.versionInfo, Literal("0.5.0")) in g


# The v0.2.0 DesignSystem contract must not change (v0.3.0 adds DeliberationSystem instead).
V02_DS = {
    "PlanningSystem": {
        # CodeBlock added in v0.4.0 (user-approved: fenced code / Mermaid diagrams)
        "supportsStructure": {"Section", "Heading", "Paragraph", "List", "ListItem", "Table", "TableRow", "TableCell",
                              "CodeBlock"},
        "supportsSemantic": {"Requirement", "Policy", "Constraint", "Decision", "Evidence", "Assumption", "Description"},
        "supportsPresentation": {"Heading1", "Heading2", "Body", "Emphasis", "Callout"},
        "hasDefaultPresentation": {"PlanningSystem-Heading", "PlanningSystem-Paragraph"},
    },
    "MemoSystem": {
        "supportsStructure": {"Section", "Heading", "Paragraph"},
        "supportsSemantic": {"Description", "Decision"},
        "supportsPresentation": {"Body"},
        "hasDefaultPresentation": {"MemoSystem-Paragraph"},
    },
}


def test_existing_design_systems_unchanged():
    g = Graph().parse(SKILL / "instances" / "design-system.ttl")
    design = Namespace("https://example.org/data/design/")
    for ds, props in V02_DS.items():
        for p, expected in props.items():
            got = {str(o).rsplit("/", 1)[-1] for o in g.objects(design[ds], DDS[p])}
            assert got == expected, (ds, p)


def test_standard_frames_conform_and_are_versioned():
    from dds_lib.graph import DEFAULT_FRAMES
    g = Graph().parse(DEFAULT_FRAMES)
    frames = set(g.subjects(RDF.type, DDS.DocumentFrame))
    names = {str(f).rsplit("/", 1)[-1] for f in frames}
    assert names == {f"{n}-v1" for n in ["ProblemFraming", "DecisionQuestion", "AlternativeComparison",
                                          "IndependentCritique", "DeliberationRevision", "DecisionRecord"]}
    for f in frames:
        assert g.value(f, OWL.versionInfo) is not None, f
    assert validate_graph(load_data([])).conforms


def test_overview_is_not_a_semantic_type():
    """Overview/summary is the relative role of a Section's leading content (Section depth), not a Semantic."""
    g = load_tbox()
    for name in ("Summary", "Overview"):
        assert (DDS[name], RDF.type, OWL.Class) not in g


# v0.4.x RBox: direct property -> transitive super-property
TRANSITIVE = {"hasChild": "hasDescendant", "basedOn": "dependsOn", "elaboratedBy": "elaboratedByTransitively"}
NOT_TRANSITIVE = ["hasChild", "basedOn", "elaboratedBy", "supportedBy", "counters", "targets", "relatesTo"]


def test_rbox_transitive_closures():
    g = load_tbox()
    for direct, closure in TRANSITIVE.items():
        assert (DDS[closure], RDF.type, OWL.TransitiveProperty) in g, closure
        assert (DDS[direct], RDFS.subPropertyOf, DDS[closure]) in g, direct
    for p in NOT_TRANSITIVE:
        assert (DDS[p], RDF.type, OWL.TransitiveProperty) not in g, p
    for rel in ("elaboratedBy", "supportedBy", "basedOn", "counters", "targets"):
        assert (DDS[rel], RDFS.subPropertyOf, DDS.relatesTo) in g, rel


def test_rbox_respects_owl2_dl_simple_property_rule():
    """A transitive property must not be Functional / InverseFunctional / Irreflexive / Asymmetric."""
    g = load_tbox()
    banned = {OWL.FunctionalProperty, OWL.InverseFunctionalProperty, OWL.IrreflexiveProperty, OWL.AsymmetricProperty}
    for p in g.subjects(RDF.type, OWL.TransitiveProperty):
        # p and its super-properties are non-simple (sub-properties of p stay simple)
        for sup in g.transitive_objects(p, RDFS.subPropertyOf):
            assert not (set(g.objects(sup, RDF.type)) & banned), sup


def test_rbox_split():
    """Hierarchy + transitivity live in rbox.ttl; declarations, domain/range, comments, (Inverse)Functional in relations.ttl."""
    rel = Graph().parse(SKILL / "ontology" / "relations.ttl")
    rbox = Graph().parse(SKILL / "ontology" / "rbox.ttl")
    assert not list(rel.triples((None, RDFS.subPropertyOf, None)))
    assert not list(rel.triples((None, RDF.type, OWL.TransitiveProperty)))
    assert {p for _, p, _ in rbox} == {RDFS.subPropertyOf, RDF.type}
    assert set(rbox.objects(None, RDF.type)) == {OWL.TransitiveProperty}


def test_shapes_do_not_use_derived_properties():
    """Validation has no inference: shapes must walk chains with property paths, not the closures."""
    import re
    for f in sorted((SKILL / "shapes").glob("*.ttl")):
        code = "\n".join(l for l in f.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("#"))
        for closure in TRANSITIVE.values():
            assert not re.search(rf"dds:{closure}\b", code), (f.name, closure)
