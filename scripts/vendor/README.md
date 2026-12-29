# Vendored modules

`bundle.schema.json` and `../validate-bundle.mjs` are copies of the files of the same name in
[AI-Assisted Work](https://github.com/dermot-obrien/ai-assisted-work) (`schemas/` and
`scripts/`), taken at commit 793aca9. `work.schema.json` is AAW's work ontology module, which
this bundle's own ontology module extends; it is work-ontology 2.0.0, from its release `work--v3.13.0`.

`architecture.schema.json` is the ontology module of
[Architecture Continuum](https://github.com/dermot-obrien/architecture-continuum)
(`standard/ontology/`), which this bundle's module also extends; it is architecture-ontology
4.0.0, from its release v0.25.0. It refers to nothing outside itself.

They are copied rather than fetched so CI needs no network and no other repository. Do not
edit them here: change them in their own repository, then copy them again and update the
versions above.
