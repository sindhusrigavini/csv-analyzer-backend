import matplotlib
matplotlib.use('Agg')  # ✅ Must come before pyplot

import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np
import base64, io

from flask import Flask, render_template, request, jsonify
from flask_cors import CORS

# ----------------------------
# Flask App Setup
# ----------------------------
app = Flask(__name__)
CORS(app)


# ----------------------------
# Routes
# ----------------------------
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/analyze', methods=['POST'])
def analyze():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400

    file = request.files['file']

    try:
        df = pd.read_csv(file)
    except Exception as e:
        return jsonify({'error': f"Error reading CSV: {str(e)}"}), 400

    # Clean data
    df.columns = [c.strip() for c in df.columns]
    df.dropna(how="all", inplace=True)
    df.reset_index(drop=True, inplace=True)

    # Detect types
    numeric_cols = df.select_dtypes(include='number').columns.tolist()
    text_cols = df.select_dtypes(include='object').columns.tolist()
    date_col = None

    # ✅ Updated: removed deprecated infer_datetime_format argument
    for col in df.columns:
        if 'date' in col.lower() or 'time' in col.lower():
            try:
                df[col] = pd.to_datetime(df[col], errors='coerce')
                if df[col].notna().sum() > 0:  # ensure it's a valid date column
                    date_col = col
                    break
            except Exception:
                continue

    summary = (
        f"The dataset contains {df.shape[0]} rows and {df.shape[1]} columns. "
        f"It includes {len(numeric_cols)} numeric columns, {len(text_cols)} text columns, "
        f"and {'a detected date column (' + date_col + ')' if date_col else 'no date column detected'}."
    )

    insights = []
    visuals = {}
    ai_insights = []

    # Data type overview
    dtype_summary = df.dtypes.value_counts().to_dict()
    dtype_desc = ", ".join([f"{k}: {v}" for k, v in dtype_summary.items()])
    insights.append(f"Data type distribution: {dtype_desc}.")
    insights.append(f"Available columns: {', '.join(df.columns)}.")

    # Summary statistics
    if numeric_cols:
        desc = df[numeric_cols].describe().T
        for col in numeric_cols[:5]:
            mean = round(desc.loc[col, 'mean'], 2)
            min_val = round(desc.loc[col, 'min'], 2)
            max_val = round(desc.loc[col, 'max'], 2)
            insights.append(f"{col}: mean={mean}, min={min_val}, max={max_val}")

    # Trend analysis
    trend_sentence = ""
    if date_col and numeric_cols:
        num_col = numeric_cols[0]
        df_sorted = df.sort_values(by=date_col)
        fig, ax = plt.subplots(figsize=(6, 3))
        sns.lineplot(x=df_sorted[date_col], y=df_sorted[num_col], ax=ax, color="#0066ff")
        ax.set_title(f"Trend of {num_col} over time")
        plt.xticks(rotation=45)
        plt.tight_layout()
        buf = io.BytesIO()
        plt.savefig(buf, format='png')
        buf.seek(0)
        visuals['trend_chart'] = base64.b64encode(buf.getvalue()).decode('utf-8')
        plt.close(fig)

        start, end = df_sorted[num_col].iloc[0], df_sorted[num_col].iloc[-1]
        change = end - start
        pct = (change / start) * 100 if start != 0 else 0

        if pct > 2:
            trend_sentence = f"The column '{num_col}' shows an upward trend, increasing by approximately {pct:.2f}% over time."
        elif pct < -2:
            trend_sentence = f"The column '{num_col}' shows a downward trend, decreasing by around {abs(pct):.2f}% across the period."
        else:
            trend_sentence = f"The column '{num_col}' remains relatively stable with minimal overall change."
        insights.append(trend_sentence)
        ai_insights.append(trend_sentence)

    # Correlation analysis
    if len(numeric_cols) > 1:
        corr = df[numeric_cols].corr()
        fig, ax = plt.subplots(figsize=(4, 3))
        sns.heatmap(corr, annot=True, cmap="coolwarm", ax=ax)
        ax.set_title("Correlation Heatmap")
        plt.tight_layout()
        buf = io.BytesIO()
        plt.savefig(buf, format='png')
        buf.seek(0)
        visuals['heatmap_chart'] = base64.b64encode(buf.getvalue()).decode('utf-8')
        plt.close(fig)

        strong_corr = corr.unstack().sort_values(ascending=False)
        strong_corr = strong_corr[(strong_corr < 1) & (strong_corr > 0.7)]
        if not strong_corr.empty:
            pair, val = strong_corr.index[0], strong_corr.iloc[0]
            msg = f"A strong positive correlation ({val:.2f}) was observed between '{pair[0]}' and '{pair[1]}', suggesting that they tend to move together."
            insights.append(msg)
            ai_insights.append(msg)

    # Missing values
    missing = df.isnull().sum()
    missing_cols = missing[missing > 0]
    if not missing_cols.empty:
        missing_info = ", ".join([f"{col} ({cnt})" for col, cnt in missing_cols.items()])
        msg = f"Some columns have missing values: {missing_info}. Consider data cleaning before analysis."
        insights.append(msg)
        ai_insights.append(msg)
    else:
        msg = "No missing values detected — the dataset is well-structured and clean."
        insights.append(msg)
        ai_insights.append(msg)

    # Volatility / variation
    if numeric_cols:
        desc = df[numeric_cols].describe().T
        vol_col = desc['std'].idxmax()
        std_dev = desc.loc[vol_col, 'std']
        msg = f"The most volatile column is '{vol_col}' with a standard deviation of {std_dev:.2f}, indicating high fluctuation."
        insights.append(msg)
        ai_insights.append(msg)

    # AI-Generated Descriptive Report
    trend_comment = ""
    correlation_comment = ""
    quality_comment = ""

    if trend_sentence:
        if "upward" in trend_sentence:
            trend_comment = (
                "The trend analysis suggests a steady upward movement in key numeric values, "
                "indicating potential growth or positive performance over the observed period."
            )
        elif "downward" in trend_sentence:
            trend_comment = (
                "The trend visualization highlights a downward trajectory in key numerical indicators, "
                "which may represent declining performance or seasonal dips."
            )
        else:
            trend_comment = (
                "The trend over time appears relatively stable, showing no major fluctuations."
            )

    if len(numeric_cols) > 1:
        if 'strong correlation' in " ".join(ai_insights).lower():
            correlation_comment = (
                "Correlation analysis revealed strong relationships among multiple numeric features."
            )
        else:
            correlation_comment = (
                "Correlation results show limited linear relationships between numerical attributes."
            )

    if not missing_cols.empty:
        quality_comment = (
            "A few missing values were detected — consider cleaning before modeling."
        )
    else:
        quality_comment = (
            "No missing values were found — the dataset is clean and ready for analysis."
        )

    report = (
        "This report provides an overview of dataset structure, patterns, correlations, and data health.\n\n"
        "Dataset Overview:\n"
        f"{summary}\n\n"
        "Key Analytical Observations:\n"
        + "\n".join(["- " + i for i in ai_insights]) +
        "\n\nInterpretation:\n"
        f"{trend_comment}\n\n"
        f"{correlation_comment}\n\n"
        f"{quality_comment}\n\n"
        "In summary, this dataset shows measurable patterns and correlations suitable for analytics or forecasting."
    )

    return jsonify({
        'summary': summary,
        'insights': insights,
        'report': report,
        'visuals': visuals
    })


# ----------------------------
# Run Flask App
# ----------------------------
if __name__ == '__main__':
    app.run(debug=True, port=5000)
