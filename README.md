# 🩸 EDTA Cleaner – Gene Expression Quality Control in EDTA Blood

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.20616059.svg)](https://doi.org/10.5281/zenodo.20616059)

**Version 2.0.0**

A Streamlit app for automated quality control of gene expression profiles obtained from blood samples collected in EDTA tubes using a custom-trained Support Vector Machine (SVM) model.

The model was developed on internally generated experimental data. The app performs ΔCq normalisation (using three internal reference genes, *GAPDH*, *GUSB* and *PPIB*) and evaluates each sample using a fixed preprocessing and classification pipeline. PCA is used only for visualisation (2D projection). Classification is computed in the full feature space. Features include interactive PCA plots, two fixed operating thresholds (Safe and Relaxed), and Excel report export.

---

## 📋 Table of Contents

**A. Licence**

**B. Application usage**

1. 📥 Choose your preferred version
2. 🧪 Using EDTA Cleaner
3. 📊 Input Data & Data Format
4. ❌ Error Handling
5. 📁 Repository Structure
6. Contributions
7. 📑 Citation
8. ✉️ Contact

---

# A. Licence

This project is released under the MIT License.

Copyright (c) 2026 Vlasta Korenková.

See the [LICENSE](LICENSE) file for details.

---

# B. Application usage

## 📥 Choose your preferred version

### 🖥️ EDTA Cleaner for Windows – Quick Start

For users who want to run the application without installing Python or Conda.

📖 [Download and installation instructions](EDTA_Cleaner_Windows/README.txt)

---

### 💻 EDTA Cleaner – Development

For users who want to run the application using Python, explore the source code or reproduce the analyses presented in the article.

This version includes:

- Application source code
- Experimental datasets
- Trained SVM model and PCA
- Safe and Relaxed operating thresholds
- Four Jupyter notebooks with saved outputs and figures
- Example input files

📖 [Installation instructions](EDTA_Cleaner_Development/README.md)

---

## 🧪 Using EDTA Cleaner

### ◀️ Left sidebar

**1. Choose one of three input options**

- **Built-in example** – select **Use built-in example dataset (demo only)** to test the application with 92 samples.
- **Example files** – click **Browse files** and select a file from `Examples` (Windows Quick Start) or `data_for_testing` (Development). Use `Article_example.xlsx` to reproduce the case study (69 samples).
- **Your own data** – click **Browse files** and upload your CSV or Excel (.xlsx) file. See **File requirements**.

**2. Choose an operating threshold**

- **Safe threshold (default)** – none of the nine POOR samples in TEST2 passed.
- **Relaxed threshold** – one of the nine POOR samples in TEST2 passed.

### 🖥️ Main panel

**3. Run the prediction**

- Review the normalised ΔCq values and the PCA plot.
- Scroll down and click **Run Prediction**.
- Review the SVM decision-boundary plot and the results table.

**4. Interpret the results**

- **PASS** – the sample score is above the selected threshold.
- **FLAG** – the sample score is at or below the selected threshold.

**5. Export the results**

- Scroll down and click **Download Results (.xlsx)**.

---

## 📊 Input Data & Data Format

- Upload a **CSV or Excel (.xlsx)** file with one sample per row.
- The first column must be named `sample` and contain unique sample IDs.
- Enter non-normalised Cq values for seven marker genes and three reference genes (*GAPDH*, *GUSB* and *PPIB*).
- Missing values are not allowed. Decimal commas are automatically converted to dots.

**Required columns**

```text
sample, BTG3, CD69, CXCR1, CXCR2, FCGR3A, GAPDH, GUSB, JUN, PPIB, STEAP4
```

The application automatically normalises Cq values.

**ΔCq = Cq_gene − mean(Cq_GAPDH, Cq_GUSB, Cq_PPIB)**

### 📁 Data folders

- `data/` – datasets required for running the application and reproducing the analyses. Do not modify or delete these files.
- `data_for_testing/` – example files for users to test the application and prepare their own input data.

In the Windows Quick Start version, the example files are available in the `Examples` folder.

---

## ❌ Error Handling

Upload the example files individually using **Browse files** to test error handling.

- **Windows Quick Start:** `Examples/Error_examples/`
- **Development:** `data_for_testing/Error_examples/`

| Example file | Description | Expected behaviour |
|---|---|---|
| `missing_col.csv` | Missing reference gene (*PPIB*) | Warning |
| `mixed_types.csv` | Non-numeric Cq values | Warning |
| `with_NANA.csv` | Missing Cq values | Warning |
| `extra_cols.csv` | Two additional columns | Accepted – extra columns are ignored |

Correct the reported errors and upload the file again. Restarting the application is not necessary.

---

## 📁 Repository Structure

The repository contains the following key components:

### 📁 EDTA_Cleaner_Windows/

- `README.txt` — Windows Quick Start instructions

The complete Windows application is available as a ZIP file in [GitHub Releases](https://github.com/vlastaxiv/EDTA_Cleaner/releases).

### 📁 EDTA_Cleaner_Development/

- `src/` — Streamlit app and utility scripts
- `models/` — saved trained model pipeline (`final_pipeline_v2_2026-12-17.joblib`), PCA object (`pca2_164_2026-12-17.joblib`), and operating thresholds (`safe_threshold.json` and `relaxed_threshold.json`)
- `notebooks/` — four Jupyter notebooks used for model development, evaluation and figure generation. All four notebooks include saved outputs and figures, allowing users to inspect the results without rerunning the analyses.
- `data/` — input datasets used for model training, testing and case study analysis
  - `train_164_data.csv` — processed input data (ΔCq values) used for model training.
  - `train_164_data_cleaned.csv` — processed input data used for model selection and cross-validation.
  - `test1_data.csv` and `test2_data.csv` — data from the same 23 samples measured in two separate experiments.
  - `unknown_only.csv` — normalised data for the 69 case-study samples.
  - `example_new_samples.csv` — built-in demo dataset containing 92 samples.
- `data_for_testing/` — example files for user testing and upload validation
  - `excel_test1_set.xlsx` — TEST1 samples.
  - `excel_test2_set.xlsx` — TEST2 samples.
  - `excel_unknown_test2.xlsx` and `excel_unknown_test2.csv` — the same 92 samples as in the built-in demo dataset, provided as non-normalised Cq values.
  - `Article_example.xlsx` — non-normalised Cq values for the 69 samples analysed in the case study. A detailed description of this example and the corresponding results can be found in the article.
  - `Error_examples/` — example files for testing input validation and error handling.
- `run_streamlit.py` — script for starting the application
- `src/requirements.txt` — list of required Python packages
- `src/environment.yml` — Conda environment specification
- `README.md` — installation instructions

### 📄 Additional files

- `CITATION.cff` — software citation information
- `LICENSE` — MIT licence
- `README.md` — project documentation (this file)

---

## Contributions

This repository is not open for external contributions. For any issues or questions, please contact the author directly.

---

## 📑 Citation

If you use EDTA Cleaner, please cite the archived software release.

*Korenková V. (2026). EDTA Cleaner (v2.0.0). Zenodo. <https://doi.org/10.5281/zenodo.25532246>*

If you use this code or parts of this pipeline in your own work or publication, please cite the associated article.

[Full citation will be added here once published]

---

## ✉️ Contact

For questions or support, please contact ctrnacta@yahoo.com.  

_Last updated: 2026-12-22_
