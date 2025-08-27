# src/docs/make_report.py
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
import pandas as pd
from pathlib import Path
from src.common.config import ARTIFACTS_DIR

DOCS = Path("docs")
DOCS.mkdir(parents=True, exist_ok=True)

def _draw_title(c, txt, y):
    c.setFont("Helvetica-Bold", 18)
    c.drawString(1*inch, y, txt)

def _draw_text(c, txt, x, y, size=11):
    c.setFont("Helvetica", size)
    for i, line in enumerate(txt.splitlines()):
        c.drawString(x, y - i*14, line)

def main():
    c = canvas.Canvas(str(DOCS / "executive_report.pdf"), pagesize=LETTER)
    w, h = LETTER

    # Page 1
    _draw_title(c, "Technology & Cyber Risk — Executive Summary", h - 1*inch)
    metrics_path = ARTIFACTS_DIR / "model_metrics.csv"
    shap_img = ARTIFACTS_DIR / "shap" / "global_summary.png"
    if metrics_path.exists():
        df = pd.read_csv(metrics_path)
        txt = "Model performance (calibrated):\n" + df.to_string(index=False)
        _draw_text(c, txt, 1*inch, h - 1.5*inch)
    if shap_img.exists():
        c.drawImage(str(shap_img), 1*inch, h - 6.5*inch, width=4*inch, height=4*inch, preserveAspectRatio=True, mask='auto')

    c.showPage()

    # Page 2
    _draw_title(c, "Concentration Risk & Emerging Risks", h - 1*inch)
    sim_loss = ARTIFACTS_DIR / "sim_loss_distribution.csv"
    vendor_cvar = ARTIFACTS_DIR / "sim_vendor_marginal_cvar.csv"
    advis = ARTIFACTS_DIR / "advisories_scored.csv"
    if vendor_cvar.exists():
        dfv = pd.read_csv(vendor_cvar).head(10)
        _draw_text(c, "Top Systemic Vendors (marginal tail contribution):\n" + dfv.to_string(index=False), 1*inch, h - 1.5*inch)
    if advis.exists():
        dfa = pd.read_csv(advis).sort_values(["relevance_score","category_score"], ascending=[False, False]).head(8)
        _draw_text(c, "\nEmerging Risks (top):\n" + dfa[["date","category","headline"]].to_string(index=False), 1*inch, h - 5*inch)

    controls = (
        "\nRecommended Controls:\n"
        "• Tighten patch SLAs by criticality; enforce EDR on internet-facing assets.\n"
        "• Vendor diversification thresholds (cap top vendor exposure share).\n"
        "• Third-party monitoring for top systemic vendors; tabletop exercises.\n"
    )
    _draw_text(c, controls, 1*inch, h - 7*inch)

    c.save()
    print("Wrote docs/executive_report.pdf")

if __name__ == "__main__":
    main()
