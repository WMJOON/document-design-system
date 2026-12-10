# Changelog

## 0.5.0

- RBox split: `ontology/rbox.ttl` holds the axioms a reasoner uses to derive new edges (`rdfs:subPropertyOf`,
  `owl:TransitiveProperty`); `relations.ttl` keeps declarations, domain / range, comments and the integrity
  characteristics Functional / InverseFunctional (checked by SHACL).
- Transitive super-properties (derived only, never asserted): `dds:hasDescendant` (⊒ `hasChild`), `dds:dependsOn`
  (⊒ `basedOn`), `dds:elaboratedByTransitively` (⊒ `elaboratedBy`). Direct properties stay non-transitive (OWL 2 DL
  simple-property rule). `supportedBy`, `counters`, `targets`, `relatesTo` are intentionally not transitive.
- New SHACL-SPARQL rules (pyoxigraph, property paths, no inference): `PremiseCycleShape`, `TransitivePremiseOrderShape`,
  `ElaborationCycleShape`, `TransitiveElaborationDepthShape`. With the current order / depth definitions a violating
  chain always contains a violating direct edge; the new rules also name the indirectly affected component.

## 0.4.0

- Restores the source-document build (`scripts/build.py`, `dds_lib/materialize.py`, `dds_lib/compose.py`) and typed
  tables (`ontology/table.ttl`, `ontology/source.ttl`, `instances/table-kinds.ttl`, table/section/source shapes).
  They were committed on a side branch from 0.1.0 and never merged into main, so 0.3.1 on main lacked them.
  The YAML CLI `scripts/compose.py` stays removed (TTL is the source since 0.2.0); `dds_lib/compose.py` is
  kept as the library that build uses.
- New structure `dds:CodeBlock` with optional `dds:codeLanguage` (e.g. "mermaid"). Render writes a fenced block,
  parse reads any fence (blank lines kept), source build passes the language through. Supported by
  PlanningSystem and DeliberationSystem.

## 0.3.1

- SHACL-SPARQL constraints run with pyoxigraph (`scripts/dds_lib/oxshacl.py`); Core shapes stay on pyshacl.
  Targets (targetClass with rdfs:subClassOf*, targetNode, targetSubjectsOf, targetObjectsOf), `$this`
  pre-binding, `sh:prefixes`, `sh:deactivated`, severity and `{?var}` message templates are supported.
  `DDS_SHACL_ENGINE=pyshacl` restores the old engine. Test suite: 50 s → 7 s.
- Note on tags: the `v0.3.1` tag points at side-branch commit 5534514 (0.1.0 + pyoxigraph + source build +
  typed tables). The 0.3.1 on main is c99e9cd, which has the pyoxigraph engine but not the source build or
  typed tables. The tag is left as published; 0.4.0 brings both lines together on main.

## 0.1.0

- Initial skill: compose, validate, render, parse, export.
