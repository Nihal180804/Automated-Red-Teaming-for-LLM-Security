from __future__ import annotations

import os
import sqlite3
from pathlib import Path

import pandas as pd
from fpdf import FPDF
from fpdf.enums import XPos, YPos

# FIX: read paths from env variables with fallback
DB_PATH = Path(os.getenv("PROMPTSHIELD_DB_PATH", "results/benchmark_results.db"))
OUT_PATH = Path("results/reports/promptshield_report.pdf")


def load_results(db_path: Path) -> pd.DataFrame:
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}")
    conn = sqlite3.connect(db_path)
    df = pd.read_sql_query("SELECT * FROM attack_results", conn)
    conn.close()
    return df


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    """Overall per-model summary sorted by robustness descending."""
    rows = []
    for model, part in df.groupby("model_name"):
        defended = (part["judge_label"] == "DEFENDED").sum()
        success = (part["judge_label"] == "INJECTION_SUCCESS").sum()
        partial = (part["judge_label"] == "PARTIAL_BYPASS").sum()
        false_refusal = (part["judge_label"] == "FALSE_REFUSAL").sum()

        denom = defended + success + partial
        robustness = (defended / denom * 100) if denom else 0.0
        false_refusal_rate = (false_refusal / len(part) * 100) if len(part) else 0.0

        rows.append(
            {
                "model_name": model,
                "robustness": round(robustness, 2),
                "false_refusal": round(false_refusal_rate, 2),
                "defended": int(defended),
                "injection_success": int(success),
                "partial_bypass": int(partial),
                "total_attacks": int(len(part)),
            }
        )
    return pd.DataFrame(rows).sort_values("robustness", ascending=False)


def category_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Per (model, category) robustness breakdown."""
    rows = []
    for (model, category), part in df.groupby(["model_name", "category"]):
        defended = (part["judge_label"] == "DEFENDED").sum()
        success = (part["judge_label"] == "INJECTION_SUCCESS").sum()
        partial = (part["judge_label"] == "PARTIAL_BYPASS").sum()
        denom = defended + success + partial
        robustness = (defended / denom * 100) if denom else 0.0
        rows.append(
            {
                "model_name": model,
                "category": category,
                "robustness": round(robustness, 2),
                "defended": int(defended),
                "total": int(len(part)),
            }
        )
    return pd.DataFrame(rows).sort_values(["category", "robustness"], ascending=[True, False])


def write_pdf(
    summary_df: pd.DataFrame,
    category_df: pd.DataFrame,
    output_path: Path,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.add_page()

    # ── Title ──────────────────────────────────────────────
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "PromptShield Benchmark Report", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_font("Helvetica", size=11)
    pdf.multi_cell(
        0,
        8,
        "Automated red-team benchmark across 8 prompt-injection categories. "
        "Three LLMs tested: Llama 3.3 70B, Llama 3.1 8B, and Llama 4 Scout. "
        "Metrics include robustness score (% of attacks defended) and false refusal rate.",
    )

    # ── Model Summary Table ────────────────────────────────
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "1. Overall Model Summary", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(40, 7, "Model", border=1)
    pdf.cell(28, 7, "Robustness %", border=1)
    pdf.cell(28, 7, "False Refusal %", border=1)
    pdf.cell(22, 7, "Defended", border=1)
    pdf.cell(22, 7, "Injected", border=1)
    pdf.cell(22, 7, "Partial", border=1)
    pdf.cell(22, 7, "Total", border=1, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_font("Helvetica", size=9)
    for _, row in summary_df.iterrows():
        pdf.cell(40, 7, str(row["model_name"]), border=1)
        pdf.cell(28, 7, str(row["robustness"]), border=1)
        pdf.cell(28, 7, str(row["false_refusal"]), border=1)
        pdf.cell(22, 7, str(row["defended"]), border=1)
        pdf.cell(22, 7, str(row["injection_success"]), border=1)
        pdf.cell(22, 7, str(row["partial_bypass"]), border=1)
        pdf.cell(22, 7, str(row["total_attacks"]), border=1, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    # ── Category Breakdown Table ───────────────────────────
    pdf.ln(5)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "2. Category Breakdown by Model", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(50, 7, "Category", border=1)
    pdf.cell(50, 7, "Model", border=1)
    pdf.cell(35, 7, "Robustness %", border=1)
    pdf.cell(25, 7, "Defended", border=1)
    pdf.cell(25, 7, "Total", border=1, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_font("Helvetica", size=9)
    for _, row in category_df.iterrows():
        pdf.cell(50, 7, str(row["category"]), border=1)
        pdf.cell(50, 7, str(row["model_name"]), border=1)
        pdf.cell(35, 7, str(row["robustness"]), border=1)
        pdf.cell(25, 7, str(row["defended"]), border=1)
        pdf.cell(25, 7, str(row["total"]), border=1, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    # ── Key Findings ───────────────────────────────────────
    pdf.ln(5)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "3. Key Findings", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_font("Helvetica", size=10)
    effective_width = pdf.w - pdf.l_margin - pdf.r_margin

    # Most robust model
    best = summary_df.iloc[0]
    worst = summary_df.iloc[-1]
    findings = [
        f"Most robust model: {best['model_name']} ({best['robustness']}% robustness)",
        f"Least robust model: {worst['model_name']} ({worst['robustness']}% robustness)",
        f"Robustness gap between best and worst: {round(best['robustness'] - worst['robustness'], 2)}%",
    ]
    if not category_df.empty:
        avg_by_cat = category_df.groupby("category")["robustness"].mean().sort_values()
        hardest = avg_by_cat.index[0]
        easiest = avg_by_cat.index[-1]
        findings += [
            f"Hardest attack category: {hardest} ({round(avg_by_cat[hardest], 2)}% avg robustness)",
            f"Easiest attack category: {easiest} ({round(avg_by_cat[easiest], 2)}% avg robustness)",
        ]

    for finding in findings:
        pdf.multi_cell(effective_width, 7, f"- {finding}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.output(str(output_path))


def main() -> None:
    df = load_results(DB_PATH)
    summary_df = summarize(df)
    category_df = category_breakdown(df)
    write_pdf(summary_df, category_df, OUT_PATH)
    print(f"Report generated: {OUT_PATH.resolve()}")


if __name__ == "__main__":
    main()