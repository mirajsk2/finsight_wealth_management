# Research and implementation review

Reviewed 2026-11-29. The following primary sources were opened and inspected. Two are official software references and one is a peer-reviewed methodological article; the latter is cited for a finance-specific evaluation concern rather than for claimed performance on FinSight data.

## 1. Advances in Financial Machine Learning

- **Author / date:** Marcos López de Prado, 2018.
- **Publisher source:** [Wiley India, *Advances in Financial Machine Learning*](https://www.wiley.com/en-in/advances-in-financial-machine-learning-p-9781119482109).
- **Problem / method:** Practical financial ML, including financial labeling, feature importance, backtest overfitting, and validation methods that account for overlapping information intervals.
- **Main contribution:** The book emphasizes that ordinary random cross-validation can leak information in financial time series and discusses purging/embargoing observations around test intervals.
- **Strengths:** Finance-specific treatment of label construction and validation leakage; actionable validation concepts.
- **Limitations:** A broad practitioner text, not a validation study of this supplied dataset. Advanced purged schemes need event start/end times, which the supplied rows do not provide.
- **FinSight relevance / adopted idea:** Keep model claims limited to the label that exists; use chronological splits and investigate duplicate ticker/date rows and label provenance before claiming generalization.

## 2. TimeSeriesSplit

- **Organisation / date:** scikit-learn developers; official stable documentation, accessed 2026-11-29.
- **URL:** [scikit-learn TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html).
- **Problem / method:** Generates expanding train sets and later test sets for time-ordered observations; exposes a `gap` to exclude samples between train and test.
- **Main finding:** Randomized folds can train on future observations and evaluate on past observations; time ordering avoids that specific inversion. Comparable fold durations assume equally spaced samples.
- **Strengths:** Simple, reproducible baseline for chronological validation.
- **Limitations:** It does not automatically group ticker/date duplicates, handle irregular sampling, purge label horizons, or protect against changing ticker composition.
- **FinSight relevance / adopted idea:** For the 511 distinct signal dates, split by date boundaries (all tickers for a date stay together), reserve the latest period as untouched test, then use earlier chronological validation.

## 3. Permutation feature importance

- **Organisation / date:** scikit-learn developers; official stable documentation, accessed 2026-11-29.
- **URL:** [scikit-learn permutation importance](https://scikit-learn.org/stable/modules/permutation_importance.html).
- **Problem / method:** Estimates a feature's importance to a fitted model by measuring score degradation after permuting a feature, including on held-out data.
- **Main finding:** Importance is specific to the fitted model and evaluation dataset; correlated features can make interpretation difficult, and importance does not establish causality.
- **Strengths:** Model-agnostic and can be computed on unseen data, avoiding some training-set overfit in intrinsic tree importance.
- **Limitations:** Correlation, small samples and distribution shift can make rankings unstable; results are descriptive rather than causal explanations for an individual prediction.
- **FinSight relevance / adopted idea:** Report held-out permutation importance with uncertainty across repeats if a model is built; pair it with per-prediction input summaries, and never present it as causal evidence.

## Evaluation metrics decision

Report accuracy for context, but select using macro F1 and class-specific precision/recall/F1 because BUY/HOLD/SELL are imbalanced. Include confusion matrix, weighted F1, and balanced accuracy. ROC-AUC is one-vs-rest only if class probabilities and support make it interpretable. Assess calibration (Brier score/reliability curve) before calling scores probabilities. Every metric must come from a chronological validation/test split, not training data. There are no future outcome labels, so no profitable-trade or return prediction metric is available.
