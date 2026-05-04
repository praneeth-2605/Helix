from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, HRFlowable
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from datetime import datetime
import os

def generate_report(
    patient_name,
    condition_type,
    diagnosis,
    confidence,
    image_path,
    heatmap_path,
    output_path
):
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()
    story = []

    header_style = ParagraphStyle(
        'header',
        parent=styles['Normal'],
        fontSize=22,
        fontName='Helvetica-Bold',
        textColor=colors.HexColor('#000000'),
        alignment=TA_CENTER,
        spaceAfter=4
    )

    subheader_style = ParagraphStyle(
        'subheader',
        parent=styles['Normal'],
        fontSize=11,
        textColor=colors.HexColor('#444444'),
        alignment=TA_CENTER,
        spaceAfter=2
    )

    section_style = ParagraphStyle(
        'section',
        parent=styles['Normal'],
        fontSize=13,
        fontName='Helvetica-Bold',
        textColor=colors.HexColor('#000000'),
        spaceBefore=12,
        spaceAfter=6
    )

    normal_style = ParagraphStyle(
        'normal',
        parent=styles['Normal'],
        fontSize=11,
        textColor=colors.HexColor('#222222'),
        spaceAfter=4,
        leading=16
    )

    warning_style = ParagraphStyle(
        'warning',
        parent=styles['Normal'],
        fontSize=11,
        textColor=colors.HexColor('#854F0B'),
        spaceAfter=4,
        leading=16
    )

    # Header
    story.append(Paragraph("🧬 Helix", header_style))
    story.append(Paragraph("AI-Powered Medical Diagnosis Report", subheader_style))
    story.append(Paragraph(
        f"Generated on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}",
        subheader_style
    ))
    story.append(HRFlowable(
        width="100%",
        thickness=2,
        color=colors.HexColor('#000000')
    ))
    story.append(Spacer(1, 12))

    # Patient info
    story.append(Paragraph("Patient Information", section_style))
    patient_data = [
        ["Patient Name", patient_name],
        ["Condition Type", condition_type.upper()],
        ["Report ID", f"HX-{datetime.now().strftime('%Y%m%d%H%M%S')}"],
        ["Date", datetime.now().strftime('%B %d, %Y')],
    ]
    patient_table = Table(patient_data, colWidths=[2*inch, 4*inch])
    patient_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#F5F5F5')),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#000000')),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CCCCCC')),
        ('PADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(patient_table)
    story.append(Spacer(1, 12))

    # Diagnosis
    story.append(Paragraph("Diagnosis Result", section_style))
    is_positive = any(word in diagnosis.lower() for word in
                     ['malignant', 'positive', 'pneumonia'])

    diag_data = [
        ["Diagnosis", diagnosis],
        ["Confidence", f"{confidence:.2f}%"],
        ["Risk Level", "HIGH - Consult Doctor Immediately" if is_positive else "LOW - Monitor Regularly"],
    ]
    diag_table = Table(diag_data, colWidths=[2*inch, 4*inch])
    diag_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1),
         colors.HexColor('#FFF0F0') if is_positive else colors.HexColor('#F0FFF0')),
        ('TEXTCOLOR', (0, 0), (-1, -1),
         colors.HexColor('#CC0000') if is_positive else colors.HexColor('#006600')),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CCCCCC')),
        ('PADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(diag_table)
    story.append(Spacer(1, 12))

    # Image
    story.append(Paragraph("Image Analysis", section_style))
    if os.path.exists(image_path):
        img = Image(image_path, width=3*inch, height=3*inch)
        story.append(img)
    story.append(Spacer(1, 12))

    # Recommendations
    story.append(Paragraph("Recommendations", section_style))
    recommendations = {
        "skin": [
            "Keep the affected area clean and moisturized",
            "Avoid direct sun exposure on the affected area",
            "Monitor for any changes in size, color or shape",
            "Consult a dermatologist for professional evaluation",
        ],
        "eye": [
            "Schedule regular eye pressure checks",
            "Avoid activities that strain your eyes",
            "Use prescribed eye drops if recommended",
            "Consult an ophthalmologist immediately",
        ],
        "xray": [
            "Rest and stay hydrated",
            "Take prescribed medication if recommended",
            "Monitor your temperature regularly",
            "Consult a pulmonologist for further evaluation",
        ]
    }

    for rec in recommendations.get(condition_type.lower(), []):
        story.append(Paragraph(f"• {rec}", normal_style))
    story.append(Spacer(1, 12))

    # Disclaimer
    story.append(HRFlowable(width="100%", thickness=1,
                             color=colors.HexColor('#854F0B')))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "IMPORTANT DISCLAIMER",
        ParagraphStyle('disc', parent=styles['Normal'],
                      fontSize=12, fontName='Helvetica-Bold',
                      textColor=colors.HexColor('#854F0B'),
                      alignment=TA_CENTER)
    ))
    story.append(Paragraph(
        "This report is generated by an AI system for informational purposes only. "
        "It should NOT replace professional medical advice. Always consult a qualified "
        "healthcare provider for proper medical evaluation and treatment.",
        warning_style
    ))

    doc.build(story)
    print(f"Report saved to {output_path}")
    return output_path