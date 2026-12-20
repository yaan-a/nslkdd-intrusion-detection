# Research code and results

Training, evaluation and analysis code for the NSL-KDD study. Run every command
from the repository root. The deployed service is in `ml-service/`; see the
[main README](../README.md).

Two evaluation protocols are used:

| Protocol | Command | Description |
| --- | --- | --- |
| Paper | `replicate_nslkdd.py --merged-csv ...` | Merged data, random 80:20 split, as in the paper |
| Official | `export_model.py` | Train on `KDDTrain+`, test on `KDDTest+`, which contains attack types unseen in training |

The paper compares Logistic Regression, KNN, Naive Bayes, Decision Tree, Random
Forest and SVM. The stacking and family models are this project's additions, and
the SVM experiments are not replicated.

## Setup

Run everything inside a local Python virtual environment.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r research\requirements.txt
```

The committed model bundle `ml-service\model\nslkdd_model.pkl` was created with
scikit-learn 1.9.1. Loading it with a different scikit-learn version prints an
`InconsistentVersionWarning`. In a test with scikit-learn 1.8.0 the results were
identical, but use 1.9.1 to reproduce results exactly.

Quick smoke test:

```powershell
python research\replicate_nslkdd.py --merged-csv dataset\NSL-KDD_merged.csv --sample 20000
```

Here, `--merged-csv` tells `replicate_nslkdd.py` to use the existing merged
file and run the paper protocol. It does not merge files and it is not needed
again when `dataset\NSL-KDD_merged.csv` already exists.

Full paper-protocol run, all models including the proposed stacking model:

```powershell
python research\replicate_nslkdd.py --merged-csv dataset\NSL-KDD_merged.csv
```

Save the fitted stacking model and preprocessing as a PKL:

```powershell
python research\replicate_nslkdd.py --merged-csv dataset\NSL-KDD_merged.csv --save-pkl
```

The default output is `research\results\nslkdd_stacking_proposed.pkl`. Use `--pkl-out path\to\model.pkl` to choose a different path.

Build the official-protocol bundle for the Streamlit app:

```powershell
python research\export_model.py
streamlit run research\app_streamlit.py
```

`export_model.py` expects the official files `dataset\KDDTrain+.csv` and
`dataset\KDDTest+.csv` by default. It writes the fitted inference bundle to
`ml-service\model\nslkdd_model.pkl` and its evaluation metrics to `ml-service\model\metrics.json`.
The Streamlit app loads that bundle and provides a form for classifying one
network connection at a time. The app's **Model** selector also supports
`ml-service\model\nslkdd_stacking_proposed.pkl`, the stacking model saved by the paper
protocol. Its metrics are read from `research\results\metrics_paper.csv`, while the
input defaults and ranges are derived from `dataset\NSL-KDD_merged.csv`.
The app displays the selected model's evaluation metrics and can randomize test
inputs.

If the files are stored elsewhere, pass their paths explicitly:

```powershell
python research\export_model.py --train path\to\KDDTrain+.csv --test path\to\KDDTest+.csv
streamlit run research\app_streamlit.py
```

Keep the terminal running while using the app, then open the local URL shown by
Streamlit (normally `http://localhost:8501`). Dependencies for both scripts
are in `requirements.txt`.

### What `export_model.py` exports

The script does **not** train several models and select the one with the best
test score. It always trains the project's official stacking model using:

- Random Forest (`n_estimators=100`)
- Decision Tree
- K-Nearest Neighbors (`n_neighbors=5`)
- Bernoulli Naive Bayes
- Logistic Regression as the final estimator

The base models are combined by `StackingClassifier` with five-fold
cross-validation and probability-based stacking. The script fits the scaler on
the official training data and fits categorical encoders using categories from
both official files, evaluates the resulting fixed stacking model on the
official test data, and exports the model together with encoders, scaler,
feature lists, input defaults/ranges, and evaluation metrics. Therefore,
`ml-service\model\nslkdd_model.pkl` is the **proposed stacking model**, not an automatically
chosen “best model.”

The two original files can also be used directly with the same paper protocol:

```powershell
python research\replicate_nslkdd.py --train dataset\KDDTrain+.csv --test dataset\KDDTest+.csv
```

### Per-attack-type analysis

```powershell
python research\analyze_attack_types.py
```

Loads `ml-service\model\nslkdd_model.pkl` (it does not retrain), applies the same
preprocessing as `export_model.py` to `KDDTest+`, and writes
`research\results\per_attack_recall.csv` and `research\results\per_family_recall.csv`. The script
checks its confusion matrix against the one stored in the bundle and stops
without writing anything if they differ. If `dataset\KDDTrain+.csv` or
`dataset\KDDTest+.csv` are missing, it recovers the official split from the
`source_file` column of the merged file.

### Run the unit tests

```powershell
cd research
python -m unittest discover -s tests -v
```

Deactivate the environment when finished:

```powershell
deactivate
```

## Results

### Official protocol (train on `KDDTrain+`, test on `KDDTest+`)

Stacking model, from `ml-service/model/metrics.json` (22,544 test records: 9,711 normal and
12,833 attacks):

| Accuracy | Precision | Recall | F1     | ROC-AUC |
| -------- | --------- | ------ | ------ | ------- |
| 78.35%   | 96.72%    | 64.15% | 77.14% | 0.9742  |

Confusion matrix: TN = 9,432, FP = 279, FN = 4,601, TP = 8,232.

The model rarely raises false alarms (high precision) but misses about 36% of
attacks (low recall) on this test set, which includes attack types absent from
the training data.

### Per-attack-type recall: official protocol (KDDTest+)

Stacking model, threshold 0.5, 12,833 attack records across 37 attack types, of
which 17 do not appear in `KDDTrain+`. Overall recall is 64.15%. Full results:
`research/results/per_attack_recall.csv` and `research/results/per_family_recall.csv`.

By attack family and by whether the attack type appears in `KDDTrain+`:

| Group                  | Attack types | Records | Recall | Missed |
| ---------------------- | ------------ | ------- | ------ | ------ |
| DoS                    | 11           | 7,460   | 81.9%  | 1,352  |
| Probe                  | 6            | 2,421   | 81.9%  | 438    |
| R2L                    | 13           | 2,885   | 4.6%   | 2,753  |
| U2R                    | 7            | 67      | 13.4%  | 58     |
| Types seen in training | 20           | 9,083   | 76.2%  | 2,163  |
| Types not in training  | 17           | 3,750   | 35.0%  | 2,438  |

Family and seen/unseen combined:

| Family | Seen in training: records, recall | Not in training: records, recall |
| ------ | --------------------------------- | -------------------------------- |
| DoS    | 5,741, 99.8%                      | 1,719, 22.1%                     |
| Probe  | 1,106, 100.0%                     | 1,315, 66.7%                     |
| R2L    | 2,199, 3.7%                       | 686, 7.3%                        |
| U2R    | 37, 10.8%                         | 30, 16.7%                        |

The ten attack types with the most missed records:

| Attack type     | Family | In `KDDTrain+` | Records | Detected | Recall |
| --------------- | ------ | -------------- | ------- | -------- | ------ |
| guess_passwd    | R2L    | yes            | 1,231   | 1        | 0.1%   |
| warezmaster     | R2L    | yes            | 944     | 77       | 8.2%   |
| processtable    | DoS    | no             | 685     | 105      | 15.3%  |
| apache2         | DoS    | no             | 737     | 273      | 37.0%  |
| mscan           | Probe  | no             | 996     | 562      | 56.4%  |
| snmpguess       | R2L    | no             | 331     | 0        | 0.0%   |
| mailbomb        | DoS    | no             | 293     | 0        | 0.0%   |
| snmpgetattack   | R2L    | no             | 178     | 0        | 0.0%   |
| httptunnel      | R2L    | no             | 133     | 46       | 34.6%  |
| buffer_overflow | U2R    | yes            | 20      | 3        | 15.0%  |

Observations (descriptive; causes have not been investigated):

- DoS and Probe attacks are detected almost perfectly when the attack type is
  in the training data, and much less well when it is not.
- R2L and U2R attacks are detected poorly whether or not the type appears in
  training.
- Seen-in-training does not mean well-represented: `guess_passwd` has 53 records
  in `KDDTrain+` and 1,231 in `KDDTest+`, and `warezmaster` has 20 and 944.
- Some unseen types are detected well (`saint`: 315 of 319), others not at all
  (`mailbomb`: 0 of 293).

Limits: U2R has only 67 test records and several attack types have fewer than
20, so those rates are noisy. The family assignment uses the mapping in
`analyze_attack_types.py`; a few attack names (for example `worm`) are
classified differently in some papers. These numbers describe the stacking
model only, not the paper's Random Forest or SVM models.

### Attack-family model (multiclass): official protocol

`export_family_model.py` trains a second model that names the attack family:
`normal`, `DoS`, `Probe`, `R2L` or `U2R`, using the family mapping in
`analyze_attack_types.py`. This model is this project's addition; the paper
only covers binary detection.

- Model: Random Forest, 200 trees, `class_weight="balanced_subsample"`
  (training has 67,343 normal rows but only 995 R2L and 52 U2R rows).
  Settings were fixed in advance; nothing was tuned on `KDDTest+`.
- Preprocessing is not refitted: the script reuses the binary bundle's
  encoders, scaler and 34 kept features, so one API request produces one
  feature vector for both models. The binary model is unchanged.
- Output: `ml-service/model/nslkdd_family_model.pkl` (7.7 MB),
  `research/results/family_metrics.json`, `research/results/family_confusion_official.csv`.

```powershell
python research\export_family_model.py
```

**Hold-out inside `KDDTrain+`** (stratified 80:20, attack types shared between
the parts): accuracy 99.9%, macro-F1 97.5%.

| Family | Precision | Recall | F1 | Records |
| ------ | --------- | ------ | -- | ------- |
| normal | 99.8% | 100.0% | 99.9% | 13,469 |
| DoS | 100.0% | 100.0% | 100.0% | 9,186 |
| Probe | 100.0% | 99.6% | 99.8% | 2,331 |
| R2L | 99.5% | 96.0% | 97.7% | 199 |
| U2R | 90.0% | 90.0% | 90.0% | 10 |

**Official protocol** (train on all of `KDDTrain+`, test on `KDDTest+`):
accuracy 73.9%, macro-F1 48.0%.

| Family | Precision | Recall | F1 | Records |
| ------ | --------- | ------ | -- | ------- |
| normal | 63.5% | 97.3% | 76.9% | 9,711 |
| DoS | 96.2% | 76.5% | 85.2% | 7,460 |
| Probe | 87.0% | 61.8% | 72.3% | 2,421 |
| R2L | 66.7% | 0.1% | 0.3% | 2,885 |
| U2R | 40.0% | 3.0% | 5.6% | 67 |

Confusion matrix on `KDDTest+` (rows are the true family):

| True \ predicted | normal | DoS | Probe | R2L | U2R |
| --- | --- | --- | --- | --- | --- |
| normal | 9,454 | 70 | 186 | 0 | 1 |
| DoS | 1,726 | 5,706 | 28 | 0 | 0 |
| Probe | 771 | 154 | 1,496 | 0 | 0 |
| R2L | 2,870 | 0 | 9 | 4 | 2 |
| U2R | 63 | 0 | 0 | 2 | 2 |

Family recall split by whether the attack type appears in `KDDTrain+`:

| Family | Seen in training: records, family recall | Not in training: records, family recall |
| ------ | --- | --- |
| DoS | 5,741, 99.4% | 1,719, 0.0% |
| Probe | 1,106, 99.9% | 1,315, 29.7% |
| R2L | 2,199, 0.2% | 686, 0.0% |
| U2R | 37, 2.7% | 30, 3.3% |

Observations (descriptive; causes have not been investigated):

- DoS and Probe are recognised almost perfectly when the attack type was seen
  in training, and poorly when it was not. Unseen DoS types (for example
  `apache2`, `processtable`, `mailbomb`) are almost all predicted `normal`.
- R2L and U2R are almost never recognised on `KDDTest+`, even for attack types
  that appear in training. The binary model shows the same weakness (4.6% and
  13.4% recall). The family label is therefore not useful for these families,
  and a `normal` family prediction does not rule out an R2L or U2R attack.
- The large gap between the hold-out and official results matches the gap seen
  for the binary model.

### Paper protocol (merged data, random 80:20 split)

Produced by `replicate_nslkdd.py --merged-csv dataset\NSL-KDD_merged.csv` on the
merged file (148,517 rows). Random 80:20 split: 118,813 training and 29,704
test records (48.1% attacks in both). VIF filtering dropped 8 features, leaving 32.

| Model               | Accuracy | Precision | Recall | F1    | ROC-AUC | 5-fold CV acc. | Paper accuracy |
| ------------------- | -------- | --------- | ------ | ----- | ------- | -------------- | -------------- |
| Logistic Regression | 92.84    | 94.04     | 90.89  | 92.44 | 0.9756  | 92.58 ± 0.51   | 96.72          |
| K-NN                | 98.72    | 98.86     | 98.49  | 98.67 | 0.9965  | 97.64 ± 0.06   | >99            |
| Naive Bayes         | 91.89    | 95.40     | 87.36  | 91.21 | 0.9786  | 91.87 ± 0.31   | 89.71          |
| Decision Tree       | 99.43    | 99.37     | 99.45  | 99.41 | 0.9945  | 98.98 ± 0.19   | ~97            |
| Random Forest       | 99.59    | 99.73     | 99.41  | 99.57 | 0.9999  | 99.30 ± 0.08   | 99.87          |
| Stacking (proposed) | 99.59    | 99.70     | 99.44  | 99.57 | 0.9999  | 99.33 ± 0.11   | not in paper   |

The stacking model matches, but does not exceed, Random Forest on this split.
"Paper accuracy" is the value reported in the paper (some are given only
approximately). The paper's SVM results are not replicated here.

### Comparison

Under the paper's protocol all six models reach 91.9% to 99.6% accuracy. Under
the official protocol the stacking model reaches 78.35% accuracy and 64.15%
recall. The two runs differ in more than the split:

- the paper-protocol run keeps 32 features after VIF filtering, while the
  official-protocol export keeps 34;
- the other models have not yet been evaluated under the official protocol.

The gap therefore cannot be attributed to the split alone. The per-attack-type
results above show that the official-protocol misses are concentrated in R2L and
U2R attacks and in attack types absent from training, but they describe one
model on one test set. Evaluating all models under one protocol with identical
features is tracked in issue #3.

## Attack family and advisory guidance

`POST /predict` also returns, when `ml-service/model/nslkdd_family_model.pkl` is present:

- `family`: the predicted family, its probability and all five family
  probabilities, and `agrees_with_binary`, which is false when one model says
  normal and the other says attack.
- `advisory`: guidance for a human analyst. **The system never blocks,
  quarantines or remediates traffic.** Every advisory carries
  `"automated_action": "none"` and a notice saying so; `/health` reports the
  same. Statuses:
  - `not_applicable`: no attack predicted; no guidance.
  - `family`: an attack family was predicted. Returns general first steps
    for any suspected attack (`general`) and that family's description,
    `act_now` steps, `prevent` steps and references. `low_confidence` is true when the
    binary model disagrees.
  - `unclassified_attack`: the binary model flags an attack but the family
    model predicts normal. Returns the general steps, says to escalate to an
    analyst, and adds the guidance for the most probable attack family with
    `low_confidence: true` and its probability.
  - `family_unavailable`: the family model is not loaded; general steps only.

  Every guidance block carries `reviewed: true/false`. The interface labels
  unreviewed text "Draft".

Guidance lives in `ml-service/knowledge/attack_guidance.json`, one entry per
family. Each entry has a description, two lists of steps, references (MITRE
ATT&CK techniques and NIST SP 800-61 Rev. 3) and a review record. The steps
are split into `act_now` (what to do while an attack is suspected or under
way) and `prevent` (hardening and preparation so it does not happen again).
The interface shows them under **Act now** and **Prevent in future**. **Each
family has 6 to 8 draft steps, written with AI assistance from the
MITRE ATT&CK mitigation and detection entries and NIST SP 800-61 Rev. 3, plus
three general first steps from NIST SP 800-61 Rev. 3. None is reviewed yet, so
the app shows them labelled "Draft, not yet reviewed".** Every item ends with
its source, for example `[MITRE T1046, M1042]`, and each family entry has
`notes_for_reviewer` about attacks that date from the 1990s.

To review an entry, check each item against its source, then set
`review.status` to `"reviewed"` and fill in `reviewed_by` and `review_date`.
Once all three are set, the API returns `reviewed: true` and the interface
shows "Reviewed by … on …" instead of the draft label.
`ml-service/tests/test_family_advisory.py` checks that a reviewed entry has a
reviewer, a date and recommendations, and that every item cites a source
listed in its entry.

The Angular interface shows the family probabilities and the advisory in
separate panels, and labels the guidance as advisory with no automated action.

The record catalogue is a fixed pool of 200 real `KDDTest+` records (40 per
family, seed 42), stored in `backend-php/data/records.json` and created by
`python ml-service/make_random_samples.py`. The interface shows the true attack
type next to the prediction, so both correct results and misses are visible.
