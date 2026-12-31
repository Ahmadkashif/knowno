# Data sources

| Source | What is used | Licence | In this repo |
|---|---|---|---|
| CLINC150, https://github.com/clinc/oos-eval, file `data/data_full.json` | Questions with their topic, and questions outside all topics | "Creative Commons Legal Code, Attribution 3.0 Unported", read in the file `LICENSE` of that repo. https://creativecommons.org/licenses/by/3.0/ | `src/knowno/data/bank.csv` (1,500 training questions of the 15 banking topics) and `bank_questions.csv` (450 test questions of those topics and the 1,000 outside test questions). The licence text is beside them in `LICENSE-CLINC150` |

- Credit: Stefan Larson, Anish Mahendran, Joseph J. Peper, Christopher Clarke, Andrew Lee, Parker Hill, Jonathan K. Kummerfeld, Kevin Leach, Michael A. Laurenzano, Lingjia Tang and Jason Mars, "An Evaluation Dataset for Intent Classification and Out-of-Scope Prediction", EMNLP-IJCNLP 2019, https://www.aclweb.org/anthology/D19-1131/
- Fetched on 2026-12-31, once, with a generic client name (`scripts/fetch.sh`, which also checks the file's SHA-256).
- Changes made: 15 of 150 topics were picked and written as CSV (`scripts/make_example.py`). The text is unchanged. The authors have not endorsed this tool.
- `study/` holds only scores.
- The library scikit-learn is installed by `uv`, not copied. It is BSD 3-Clause.
