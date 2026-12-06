# Knowledge map editorial guide

The map connects reusable concepts to engineering disciplines. It is an
orientation tool, not evidence of equivalence or a required study sequence.
Strict prerequisites mean required background; recommended prerequisites mean
helpful background. Related links are symmetric topic connections. Applications
explain where an idea is useful. Course tags are intentionally absent.

A discipline should be broad enough to connect several ideas and have an
original one- or two-sentence summary with one to three free public references.
Free access is not permission to republish a source. Cite links without copying
source text, figures or exercises. This map uses only original explanations.

Edit `content/knowledge-map.json` to add a discipline or application. Prefix
field IDs with `field-` to avoid concept collisions. Add one original sentence
of at most 200 characters explaining each connection. Concept-to-field edges
are `application`; field-to-field edges are `related`. Do not add concept-to-
concept edges here: those come exclusively from the catalog. Do not infer a
prerequisite from an application or from shared terminology.

Run the build, verifier, publication guard and unittest suite. The map tests
validate IDs, references, endpoints, edge direction/type, explanations, strict
acyclicity, prerequisite order, generated output, shared navigation, labels,
fallback completeness, wording and pure JavaScript graph functions. Output is
sorted, UTF-8 with LF and a final newline. Each selected concept's path includes
all transitive strict prerequisites and ends with the selected concept.

The list is the primary interface. Search, category/discipline filters and the
selected ID persist as `q`, `f` and `c` URL parameters. Without JavaScript, or if
data loading fails, the generated list provides every node and its outgoing
direct edges. Discipline entries and their reference links are always visible.
No SVG is needed for this first version. Broader disciplines, analogy/theorem
edge semantics and richer visual comparisons remain future editorial work.
