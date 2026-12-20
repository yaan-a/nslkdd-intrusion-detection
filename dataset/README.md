# NSL-KDD dataset

| File | Rows | Contents |
| --- | --- | --- |
| `KDDTrain+.csv` | 125,973 | Official training file |
| `KDDTest+.csv` | 22,544 | Official test file; 17 of its attack types are not in the training file |
| `NSL-KDD_merged.csv` | 148,517 | Both files plus a `source_file` column, for the paper protocol |
| `sample_inputs.csv` | 2 | Two unlabelled records with the 34 model inputs |

Every column is described in [DATA_DICTIONARY.md](DATA_DICTIONARY.md).

## Preprocessing scripts

Run from the repository root, with pandas installed:

```bash
python dataset/scripts/convert_nslkdd.py   # raw KDDTrain+.txt / KDDTest+.txt -> CSV with headers
python dataset/scripts/verify_nslkdd.py    # row counts, missing values, categories
python dataset/scripts/merge_nslkdd.py     # build NSL-KDD_merged.csv
```

The CSV files are already in this folder. `convert_nslkdd.py` is needed only to
start again from the raw `.txt` files, which are not stored here
([Kaggle mirror](https://www.kaggle.com/datasets/hassan06/nslkdd)).

## Source and terms

Canadian Institute for Cybersecurity, University of New Brunswick
(<https://www.unb.ca/cic/datasets/nsl.html>). Redistribution is allowed provided
the dataset and Tavallaee et al. (2009) are cited; the full citation is in the
[main README](../README.md#citation-and-credits).
