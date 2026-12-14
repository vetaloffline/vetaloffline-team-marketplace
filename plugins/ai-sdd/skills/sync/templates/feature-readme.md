# <Feature name>

<!-- docs/system/services/<project>/domains/…/<feature>/README.md — the face of the feature, ≤ ~30 lines.
     Claude opens it first and decides from it which other file of the feature it needs.
     Not here: change history (history.md), AC and exact behaviour (spec.md), file maps. -->

<One paragraph in plain words: what the feature does now.>

- **For whom / called from:** <screen, API, another project>
- **Boundaries:** <what belongs here; what belongs to the neighbouring feature `<feature-id>`>
- **Entry points:** <the main places in code or config — `<repo>/<path>`>
- **Owned data:** <tables / stores this feature owns — details in data-model.md, or «none»>

Files: [spec.md](spec.md) · [architecture.md](architecture.md) · [data-model.md](data-model.md) · [history.md](history.md) · [adr/](adr/)
