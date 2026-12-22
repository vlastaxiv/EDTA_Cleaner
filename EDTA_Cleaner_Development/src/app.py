import streamlit as st

from pathlib import Path

# Core helpers: pipeline, data loading & validation, charting
from utils import (
    load_pipeline,
    get_training_data,
    get_example_data,
    read_and_unify,
    validate_columns_presence,
    check_missing,
    normalize_qpcr,
    create_pca_chart,
    create_matplotlib_decision_plot,
    OPERATING_THRESHOLDS,
    highlight_pred,
    get_threshold_explanation,
    UPLOAD_COLUMNS, 
    SAFE_THRESHOLD
)


# Data & plotting
import pandas as pd
import numpy as np
import altair as alt
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import warnings

# File I/O
import io

# Project root and data/model paths
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR   = ROOT / "data"
MODELS_DIR = ROOT / "models"

TRAIN_DATA_PATH   = DATA_DIR / "train_164_data.csv"
EXAMPLE_DATA_PATH = DATA_DIR / "example_new_samples.csv"  
CALC_PIPELINE_PATH = MODELS_DIR / "final_pipeline_v2_2026-12-17.joblib"
PLOT_PIPELINE_PATH = MODELS_DIR /"pca2_164_2026-12-17.joblib"

# Global CSS adjustments
st.markdown(
    """
    <style>
    /* Left-align titles and markdown */
    h1, h2, h3, .stMarkdown {
        text-align: left !important;
    }
    /* Ensure DataFrame containers are full-width */
    .element-container {
        width: 100% !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# Application title
st.title("EDTA Cleaner")
st.markdown(
    "EDTA Cleaner uses a trained Support Vector Machine (SVM) model to identify pre-analytical changes"
    " in gene expression in blood samples collected in EDTA tubes."
)

# Load pipeline and training dataset
# Load pipeline and training dataset
# Load pipelines and training dataset
try:
    pipeline_calc = load_pipeline(str(CALC_PIPELINE_PATH))  # klasifikace (sklearn Pipeline)
    pca2 = load_pipeline(str(PLOT_PIPELINE_PATH))           # grafy (PCA objekt z pca2_164_2026-12-17.joblib)
    df_train = get_training_data()
    st.success("Model, PCA2 and training data loaded successfully.")
except Exception as e:
    st.error(f"Initialization error: {e}")
    st.stop()


# Expected feature columns
try:
    expected_cols = list(pipeline_calc.feature_names_in_)
except Exception:
    expected_cols = list(pipeline_calc.named_steps['model'].feature_names_in_)



# Sidebar: upload & settings
st.sidebar.header("Upload data")
with st.sidebar.expander("ℹ️ File requirements"):
    st.caption(
        "- Upload either an Excel (*.xlsx) or CSV file\n"
        "- The first column must be named sample and should contain sample names or sample IDs\n"
        "- Upload non-normalised Cq values for all seven marker genes and three reference genes. Each row must represent one sample.\n"
        "- Do not upload already normalized data; normalization is performed automatically by the app\n"
        "- Required columns: sample, BTG3, CD69, CXCR1, CXCR2, FCGR3A, GAPDH, GUSB, JUN, PPIB, STEAP4\n"
        "- Ensure no missing values are present"
    )
def turn_off_example_dataset():
    st.session_state.use_example_dataset = False


uploaded_file = st.sidebar.file_uploader(
    "Upload your samples (CSV or XLSX)",
    type=["csv", "xlsx"],
    label_visibility="visible",
    key="uploaded_samples_file",
    on_change=turn_off_example_dataset,
)
use_example = st.sidebar.checkbox(
    "Use built-in example dataset (demo only)",
    value=False,
    key="use_example_dataset",
)
if use_example:
    st.sidebar.info("Using the built-in example dataset. Any uploaded file is ignored while the demo is selected.")

# Sidebar: operating-threshold adjustment
st.sidebar.markdown("---")
st.sidebar.header("Choose an operating threshold")
operating_mode = st.sidebar.selectbox(
    "Choose an operating threshold",
    list(OPERATING_THRESHOLDS.keys()),
    index=0,
    format_func=lambda mode: {
        "SAFE": "Safe threshold (default)",
        "Relaxed": "Relaxed threshold"
    }[mode],
    label_visibility="collapsed",
    key="operating_mode_selectbox"
)
threshold = OPERATING_THRESHOLDS[operating_mode]
threshold_label = f"{operating_mode.capitalize()} threshold"
with st.sidebar.expander("ℹ️ What is the operating threshold?"):
    for line in get_threshold_explanation():
        st.caption(line)

# Sidebar: about link
st.sidebar.markdown("---")
with st.sidebar.expander("ℹ️ About EDTA Cleaner"):
    st.caption(
        "- Kernel: Polynomial\n"
        "- Polynomial degree: 2\n"
        "- Regularization parameter (C): 0.1\n"
        "- Coef0: 0.5\n"
        "- Gamma: scale\n"
        "- Training samples: 164 (55 donors)\n"
        "- Test samples: 23 (TEST1 and TEST2)\n"
        "- Support vectors: 27 (16.5%)\n"
        "- 5-fold cross-validation AUROC: 1.000 ± 0.000 (TRAIN-80, n = 131)"
    )
  
    st.markdown("[ℹ️ Full documentation](https://github.com/vlastaxiv/EDTA_Cleaner#readme)")

# Load and prepare data
if use_example:
    # Built-in example dataset
    df_new = get_example_data()
    # Validate against model features 
    from utils import validate_data  # ensure function is imported
    validate_data(df_new, expected_cols)

elif uploaded_file:
    try:
        df_raw = read_and_unify(uploaded_file)
        validate_columns_presence(df_raw, UPLOAD_COLUMNS)
        check_missing(df_raw)
        ids = df_raw["sample"].astype(str).str.strip()
        duplicates = ids[ids.duplicated()].unique()
        if len(duplicates):
            raise ValueError(f"Duplicate sample IDs: {duplicates.tolist()}")
        df_new = normalize_qpcr(df_raw, expected_cols)
    except ValueError as err:
        st.warning(f"⚠️ File error: {err} Please check your file and try again.")
        st.stop()

else:
    st.info("Please upload a file or select the example dataset.")
    st.stop()

# Data preview
st.markdown("**Normalised data (ΔCq)**")

# Drop any 'group' or 'groups' columns if present
df_display = df_new.drop(columns=["group", "groups"], errors="ignore").copy()

# Round float values and reset index
float_cols = df_display.select_dtypes(include=["float"]).columns
display_formats = {col: st.column_config.NumberColumn(format="%.2f") for col in float_cols}
df_display.index = range(1, len(df_display) + 1)
st.dataframe(df_display, column_config=display_formats, use_container_width=True)

# PCA Projection: Training vs. New Samples
warnings.filterwarnings(
    "ignore",
    message="X does not have valid feature names*",
    category=UserWarning,
    module="sklearn.utils.validation",
)

chart = create_pca_chart(pipeline_calc, pca2, df_train, df_new, expected_cols)
st.altair_chart(chart, use_container_width=True)

# Display current operating threshold
st.markdown(
    f"**Selected operating threshold:** {threshold_label} ({threshold:.4f})\n\n"
    "Samples with a score above the selected threshold are assigned **PASS**. All other samples are assigned **FLAG**."
)

# Prediction step
if st.button("Run Prediction"):
    # Identify the first column name
    first_col = df_new.columns[0]

    # Preprocess input data
    X_input_df = pd.DataFrame(df_new[expected_cols], columns=expected_cols)
    decision_scores = pipeline_calc.decision_function(X_input_df)
   
    # Apply the operating threshold to obtain PASS or FLAG decisions.
    preds = (decision_scores > threshold).astype(int)
    pred_labels = ["PASS" if p == 1 else "FLAG" for p in preds]

    # Plot decision boundary
    fig = create_matplotlib_decision_plot(
    pipeline_calc, pca2, df_train, df_new, expected_cols, threshold, operating_mode
    )

    st.pyplot(fig)

    # Display results table
    st.write("## Quality Assessment")


    # Create results DataFrame
    sample_values = df_new["sample"].values if "sample" in df_new.columns else df_new[first_col].values
    # Show the exact comparison when rounding hides the threshold boundary.
    score_notes = []
    for score in decision_scores:
        note = ""
        if f"{score:.4f}" == f"{threshold:.4f}":
            relation = ">" if score > threshold else "<" if score < threshold else "="
            note = f" ({relation} threshold)"
        score_notes.append(note)
    df_result = pd.DataFrame({
        'sample': sample_values,
        'decision_score': [f"{score:.4f}{note}" for score, note in zip(decision_scores, score_notes)],
        'prediction': pred_labels
    })

    # Reset index to start from 1 (for display consistency)
    df_result.index = range(1, len(df_result) + 1)

    # Style the results table
    styled = (
        df_result.style
                 .map(highlight_pred, subset=['prediction'])
                 .set_properties(subset=['decision_score'], **{'text-align': 'left'})
                 .set_properties(
                     subset=['prediction'],
                     **{
                         'text-align': 'left',
                         'white-space': 'normal',
                         'word-wrap': 'break-word',
                         'min-width': '360px',
                     }
                 )
    )

    # Table visualization
    st.dataframe(
        styled,
        use_container_width=True,
        column_config={
            "sample": st.column_config.TextColumn("sample", width="small"),
            "decision_score": st.column_config.TextColumn("decision_score", width="small"),
            "prediction": st.column_config.TextColumn("prediction", width="large"),
        },
    )

    # Summary of predictions
    total = len(preds)
    pass_count = sum(preds)
    flag_count = total - pass_count
    st.markdown(f"**Support vector model prediction results — {threshold_label}**")
    st.markdown(
        f"PASS: {pass_count} ({pass_count / total:.1%}). FLAG: {flag_count} ({flag_count / total:.1%})."
    )

    # Export results to Excel
    excel_buffer = io.BytesIO()
    with pd.ExcelWriter(excel_buffer, engine='xlsxwriter') as writer:
        workbook = writer.book
        worksheet = workbook.add_worksheet('Predictions')

        header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#FFFFFF',
            'font_color': '#000000',
            'border': 1,
            'align': 'center',
            'valign': 'vcenter',
        })
        pass_format = workbook.add_format({
            'bg_color': '#FFFFFF',
            'font_color': '#000000',
            'border': 1,
            'valign': 'top',
            'text_wrap': True,
        })
        flag_format = workbook.add_format({
            'bg_color': '#F4A3A3',
            'font_color': '#000000',
            'border': 1,
            'valign': 'top',
            'text_wrap': True,
        })
        default_format = workbook.add_format({
            'bg_color': '#FFFFFF',
            'font_color': '#000000',
            'border': 1,
            'align': 'center',
            'valign': 'vcenter',
        })
        score_style = {
            'bg_color': '#FFFFFF',
            'font_color': '#000000',
            'border': 1,
            'align': 'center',
            'valign': 'vcenter',
            'num_format': '0.0000',
        }
        score_formats = {
            note: workbook.add_format({**score_style, 'num_format': '0.0000"' + note + '"' if note else '0.0000'})
            for note in set(score_notes)
        }

        for col_num, column_name in enumerate(df_result.columns):
            worksheet.write(0, col_num, column_name, header_format)

        worksheet.set_column('A:A', 24)
        worksheet.set_column('B:B', 30 if any(score_notes) else 16)
        worksheet.set_column('C:C', 62)
        worksheet.hide_gridlines(2)
        worksheet.freeze_panes(1, 0)
        worksheet.autofilter(0, 0, len(df_result), len(df_result.columns) - 1)

        for row_num, (_, row) in enumerate(df_result.iterrows(), start=1):
            prediction = row['prediction']
            row_format = pass_format if prediction == "PASS" else flag_format
            worksheet.write_string(row_num, 0, str(row['sample']), default_format)
            worksheet.write_number(row_num, 1, float(decision_scores[row_num - 1]), score_formats[score_notes[row_num - 1]])
            worksheet.write(row_num, 2, prediction, row_format)

    excel_buffer.seek(0)
    st.download_button(
        "Download Results (.xlsx)",
        data=excel_buffer,
        file_name = f"Predictions_{threshold_label.replace(' ', '_')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

