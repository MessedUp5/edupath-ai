# EduPath Academic Performance Predictor

We selected R07, a `RandomForestRegressor`, as the academic deployment candidate for proposed version `1.0.0`. We used the experiments from commit `60342ce` and froze the configuration in the [selection record](model_selection.json) before independent evaluation.

We still need to fit the pipeline on all eligible training records, evaluate it independently, export it and integrate it with the backend before deployment.

## 1. Prediction objective

By the end of the first semester, which students might benefit from extra academic support? To help lecturers answer that question, we estimate the proportion of second-semester curricular units each student will pass. The estimate and its risk category give lecturers a starting point for reviewing each student's circumstances.

## 2. Dataset and target definition

The academic and dropout components both use [UCI dataset 697, Predict Students' Dropout and Academic Success](https://doi.org/10.24432/C5MC89) (DOI `10.24432/C5MC89`). The dropout component predicts whether a student will leave their studies. For the academic component, we focus on how many of their enrolled units they are likely to pass.

The [shared split](../../data/prepare_dataset.py) assigns 80% of the records to training and reserves 20% for testing. It uses seed 42 and stratifies by the original `Target` column. We exclude `Target` from the academic inputs and calculate our own prediction target.

`second_sem_pass_rate = second-semester approved curricular units / second-semester enrolled curricular units`

Of the 3,539 training records, 148 had no second-semester enrolment. We excluded them because the denominator would be zero. That left 3,391 records, with 743 in the high-risk group, 511 in the medium-risk group and 2,137 in the low-risk group.

At prediction time, we don’t yet know whether a student will enrol in any second-semester units. Our estimates apply only to students who do.

## 3. Feature selection and preprocessing

The model expects five first-semester fields in the order shown below. The demo may build its dictionary in a different order, so the backend should match each field by name before passing the values to the model.

| Input | Formula shorthand |
|---|---|
| `curricular_units_enrolled` | enrolled |
| `curricular_units_approved` | approved |
| `curricular_units_evaluations` | evaluations |
| `curricular_units_grade` | grade |
| `curricular_units_without_evaluations` | without evaluations |

[AcademicFeatureEngineer](preprocessing.py) uses these inputs to calculate four more features and appends them in the following order.

| Internal feature | Formula |
|---|---|
| `first_sem_pass_rate` | approved / enrolled |
| `unapproved_units` | enrolled − approved |
| `evaluation_ratio` | evaluations / enrolled |
| `without_evaluation_ratio` | without evaluations / enrolled |

R07 uses all nine features without standardization. We chose a separate academic pipeline because the shared preprocessor includes columns beyond the information available at the end of the first semester. Limiting the inputs to that point in time keeps future outcomes out of the prediction.

Within each fold, the pipeline computes the features and fits the preprocessing steps and model using only the training rows.

## 4. Experimental methodology

We assigned 18 experiment IDs (E01–E11 and R01–R07) across several model families. The IDs cover both baseline configurations and the configurations selected during tuning. In some cases, tuning led us back to a baseline. E05 and E10, for example, used the same settings and produced identical results.

For classification, our benchmark always predicted the most frequent class. We compared Logistic Regression and Random Forest using original and engineered features, with default and balanced class weights. We ranked configurations by mean macro F1, with higher scores preferred.

For regression, our benchmark predicted the mean training pass rate. We compared Linear Regression and Random Forest and ranked them by the lowest mean validation MAE. We kept the raw scores and counted how often predictions fell outside [0, 1]. We then clipped predictions to that interval for the main regression scores and risk categories.

All experiments used the same five shuffled folds, stratified by actual academic risk with seed 42. GridSearchCV compared 20 Logistic Regression configurations, 72 Random Forest classifier configurations and 54 Random Forest regressor configurations. We also checked the rank and conditioning of the Linear Regression input matrices.

We defined both gaps so that a positive value means the model performed better on the training rows. For MAE, we subtracted the training score from the validation score. For macro F1, we subtracted the validation score from the training score. We counted an error as severe when a high-risk student was classified as low risk or vice versa.

## 5. Experimental results

The tables summarize the [saved results](results/). Unless marked as training scores, predictive metrics are arithmetic means across the validation folds. For severe error counts and rates, we pooled one out-of-fold prediction for each of the 3,391 eligible records. We calculated regression scores using bounded predictions at full precision and rounded only the values shown here.

### Pass-rate regression

The number after each model name shows how many features it received. The mean benchmark received five inputs.

| ID | Model | MAE | RMSE | R² | Train MAE | MAE gap | Risk macro F1 |
|---|---|---:|---:|---:|---:|---:|---:|
| R01 | Mean benchmark | 0.309471 | 0.366467 | -0.000015 | 0.309471 | -1.941e-07 | 0.087305 |
| R02 | Linear, 5 | 0.131446 | 0.192855 | 0.722547 | 0.131160 | 0.000286 | 0.705984 |
| R03 | Linear, 9 | 0.126569 | 0.189149 | 0.733024 | 0.126191 | 0.000378 | 0.701252 |
| R04 | Forest, 5 | 0.132569 | 0.209261 | 0.673447 | 0.069281 | 0.063288 | 0.674042 |
| R05 | Forest, 9 | 0.130032 | 0.206856 | 0.680879 | 0.068722 | 0.061310 | 0.683841 |
| R06 | Linear, 8 | 0.126274 | 0.189113 | 0.733131 | 0.125867 | 0.000407 | 0.701427 |
| R07 | Tuned forest, 9 | 0.119898 | 0.185706 | 0.742748 | 0.113713 | 0.006185 | 0.706161 |

### Shortlisted risk results

E10 and E11 predict a risk category directly, so they have no pass-rate MAE. R02, R06 and R07 first estimate the pass rate and then use it to determine risk.

| ID | Accuracy | Macro F1 | High recall | Medium F1 | Severe | Severe rate | Pass-rate MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| E10 | 0.760247 | 0.706550 | 0.749719 | 0.460930 | 53 | 1.563% | — |
| E11 | 0.745798 | 0.703332 | 0.755124 | 0.460075 | 44 | 1.298% | — |
| R02 | 0.793572 | 0.705984 | 0.699946 | 0.442674 | 76 | 2.241% | 0.131446 |
| R06 | 0.795045 | 0.701427 | 0.726882 | 0.418952 | 74 | 2.182% | 0.126274 |
| R07 | 0.800646 | 0.706161 | 0.771286 | 0.413366 | 73 | 2.153% | 0.119898 |

## 6. Key experimental findings

**Overfitting.** Tuning narrowed the gap between training and validation scores for both forests. The classifier’s macro F1 gap fell from 0.259001 (E08) to 0.019454 (E11), while the regressor’s MAE gap fell from 0.061310 (R05) to 0.006185 (R07). Validation macro F1 rose and validation MAE fell.

**Class weights and feature engineering.** With engineered features, balanced weights raised macro F1 for Logistic Regression (E04 to E05) but lowered it for the baseline Random Forest classifier (E08 to E09). When we tuned the Random Forest classifier, the best configuration (E11) used balanced weights.

Adding engineered features reduced MAE for both Linear Regression (R02 to R03) and Random Forest regression (R04 to R05). For Linear Regression, that improvement in pass-rate estimates came with a drop in risk macro F1.

**Collinearity.** We could calculate `unapproved_units` exactly by subtracting approved units from enrolled units. In every R03 fold, Scikit-learn reported rank 9 while our independent numerical check found rank 8. Once we removed that column in R06, both methods reported rank 8 out of 8.

This distinction matters because a model can have a small training-validation gap and still have unstable coefficients. With an ill-conditioned matrix, small changes in the data can lead to large changes in the coefficients. Overfitting shows up when predictive performance drops on unseen rows.

R07 splits observations using trees, so it doesn’t need to solve for linear coefficients. We compared five and nine features in the forest search. The nine-feature configuration performed best.

## 7. Final model selection rationale

We chose R07 because it had the lowest observed regression MAE and every validation prediction fell within the valid pass-rate range. Its risk macro F1 was close to E10’s, and it identified the largest share of high-risk students on the shortlist. Across the wider set of experiments, E02 and E04 both achieved higher accuracy and high-risk recall than R07. These comparisons don’t establish statistical significance.

The backend needs to return both a pass rate and a risk label. If we used two independent models, the classifier could flag a student as high risk even when the estimated pass rate placed them in the low-risk group. Deriving the label from the same rate keeps the outputs consistent and gives us a single pipeline to integrate. The direct classifiers remain useful for comparing how well we identify medium-risk students and how often we make severe errors.

## 8. Selected hyperparameters

To reconstruct R07, start with `ml.academic.tune_regression.build_pipeline()`. The builder uses the baseline forest defaults, so apply the [saved parameters](results/best_regression_parameters.json) from the [top-ranked grid configuration](results/regression_grid_search.csv). Keep feature engineering enabled and scaling disabled.

| Setting | Frozen values |
|---|---|
| Tree structure | `n_estimators=200`, `max_depth=12`, `min_samples_split=2`, `min_samples_leaf=20` |
| Split and sampling | `max_features=0.8`, `criterion="squared_error"`, `bootstrap=True` |
| Execution | `random_state=42`, `n_jobs=1` |

## 9. Proposed prediction output policy

1. Check that all five inputs are finite, nonnegative numbers. Enrolled units must be greater than zero, and approved units cannot exceed enrolled units.
2. Use the pipeline to predict the pass rate.
3. Reject non-finite predictions.
4. Bound the prediction to [0, 1].
5. Round the reported `predicted_pass_rate` to four decimal places.
6. Derive `risk_level` from that same reported value.
7. Return both fields in the provider's [academic result](../../docs/api/schemas/AcademicPredictionResponse.json).

| Risk | Reported pass rate |
|---|---|
| high | 0.00 ≤ rate < 0.40 |
| medium | 0.40 ≤ rate < 0.70 |
| low | 0.70 ≤ rate ≤ 1.00 |

The order of these steps matters near a threshold. For example, 0.69996 rounds to 0.7000. If we assigned risk before rounding, a lecturer would see a medium-risk label next to a pass rate in the low-risk range.

In cross-validation, we used bounded rates without rounding. We still need to verify the proposed sequence during final implementation and independent evaluation.

**Illustrative example.** The hypothetical result below shows how the rounding rule works. It was not generated by a model. We’ve omitted the rest of the API response.

```json
{
  "input_features": {
    "curricular_units_enrolled": 6,
    "curricular_units_approved": 4,
    "curricular_units_evaluations": 8,
    "curricular_units_grade": 12.5,
    "curricular_units_without_evaluations": 0
  },
  "result": {"predicted_pass_rate": 0.7000, "risk_level": "low"}
}
```

## 10. Limitations

Medium-risk students remain difficult to identify. R07 also made 73 severe errors, compared with 53 for E10 and 44 for E11. Of the 743 students who were actually at high risk, R07 classified 58 as low risk. E11 made that error for 31 students. Lecturers should consider each student’s circumstances before acting on a prediction.

We defined the risk thresholds for this project. They have yet to be validated by an institution. The dataset reflects one educational context, so other institutions would need to validate the model locally. We also cannot calculate a pass rate for students who enrol in no second-semester units.

All results come from cross-validation on the training data. For E10, E11 and R07, we used the same folds to tune the models and report their performance. Those estimates may be optimistic. We don’t yet know how the models will perform on the independent held-out data.

## 11. Reproducibility and next steps

We used the source at commit `60342ce` with Python 3.12.16 and the following [pinned dependencies](../../requirement.txt) — pandas 2.3.3, scikit-learn 1.5.2, joblib 1.6.0 and NumPy 2.5.5.

To reproduce the experiments, run these commands from the repository root in a separate working copy. The commands write result files, so a separate copy preserves the evidence used for this decision.

```powershell
.\.venv\Scripts\python.exe -m ml.academic.train
.\.venv\Scripts\python.exe -m ml.academic.verify_baseline
.\.venv\Scripts\python.exe -m ml.academic.tune
.\.venv\Scripts\python.exe -m ml.academic.train_regression
.\.venv\Scripts\python.exe -m ml.academic.investigate_collinearity
.\.venv\Scripts\python.exe -m ml.academic.tune_regression
```

Next, we need to fit the frozen pipeline on all eligible training records, implement and test the output policy, and evaluate the model on the independent test set. We also need to serialize the model, verify that it reloads correctly, add automated tests, prepare evaluation visualizations and complete backend integration and handover.
