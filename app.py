import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import re

# Page Configuration
st.set_page_config(page_title="Enterprise BI Copilot", page_icon="⚡", layout="wide")
st.title("⚡ Enterprise BI & Excel Copilot")
st.markdown("Upload any Excel or CSV file to perform instant statistical analysis, generate charts, and create pivot tables.")

# Sidebar File Uploader
with st.sidebar:
    st.header("📂 Data Input")
    uploaded_file = st.file_uploader("Upload CSV or Excel", type=["csv", "xlsx", "xls"])
    st.markdown("---")
    st.info("Supported formats: `.xlsx`, `.xls`, `.csv`")

def clean_str(t):
    return re.sub(r'[^a-zA-Z0-9]', '', str(t)).lower()

def find_fuzzy_columns(query, columns):
    stop_words = {'give', 'me', 'total', 'the', 'of', 'in', 'show', 'make', 'a', 'an', 'and', 'vs', 'for', 
                  'table', 'chart', 'plot', 'pivot', 'average', 'avg', 'sum', 'mean', 'median', 'mode', 
                  'middle', 'formula', 'len', 'count', 'std', 'variance', 'min', 'max', 'batao', 'karo', 
                  'ka', 'ki', 'ke', 'kya', 'hai', 'kitna'}
    words = [w for w in re.findall(r'[a-zA-Z0-9]+', query.lower()) if w not in stop_words and len(w) >= 3]
    matched = []
    for word in words:
        for col in columns:
            col_cleaned = clean_str(col)
            col_words = [clean_str(cw) for cw in re.findall(r'[a-zA-Z0-9]+', col)]
            if word in col_cleaned or any(word in cw or cw in word for cw in col_words if len(cw) >= 3):
                if col not in matched:
                    matched.append(col)
    return matched

if uploaded_file is not None:
    try:
        if uploaded_file.name.endswith('.csv'):
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)
        
        # Dataset Overview Cards
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Records", f"{len(df):,}")
        col2.metric("Total Columns", len(df.columns))
        col3.metric("Numeric Columns", len(df.select_dtypes(include='number').columns))
        
        with st.expander("🔍 View Raw Dataset Preview", expanded=False):
            st.dataframe(df.head(10), use_container_width=True)
            
        # User Query Input
        st.markdown("---")
        user_query = st.text_input("💬 Ask a Business Question or Request an Action:", placeholder="e.g. 'mean median mode annual salary', 'pivot dept and status', 'chart of salary', 'formula len name'")
        
        if user_query:
            q = user_query.strip().lower()
            cleaned_q = clean_str(q)
            cols = list(df.columns)
            all_num = [c for c in cols if pd.api.types.is_numeric_dtype(df[c])]
            all_cat = [c for c in cols if not pd.api.types.is_numeric_dtype(df[c])]
            matched_cols = find_fuzzy_columns(q, cols)

            # 1. Statistics (Mean, Median, Mode, Std Dev)
            stat_keywords = ['mean', 'median', 'middle', 'mode', 'average', 'avg', 'std', 'variance']
            if any(sk in q for sk in stat_keywords):
                target_cols = matched_cols if matched_cols else all_num
                if not target_cols:
                    target_cols = [cols[0]]
                
                st.subheader(f"📈 Statistical Breakdown")
                for c in target_cols:
                    if pd.api.types.is_numeric_dtype(df[c]):
                        s = df[c].dropna()
                        mode_val = s.mode().values[0] if not s.mode().empty else "N/A"
                        stats_table = pd.DataFrame({
                            'Metric': ['Mean (Average)', 'Median (Middle)', 'Mode', 'Standard Deviation', 'Min', 'Max', 'Count'],
                            'Value': [f"{s.mean():,.2f}", f"{s.median():,.2f}", f"{mode_val:,.2f}" if isinstance(mode_val, (int, float)) else str(mode_val), f"{s.std():,.2f}", f"{s.min():,.2f}", f"{s.max():,.2f}", f"{s.count():,}"]
                        })
                        st.table(stats_table)
                    else:
                        st.write(f"**Mode (Most Frequent):** {df[c].mode()[0] if not df[c].mode().empty else 'N/A'}")
                        st.dataframe(df[c].value_counts().head(5))

            # 2. Pivot Table
            elif "pivot" in q or "crosstab" in q or "matrix" in q:
                st.subheader("📊 Pivot Matrix")
                val_col = [c for c in matched_cols if c in all_num]
                val_col = val_col[0] if val_col else (all_num[0] if all_num else None)
                row_cols = [c for c in matched_cols if c in all_cat]
                row_col = row_cols[0] if row_cols else (all_cat[0] if all_cat else cols[0])
                col_col = row_cols[1] if len(row_cols) > 1 else (all_cat[1] if len(all_cat) > 1 and all_cat[1] != row_col else None)
                
                if val_col and col_col:
                    res = pd.pivot_table(df, index=row_col, columns=col_col, values=val_col, aggfunc='mean', fill_value=0).round(2)
                elif val_col:
                    res = df.groupby(row_col)[val_col].agg(['count', 'mean', 'median', 'sum']).round(2)
                elif col_col:
                    res = pd.crosstab(df[row_col], df[col_col])
                else:
                    res = df[row_col].value_counts().to_frame(name='Total Count')
                st.dataframe(res, use_container_width=True)

            # 3. Chart Generation
            elif "chart" in q or "plot" in q or "graph" in q:
                st.subheader("📊 Data Visualization")
                fig, ax = plt.subplots(figsize=(10, 4.5))
                x_cat = [c for c in matched_cols if c in all_cat]
                x = x_cat[0] if x_cat else (all_cat[0] if all_cat else cols[0])
                y_num = [c for c in matched_cols if c in all_num]
                y = y_num[0] if y_num else (all_num[0] if all_num else None)
                
                if y:
                    df.groupby(x)[y].mean().sort_values(ascending=False).plot(kind='bar', ax=ax, color='#0d6efd', edgecolor='black')
                    ax.set_title(f"Mean {y} by {x}", fontweight='bold')
                    ax.set_ylabel(f"Mean {y}")
                else:
                    df[x].value_counts().plot(kind='bar', ax=ax, color='#198754', edgecolor='black')
                    ax.set_title(f"Distribution of {x}", fontweight='bold')
                    ax.set_ylabel("Count")
                plt.xticks(rotation=45, ha='right')
                plt.tight_layout()
                st.pyplot(fig)

            # 4. Formula Generator
            elif "formula" in q or "len" in q or "lookup" in q:
                st.subheader("💡 Excel Formulas")
                target = matched_cols[0] if matched_cols else cols[0]
                col_idx = cols.index(target)
                col_letter = chr(65 + col_idx) if col_idx < 26 else f"A{chr(65 + col_idx - 26)}"
                last_row = len(df) + 1
                
                formulas = [
                    ("Total Sum", f"=SUM({col_letter}2:{col_letter}{last_row})"),
                    ("Average", f"=AVERAGE({col_letter}2:{col_letter}{last_row})"),
                    ("Median", f"=MEDIAN({col_letter}2:{col_letter}{last_row})"),
                    ("Non-Empty Count", f"=COUNTA({col_letter}2:{col_letter}{last_row})"),
                    ("XLOOKUP", f'=XLOOKUP("Search_Key", A2:A{last_row}, {col_letter}2:{col_letter}{last_row})')
                ]
                st.table(pd.DataFrame(formulas, columns=['Operation', 'Excel Formula']))

            # 5. Default Metric Breakdown
            elif matched_cols:
                for c in matched_cols:
                    if c in all_num:
                        st.subheader(f"🔢 Summary: {c}")
                        st.write(f"**Mean:** ${df[c].mean():,.2f} | **Median:** ${df[c].median():,.2f} | **Sum:** ${df[c].sum():,.2f}")
                    else:
                        st.subheader(f"📋 Breakdown: {c}")
                        st.dataframe(df[c].value_counts(), use_container_width=True)

    except Exception as e:
        st.error(f"Error processing file: {e}")
else:
    st.info("👈 Upload an Excel or CSV file from the left sidebar to start analysis.")