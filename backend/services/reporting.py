import json
import logging
from typing import Dict, Tuple

from fpdf import FPDF

from backend.models.schemas import FactCheckReport, Verdict

logger = logging.getLogger(__name__)


# Translation dictionaries for section headers
HEADERS: Dict[str, Dict[str, str]] = {
    "en": {
        "title": "FACT CHECK REPORT",
        "verdict": "OVERALL VERDICT",
        "summary": "SUMMARY",
        "claims": "CLAIMS ANALYSIS",
        "evidence": "EVIDENCE",
        "contradictions": "CONTRADICTIONS",
        "temporal": "TEMPORAL ANALYSIS",
        "image": "IMAGE ANALYSIS",
        "limitations": "LIMITATIONS",
        "sources": "SOURCES",
    },
    "bn": {
        "title": "ফ্যাক্ট চেক রিপোর্ট",
        "verdict": "চূড়ান্ত রায়",
        "summary": "সারসংক্ষেপ",
        "claims": "দাবি বিশ্লেষণ",
        "evidence": "প্রমাণ",
        "contradictions": "অসঙ্গতি",
        "temporal": "সময়কাল বিশ্লেষণ",
        "image": "ছবি বিশ্লেষণ",
        "limitations": "সীমাবদ্ধতা",
        "sources": "সূত্র",
    }
}


def get_verdict_color(verdict: Verdict) -> Tuple[int, int, int]:
    """Return RGB color tuple for a verdict."""
    if verdict in (Verdict.TRUE, Verdict.MOSTLY_TRUE):
        return (0, 128, 0)  # Green
    elif verdict in (Verdict.FALSE, Verdict.MOSTLY_FALSE):
        return (255, 0, 0)  # Red
    elif verdict in (Verdict.MISLEADING, Verdict.PARTIALLY_TRUE):
        return (255, 165, 0)  # Orange
    else:
        return (128, 128, 128)  # Gray


def generate_json_report(report: FactCheckReport) -> str:
    """Serialize a FactCheckReport to formatted JSON."""
    return report.model_dump_json(indent=2)


def generate_text_report(report: FactCheckReport, language: str = 'en') -> str:
    """Generate a structured plain text report."""
    lang = language if language in HEADERS else 'en'
    h = HEADERS[lang]
    
    lines = []
    
    # Header
    lines.append(f"=== {h['title']} ===")
    lines.append(f"ID: {report.fact_check_id}")
    lines.append(f"Date: {report.created_at}")
    lines.append("")
    
    # Verdict
    lines.append(f"--- {h['verdict']} ---")
    lines.append(report.overall_verdict.value)
    lines.append(f"Confidence: {report.overall_confidence:.2f}")
    if report.summary:
        lines.append(f"\n{h['summary']}:")
        lines.append(report.summary)
    lines.append("")
    
    # Claims
    if report.claim_verdicts:
        lines.append(f"--- {h['claims']} ---")
        for i, cv in enumerate(report.claim_verdicts, 1):
            lines.append(f"Claim {i}: {cv.claim_text}")
            lines.append(f"Verdict: {cv.verdict.value}")
            if cv.reasoning_summary:
                lines.append(f"Reasoning: {cv.reasoning_summary}")
            lines.append("")
            
    # Contradictions
    if report.contradictions:
        lines.append(f"--- {h['contradictions']} ---")
        for i, c in enumerate(report.contradictions, 1):
            lines.append(f"{i}. Conflict: {c.conflict}")
            lines.append(f"   Resolution: {c.resolution}")
        lines.append("")
        
    # Temporal
    if report.temporal_analyses:
        lines.append(f"--- {h['temporal']} ---")
        for ta in report.temporal_analyses:
            lines.append(f"Status: {ta.temporal_status.value}")
            if ta.reason:
                lines.append(f"Reason: {ta.reason}")
        lines.append("")
        
    # Image
    if report.image_analysis:
        lines.append(f"--- {h['image']} ---")
        ia = report.image_analysis
        lines.append(f"Context Verdict: {ia.image_context_verdict.value}")
        if ia.visual_description:
            lines.append(f"Description: {ia.visual_description}")
        lines.append("")
        
    # Limitations
    if report.limitations:
        lines.append(f"--- {h['limitations']} ---")
        for i, lim in enumerate(report.limitations, 1):
            lines.append(f"{i}. {lim}")
        lines.append("")
        
    # Sources
    if report.sources:
        lines.append(f"--- {h['sources']} ---")
        for i, src in enumerate(report.sources, 1):
            lines.append(f"{i}. {src.title}")
            lines.append(f"   URL: {src.url}")
            
    return "\n".join(lines)


def generate_pdf_report(report: FactCheckReport, output_path: str, language: str = 'en') -> str:
    """Generate a PDF report using fpdf2."""
    lang = language if language in HEADERS else 'en'
    h = HEADERS[lang]
    
    pdf = FPDF()
    pdf.add_page()
    
    # Try to add Unicode font if needed for Bangla, otherwise use standard fonts
    # Since we can't guarantee a font file exists, we'll use standard fonts and let fpdf 
    # fall back if possible, but standard fonts only support Latin-1.
    # In a real system, you would load a TTF font like FreeSerif.ttf
    pdf.set_font("helvetica", "B", 16)
    
    # Title
    pdf.cell(0, 10, h['title'], new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.set_font("helvetica", "", 10)
    pdf.cell(0, 8, f"ID: {report.fact_check_id} | Date: {report.created_at[:10]}", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.ln(5)
    
    # Verdict Section
    pdf.set_font("helvetica", "B", 14)
    pdf.cell(0, 10, h['verdict'], new_x="LMARGIN", new_y="NEXT")
    
    # Verdict color
    r, g, b = get_verdict_color(report.overall_verdict)
    pdf.set_font("helvetica", "B", 12)
    pdf.set_text_color(r, g, b)
    pdf.cell(0, 8, report.overall_verdict.value.replace("_", " "), new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    
    if report.summary:
        pdf.set_font("helvetica", "", 11)
        pdf.multi_cell(0, 6, report.summary)
    pdf.ln(5)
    
    # Claims Section
    if report.claim_verdicts:
        pdf.set_font("helvetica", "B", 14)
        pdf.cell(0, 10, h['claims'], new_x="LMARGIN", new_y="NEXT")
        
        for i, cv in enumerate(report.claim_verdicts, 1):
            pdf.set_font("helvetica", "B", 11)
            pdf.multi_cell(0, 6, f"Claim {i}: {cv.claim_text}")
            
            # Claim Verdict
            r, g, b = get_verdict_color(cv.verdict)
            pdf.set_text_color(r, g, b)
            pdf.cell(0, 6, f"Verdict: {cv.verdict.value.replace('_', ' ')}", new_x="LMARGIN", new_y="NEXT")
            pdf.set_text_color(0, 0, 0)
            
            pdf.set_font("helvetica", "", 10)
            if cv.reasoning_summary:
                pdf.multi_cell(0, 6, f"Reasoning: {cv.reasoning_summary}")
            pdf.ln(4)
            
    # Evidence Section
    if report.evidence_assessments:
        pdf.set_font("helvetica", "B", 14)
        pdf.cell(0, 10, h['evidence'], new_x="LMARGIN", new_y="NEXT")
        
        # Simple Evidence Table
        # Columns: Source | Relation | Strength
        pdf.set_font("helvetica", "B", 10)
        pdf.cell(90, 8, "Source URL", border=1)
        pdf.cell(50, 8, "Relation", border=1)
        pdf.cell(30, 8, "Strength", border=1, new_x="LMARGIN", new_y="NEXT")
        
        pdf.set_font("helvetica", "", 9)
        for ea in report.evidence_assessments:
            url_text = (ea.source_url[:45] + '...') if len(ea.source_url) > 48 else ea.source_url
            pdf.cell(90, 8, url_text, border=1)
            pdf.cell(50, 8, ea.relation.value, border=1)
            pdf.cell(30, 8, f"{ea.strength:.2f}", border=1, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(5)
            
    # Contradictions Section
    if report.contradictions:
        pdf.set_font("helvetica", "B", 14)
        pdf.cell(0, 10, h['contradictions'], new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("helvetica", "", 10)
        for i, c in enumerate(report.contradictions, 1):
            pdf.multi_cell(0, 6, f"{i}. {c.conflict}")
        pdf.ln(5)
        
    # Sources Section
    if report.sources:
        pdf.set_font("helvetica", "B", 14)
        pdf.cell(0, 10, h['sources'], new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("helvetica", "", 9)
        for i, src in enumerate(report.sources, 1):
            title = src.title.encode('latin-1', 'replace').decode('latin-1')
            pdf.multi_cell(0, 5, f"{i}. {title}")
            pdf.set_text_color(0, 0, 255)
            pdf.multi_cell(0, 5, src.url)
            pdf.set_text_color(0, 0, 0)
            pdf.ln(2)
            
    # Output
    pdf.output(output_path)
    return output_path
