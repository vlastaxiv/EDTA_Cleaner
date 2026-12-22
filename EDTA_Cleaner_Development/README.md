# 🩸 EDTA Cleaner – Development

**Version 2.0.0**

This folder contains the application source code, experimental datasets, trained model and Jupyter notebooks used for model development and evaluation.

📖 [Full documentation – EDTA Cleaner](https://github.com/vlastaxiv/EDTA_Cleaner#readme)

---

## 📋 Table of Contents

1. Download the Repository
2. Installation
3. Regular usage of EDTA Cleaner
4. Model Development in Jupyter Notebooks
5. Model files

---

## 📥 Download the Repository

### Step 1 – Download the files

1. Open the [EDTA Cleaner GitHub repository](https://github.com/vlastaxiv/EDTA_Cleaner).
2. Click the green **Code** button.
3. Select **Download ZIP**.
4. Save the ZIP file to your computer.
5. Extract the ZIP file.
6. Open the extracted folder and locate `EDTA_Cleaner_Development`.

Keep this folder in one location after installation.

[EDTA Cleaner on Zenodo](https://doi.org/10.5281/zenodo.20616059)

### Step 2 – Open the project folder in a terminal

- **Visual Studio Code:** Open the `EDTA_Cleaner_Development` folder via **File → Open Folder**, then select **Terminal → New Terminal**.
- **Windows:** Open the `EDTA_Cleaner_Development` folder in File Explorer, type `powershell` in the address bar and press Enter.
- **macOS and Linux:** Open Terminal, type `cd` followed by a space, drag the `EDTA_Cleaner_Development` folder into the terminal and press Enter.

All subsequent commands should be entered in this terminal.

---

## 💻 Installation

### Step 3 – Check whether Conda is installed

```text
conda --version
```

If Conda is installed, you should see a version number, for example:

```text
conda 25.5.1
```

The `(base)` prefix in your terminal is normal.

If the command is not recognised, install [Miniconda](https://www.anaconda.com/download/success), restart your terminal and repeat the command above.

### Step 4 – Create the Conda environment

```text
conda env create -n edta_cleaner -f src/environment.yml
```

This step is required only once and may take several minutes.

**Note:** During installation, Conda may display `Solving environment` for several minutes without any visible progress. This is normal. Please wait and do not close the terminal.

When the installation is complete, you will see a message explaining how to activate the environment.

---

## 💻 Regular usage of EDTA Cleaner

If you have already downloaded the project and created the Conda environment, **START HERE** each time you want to run the application.

Open a terminal in the `EDTA_Cleaner_Development` folder.

**1. Activate the Conda environment**

```powershell
conda activate edta_cleaner
```

After activation, `(edta_cleaner)` should appear at the beginning of the command line instead of `(base)`.

**2. Start the application**

```powershell
python run_streamlit.py
```

The application should open automatically in your default web browser. The first launch may take a little longer.

If the application does not open automatically, copy the local URL displayed in the terminal into your browser. It usually looks like this:

```text
http://localhost:8501
```

Keep the terminal open while using the application.

📖 [How to use EDTA Cleaner](https://github.com/vlastaxiv/EDTA_Cleaner#readme)

### ⚠️ Startup issues on Windows

If the application fails to start and displays the following error:

```text
ssl.SSLError: [ASN1: NOT_ENOUGH_DATA] not enough data
```

Start the application using the provided launcher:

```powershell
python run_streamlit.py
```

This launcher avoids a known issue with malformed certificates in the Windows certificate store.

---

## 🔬 Model Development in Jupyter Notebooks

The SVM model was developed using gene expression profiles obtained from blood samples collected in EDTA tubes.

All four notebooks include saved outputs and figures, allowing users to inspect the results without rerunning the analyses.

### Running the Jupyter notebooks

1. Open a terminal in the `EDTA_Cleaner_Development` folder.
2. Activate the Conda environment.

```text
conda activate edta_cleaner
```

3. Start Jupyter Notebook.

```text
jupyter notebook
```

4. Open the `notebooks` folder in your browser.
5. Select the notebook you want to inspect or run.

### 1️⃣ 1_SVM_model_kernel.ipynb

- kernel screening (polynomial vs RBF) on donor-disjoint folds using threshold-free evaluation ROC/AUC
- selection of final hyperparameters

### 2️⃣ 2_SVM_model_development.ipynb

- final model development: training of the fixed pipeline (StandardScaler + polynomial-kernel SVM)
- evaluates the model on TEST1 and TEST2
- sets the Safe threshold to the highest score among POOR samples in DEV-164 and TEST2
- sets the Relaxed threshold to the second-highest score among the nine POOR samples in TEST2
- saves both thresholds as JSON files in `models/`

### 3️⃣ 3_SVM_decision_boundary.ipynb

- applies the trained model to DEV-164, TEST1, TEST2 and UNKNOWNS-69
- uses the unchanged final model (`final_pipeline_v2_2026-12-17.joblib`) together with the predefined thresholds (no retraining or recalibration)
- assigns PASS to 42 of 69 case-study samples at the Safe threshold and 46 at the Relaxed threshold
- visualises the decision boundary in PCA space by evaluating the full-space classifier on a PCA grid mapped back to the original feature space (PCA is used for plotting only; classification is performed in the 7D marker space)

### 4️⃣ 4_tumour_marker_case_study_silhouette.ipynb

- runs independently with the included Safe and Relaxed threshold predictions from notebook 3
- reproduces the tumour-marker case-study analysis for UNKNOWNS-69
- computes shared PC1-PC2 PCA projections for Fig. 5 and full-space silhouette scores for the manuscript and Additional file 13
- performs stratified random-removal analysis to test whether the EDTA Cleaner-filtered improvement exceeds arbitrary sample removal
- compares EDTA Cleaner, RIN and combined filtering at both thresholds
- uses the case-study CSV files stored in `data/`

---

## 📦 Model files

The pipelines are stored in the `models/` directory.

- `final_pipeline_v2_2026-12-17.joblib` — deployed classification pipeline
- `pca2_164_2026-12-17.joblib` — PCA model used only for 2D visualisation
- `safe_threshold.json` — Safe threshold
- `relaxed_threshold.json` — Relaxed threshold

The app loads the trained model, PCA and both operating thresholds from `models/`.

---

*Last updated: 2026-12-22*
