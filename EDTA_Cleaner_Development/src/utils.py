import os
import json
import pandas as pd
import joblib
import numpy as np
import altair as alt
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import io
import importlib
from functools import lru_cache
import importlib
from pathlib import Path

# Paths for Data Files
# Project root and data directory
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
TRAIN_DATA_PATH = DATA_DIR / "train_164_data.csv"
EXAMPLE_DATA_PATH = DATA_DIR / "example_new_samples.csv"

# Constants for Upload
REFERENCE_GENES = ["GAPDH", "GUSB", "PPIB"]
UPLOAD_COLUMNS = [
    "sample",
    "BTG3",
    "CD69",
    "CXCR1",
    "CXCR2",
    "FCGR3A",
    "GAPDH",   # reference
    "GUSB",    # reference
    "JUN",
    "PPIB",    # reference
    "STEAP4"]
NUMERIC_UPLOAD_COLUMNS = [col for col in UPLOAD_COLUMNS if col != "sample"]

# Fixed operating thresholds
with (ROOT / "models" / "safe_threshold.json").open(encoding="utf-8") as handle:
    SAFE_THRESHOLD = float(json.load(handle)["SAFE_THRESHOLD"])
with (ROOT / "models" / "relaxed_threshold.json").open(encoding="utf-8") as handle:
    RELAXED_THRESHOLD = float(json.load(handle)["RELAXED_THRESHOLD"])
assert np.isfinite([SAFE_THRESHOLD, RELAXED_THRESHOLD]).all() and RELAXED_THRESHOLD < SAFE_THRESHOLD

# Cached Data Loaders
@lru_cache(maxsize=1)
def get_training_data() -> pd.DataFrame:
    """
    Load and cache the fixed training dataset.
    """
    return pd.read_csv(TRAIN_DATA_PATH)

@lru_cache(maxsize=1)
def get_example_data() -> pd.DataFrame:
    """
    Load and cache the example new-samples dataset.
    """
    return pd.read_csv(EXAMPLE_DATA_PATH)


# Pipeline Loader
def load_pipeline(pipeline_path: str):
    """
    Load and return a saved sklearn object used by the app.
    """
    return joblib.load(pipeline_path)


def read_excel_sample_ids(worksheet, column: int, n_samples: int) -> list:
    ids = []
    for (cell,) in worksheet.iter_rows(min_row=2, max_row=n_samples + 1, min_col=column, max_col=column):
        value = cell.value
        if value is None or value == "":
            ids.append(pd.NA)
            continue

        number_format = cell.number_format
        integer_id = type(value) is int or (type(value) is float and value.is_integer())
        if integer_id and number_format and set(number_format) == {"0"}:
            # Keep leading zeros from Excel's simple integer formats, such as 0000.
            width = len(number_format) + int(value < 0)
            value = str(int(value)).zfill(width)
        ids.append(str(value))
    return ids


def read_and_unify(file_buffer: io.BytesIO) -> pd.DataFrame:
    """
    Load raw data from CSV or Excel and unify decimal separators.
    """
    file_buffer.seek(0)
    filename = getattr(file_buffer, "name", "").lower()

    df = None
    # Excel files
    if filename.endswith((".xlsx", ".xls")):
        # Zkontrolujeme, zda je nainstalován openpyxl
        if importlib.util.find_spec("openpyxl") is None:
            raise ValueError("Excel support requires the 'openpyxl' library. Please install it via `pip install openpyxl`.")
        try:
            with pd.ExcelFile(file_buffer, engine="openpyxl") as excel:
                df = excel.parse()
                if not df.empty and "sample" in df.columns:
                    column = int(df.columns.get_loc("sample")) + 1
                    df["sample"] = read_excel_sample_ids(excel.book.worksheets[0], column, len(df))
        except Exception as e:
            raise ValueError(f"Cannot read Excel file: {e}")
    else:
        # Treat file as CSV
        file_buffer.seek(0)
        try:
            df = pd.read_csv(file_buffer, sep=None, engine="python")
            if not df.empty and "sample" in df.columns:
                file_buffer.seek(0)
                ids = pd.read_csv(file_buffer, sep=None, engine="python", usecols=["sample"],
                                  dtype=str, keep_default_na=False)["sample"]
                df["sample"] = ids.replace("", pd.NA)
        except pd.errors.EmptyDataError as e:
            raise ValueError("The uploaded table contains no samples.") from e
        except Exception as e:
            raise ValueError(f"Cannot read CSV file: {e}")

    if df.empty:
        raise ValueError("The uploaded table contains no samples.")

    # Normalize decimal separators only in the measured Cq columns.
    present_numeric_cols = [col for col in NUMERIC_UPLOAD_COLUMNS if col in df.columns]
    invalid_columns = []
    infinite_columns = []
    for col in present_numeric_cols:
        converted = pd.to_numeric(df[col].replace({',': '.'}, regex=True), errors="coerce")
        invalid_mask = converted.isna() & df[col].notna()
        if invalid_mask.any():
            invalid_columns.append(col)
        if np.isinf(converted).any():
            infinite_columns.append(col)
        df[col] = converted

    if invalid_columns:
        raise ValueError(
            "The uploaded table contains non-numeric values in these measured "
            f"columns: {sorted(invalid_columns)}. Please correct the table and "
            "upload it again. The 'sample' column may contain text, but all "
            "Cq/gene columns must contain numeric values."
        )
    if infinite_columns:
        raise ValueError(f"The uploaded table contains infinite Cq values in these columns: {sorted(infinite_columns)}.")

    return df



def validate_columns_presence(df: pd.DataFrame, required_cols: list[str])-> None:
    """
    Ensure that df contains all required columns, in any order.
    """
    missing = set(required_cols) - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

def check_missing(df: pd.DataFrame):
    """
    Check for missing values and raise an error if any are found.
    """
    total_missing = int(df.isna().sum().sum())
    if total_missing:
        raise ValueError(f"Data contain {total_missing} missing values. Please clean your input.")

def get_new_data(use_example: bool, new_file) -> pd.DataFrame:
    """
    Return either the example dataset (if use_example=True) or the uploaded file (CSV/XLSX)
    processed through unified reader, validation, and missing-value check.

    Raises:
        ValueError: if neither source is provided.
    """
    if use_example:
        df = get_example_data()
    elif new_file is not None:
        df = read_and_unify(new_file)
    else:
        raise ValueError("Please upload a CSV or Excel file or select the example dataset.")
    validate_columns_presence(df, UPLOAD_COLUMNS)
    check_missing(df)
    return df


# Validation for Pipeline Data
def validate_data(df: pd.DataFrame, required_cols: list) -> None:
    """
    Ensure the DataFrame contains the required columns. Raise ValueError if missing.
    """
    missing = [col for col in required_cols if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")


# Visualization Utilities
def create_pca_chart(calc_pipeline, pca2, df_train: pd.DataFrame, df_new: pd.DataFrame, expected_cols: list):
    """
    Altair PCA2 projection: train vs new samples.
    PCA2 is a standalone object (pca2_164_2026-12-17.joblib). Scaling is taken from calc_pipeline.
    """
    scaler = calc_pipeline.named_steps["scaler"]

    X_train_scaled = scaler.transform(df_train[expected_cols])
    X_new_scaled   = scaler.transform(df_new[expected_cols])

    pc_train = pca2.transform(X_train_scaled)
    pc_new   = pca2.transform(X_new_scaled)

    df_plot = pd.DataFrame(np.vstack([pc_train, pc_new]), columns=["PC1", "PC2"])
    df_plot["Set"] = ["Train"] * len(pc_train) + ["Test"] * len(pc_new)

    chart = (
        alt.Chart(df_plot)
        .mark_circle(size=60)
        .encode(x="PC1", y="PC2", color="Set")
        .properties(width=600, height=400, title="PCA Projection: Training vs. New Samples")
    )
    return chart

def create_matplotlib_decision_plot(
    calc_pipeline,
    pca2,
    df_train: pd.DataFrame,
    df_new: pd.DataFrame,
    expected_cols: list,
    threshold: float,
    operating_mode: str
) -> plt.Figure:
    """
    Decision boundary plotted in PCA2 space (visual only),
    but scores are computed by the calc_pipeline in original 7D feature space.

    Matches jupyter3 logic:
    PCA-grid -> inverse PCA -> inverse scaler -> pipeline.decision_function
    """
    scaler = calc_pipeline.named_steps["scaler"]

    # PCA projection (for scatter only)
    X_train_pca = pca2.transform(scaler.transform(df_train[expected_cols]))
    X_new_pca   = pca2.transform(scaler.transform(df_new[expected_cols]))

    # Decision scores (true model space)
    train_scores = calc_pipeline.decision_function(df_train[expected_cols])
    unk_scores   = calc_pipeline.decision_function(df_new[expected_cols])

    y_train = (train_scores > threshold).astype(int)
    y_unk = (unk_scores > threshold).astype(int)

    # Grid in PCA space
    x_min, x_max = X_train_pca[:, 0].min() - 1, X_train_pca[:, 0].max() + 1
    y_min, y_max = X_train_pca[:, 1].min() - 1, X_train_pca[:, 1].max() + 1

    xx, yy = np.meshgrid(
        np.linspace(x_min, x_max, 200),
        np.linspace(y_min, y_max, 200)
    )

    grid_pca2 = np.c_[xx.ravel(), yy.ravel()]          # (n, 2)
    grid_scaled = pca2.inverse_transform(grid_pca2)    # (n, 7) in SCALED space
    grid_raw    = scaler.inverse_transform(grid_scaled) # (n, 7) in RAW space

    Z = calc_pipeline.decision_function(grid_raw).reshape(xx.shape)

    # Plot
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.contour(xx, yy, Z, levels=[threshold], colors="k", linewidths=1)

    flag_color, pass_color = "#eb9696", "#5eceac"
    decision_colors = mcolors.ListedColormap([flag_color, pass_color])
    ax.scatter(*X_train_pca.T, c=y_train, cmap=decision_colors, vmin=0, vmax=1, marker="x")
    ax.scatter(*X_new_pca.T, c=y_unk, cmap=decision_colors, vmin=0, vmax=1, edgecolors="k")

    ax.set_xlabel("PC 1")
    ax.set_ylabel("PC 2")
    ax.set_title(f"SVM Decision Boundary — {operating_mode.capitalize()} threshold")
    ax.legend(handles=[
        Line2D([], [], color="black", marker="x", linestyle="None", label="Training samples"),
        Line2D([], [], color="black", marker="o", markerfacecolor="none", linestyle="None", label="New samples"),
        Patch(facecolor=pass_color, label="PASS"),
        Patch(facecolor=flag_color, label="FLAG"),
    ], loc="upper left")
    ax.grid(True)

    ax.set_facecolor("white")
    fig.patch.set_facecolor("white")
    return fig



# Fixed operating modes and styling
OPERATING_THRESHOLDS = {
    "SAFE": SAFE_THRESHOLD,
    "Relaxed": RELAXED_THRESHOLD
}

def highlight_pred(val):
    """Return CSS style string based on the prediction value."""
    if val == 'PASS':
        return 'background-color: white; color: black'
    else:
        return 'background-color: #eb9696; color: black'


def get_threshold_explanation() -> list[str]:
    """
    Explain the operating threshold and the two fixed operating modes.
    """
    return [
        "The operating threshold is the cut-off used to decide whether a sample passes the quality check. Two settings are available:",
        "- **Safe threshold (default):** The threshold was set so that none of the POOR samples in the TEST2 dataset passed the quality check.",
        "- **Relaxed threshold:** Allows more samples to receive PASS, with a higher risk of accepting samples affected by pre-analytical changes. The threshold was set to allow one of the nine POOR samples in the TEST2 dataset to pass the quality check."
    ]


def normalize_qpcr(df: pd.DataFrame, feature_cols: list[str]) -> pd.DataFrame:
    """
    Perform ΔCt normalization on raw Cq (Ct) data:
    - Keeps the 'sample' column for identification.
    - Compute the arithmetic mean of the reference genes for each sample.
    - For each target gene in feature_cols, compute ΔCt = Ct_gene - Ct_ref_mean.
    Returns a DataFrame containing the 'sample' column plus all normalized features.
    """
    df_norm = df.copy()
    # Compute mean Cq of reference genes
    df_norm["Ct_ref_mean"] = df_norm[REFERENCE_GENES].mean(axis=1)

    # Apply –ΔCq to each feature column
    for gene in feature_cols:
        df_norm[gene] = (df_norm[gene] - df_norm["Ct_ref_mean"])

    # Drop helper column
    df_norm = df_norm.drop(columns=["Ct_ref_mean"])

    # Build final column order: always include 'sample' if present
    cols = []
    if "sample" in df_norm.columns:
        cols.append("sample")
    cols += [gene for gene in feature_cols if gene in df_norm.columns]

    return df_norm[cols]

