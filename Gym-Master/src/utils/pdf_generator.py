import io
import qrcode
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.pdfgen import canvas

def generate_invoice_pdf(transaction, member, plan, gym_name="IronLifter Gym"):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=30, bottomMargin=30)
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=24, textColor=colors.HexColor('#1c1c1e'), alignment=1)
    normal_style = styles['Normal']
    
    elements = []
    
    elements.append(Paragraph(gym_name, title_style))
    elements.append(Spacer(1, 10))
    elements.append(Paragraph("TAX INVOICE", ParagraphStyle('Subtitle', parent=styles['Heading2'], alignment=1, textColor=colors.grey)))
    elements.append(Spacer(1, 30))
    
    invoice_info = [
        ['Invoice Number:', transaction.invoice_number or f'INV-{transaction.id}'],
        ['Date:', transaction.date.strftime('%d-%m-%Y')],
        ['Payment Method:', transaction.payment_method or 'Cash'],
    ]
    
    info_table = Table(invoice_info, colWidths=[120, 200])
    info_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(info_table)
    elements.append(Spacer(1, 20))
    
    elements.append(Paragraph("Bill To:", ParagraphStyle('BillTo', parent=styles['Heading3'])))
    elements.append(Paragraph(f"<b>{member.name}</b>", normal_style))
    elements.append(Paragraph(f"Phone: {member.phone or 'N/A'}", normal_style))
    elements.append(Paragraph(f"Email: {member.email or 'N/A'}", normal_style))
    elements.append(Paragraph(f"Member ID: #{member.id}", normal_style))
    elements.append(Spacer(1, 20))
    
    items_data = [
        ['Description', 'Duration', 'Amount'],
        [plan.name if plan else 'Membership', f'{plan.duration_days} Days' if plan else '-', f'₹{transaction.amount}'],
    ]
    
    items_table = Table(items_data, colWidths=[250, 100, 100])
    items_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1c1c1e')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('TOPPADDING', (0, 0), (-1, -1), 12),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ('ALIGN', (-1, 0), (-1, -1), 'RIGHT'),
    ]))
    elements.append(items_table)
    elements.append(Spacer(1, 20))
    
    total_data = [
        ['', 'Total:', f'₹{transaction.amount}'],
    ]
    total_table = Table(total_data, colWidths=[250, 100, 100])
    total_table.setStyle(TableStyle([
        ('FONTNAME', (1, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 12),
        ('ALIGN', (-1, 0), (-1, -1), 'RIGHT'),
        ('LINEABOVE', (1, 0), (-1, 0), 2, colors.black),
    ]))
    elements.append(total_table)
    elements.append(Spacer(1, 40))
    
    elements.append(Paragraph("Thank you for your membership!", ParagraphStyle('Thanks', parent=styles['Normal'], alignment=1, textColor=colors.grey)))
    
    doc.build(elements)
    buffer.seek(0)
    return buffer

def generate_member_card_pdf(member, plan, gym_name="IronLifter Gym"):
    buffer = io.BytesIO()
    
    width, height = 3.375 * inch, 2.125 * inch
    c = canvas.Canvas(buffer, pagesize=(width, height))
    
    c.setFillColor(colors.HexColor('#1c1c1e'))
    c.rect(0, 0, width, height, fill=1)
    
    c.setFillColor(colors.HexColor('#D4AF37'))
    c.setFont("Helvetica-Bold", 16)
    c.drawString(15, height - 30, gym_name)
    
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(15, height - 60, member.name)
    
    c.setFont("Helvetica", 10)
    c.drawString(15, height - 80, f"ID: #{member.id}")
    c.drawString(15, height - 95, f"Plan: {plan.name if plan else 'N/A'}")
    
    if member.expiry_date:
        c.drawString(15, height - 110, f"Valid Till: {member.expiry_date.strftime('%d-%m-%Y')}")
    
    qr = qrcode.QRCode(version=1, box_size=4, border=1)
    qr.add_data(str(member.id))
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="white", back_color="#1c1c1e")
    
    qr_buffer = io.BytesIO()
    qr_img.save(qr_buffer, format='PNG')
    qr_buffer.seek(0)
    
    from reportlab.lib.utils import ImageReader
    qr_image = ImageReader(qr_buffer)
    c.drawImage(qr_image, width - 70, 10, 55, 55)
    
    c.save()
    buffer.seek(0)
    return buffer
