# Evaluation before authorship claims

The scanner currently highlights patterns. It has no validated authorship classifier, probability, or performance estimate. The unit tests check software behavior, not detection accuracy.

Before proposing a detector, assemble a lawfully usable, independently verified corpus with documented provenance and consent where needed. Include human-written, AI-generated and AI-edited samples; multiple authors, generators, time periods, subjects, genres, lengths, English varieties and other languages; and relevant accessibility and non-native-writer groups. Record uncertainty in labels, and avoid treating unknown provenance as ground truth. Keep any personal data protected and document license and usage restrictions.

Define the intended use and target population first. Split by author and source before tuning, reserve an untouched test set, and prevent related or duplicate documents from crossing splits. Report false-positive and false-negative rates, precision and recall with confidence intervals, separately for relevant groups and lengths, alongside prevalence assumptions. Evaluate calibration on the intended population if probabilities are ever proposed. Test distribution shift and assess consequences with domain stakeholders. Publish methods, limitations, data documentation and reproducible evaluation code. Do not infer individual authorship solely from a style match, even if aggregate results improve.

No labeled corpus is included here: inventing labels or claiming a benchmark from synthetic examples would give misleading assurance.
