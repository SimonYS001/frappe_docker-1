#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
创建测试用的加拿大收据 PDF
生成一张模拟的 Best Buy Canada 收据 PDF
"""

from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.lib import colors
import os

def create_test_receipt_pdf():
    """创建测试收据 PDF"""
    filename = "test_receipt.pdf"

    # 创建 PDF
    c = canvas.Canvas(filename, pagesize=letter)
    width, height = letter

    # 设置字体
    c.setFont("Helvetica-Bold", 16)

    # 商家名称
    c.drawCentredString(width/2, height - 1*inch, "BEST BUY CANADA")

    c.setFont("Helvetica", 10)
    c.drawCentredString(width/2, height - 1.3*inch, "123 Main St, Toronto, ON M5V 2H1")
    c.drawCentredString(width/2, height - 1.5*inch, "Tel: (416) 123-4567")

    # 分隔线
    c.line(1*inch, height - 1.8*inch, width - 1*inch, height - 1.8*inch)

    # 日期和发票号
    y = height - 2.1*inch
    c.drawString(1*inch, y, "Date: Jan 12, 2026  Time: 14:30")
    y -= 0.2*inch
    c.drawString(1*inch, y, "Invoice #: 87654321")

    # 分隔线
    y -= 0.3*inch
    c.line(1*inch, y, width - 1*inch, y)

    # 商品列表
    y -= 0.3*inch
    items = [
        ("MacBook Pro 14\"", 1, 2499.00),
        ("USB-C Cable", 1, 29.99),
        ("Magic Mouse", 1, 99.99)
    ]

    c.setFont("Helvetica-Bold", 11)
    for item_name, qty, price in items:
        c.drawString(1*inch, y, item_name)
        c.drawRightString(width - 1*inch, y, f"${price:.2f}")
        y -= 0.25*inch

    # 分隔线
    y -= 0.2*inch
    c.line(1*inch, y, width - 1*inch, y)

    # 小计
    y -= 0.3*inch
    subtotal = sum(price for _, _, price in items)

    c.setFont("Helvetica", 11)
    c.drawString(1*inch, y, "Subtotal:")
    c.drawRightString(width - 1*inch, y, f"${subtotal:.2f}")

    # GST (5%)
    y -= 0.25*inch
    gst = subtotal * 0.05
    c.drawString(1*inch, y, "GST (5%):")
    c.drawRightString(width - 1*inch, y, f"${gst:.2f}")

    # PST (8% - Ontario)
    y -= 0.25*inch
    pst = subtotal * 0.08
    c.drawString(1*inch, y, "PST (8%):")
    c.drawRightString(width - 1*inch, y, f"${pst:.2f}")

    # 分隔线
    y -= 0.3*inch
    c.setLineWidth(2)
    c.line(1*inch, y, width - 1*inch, y)
    c.setLineWidth(1)

    # 总计
    y -= 0.35*inch
    total = subtotal + gst + pst

    c.setFont("Helvetica-Bold", 14)
    c.drawString(1*inch, y, "TOTAL:")
    c.drawRightString(width - 1*inch, y, f"${total:.2f}")

    # 分隔线
    y -= 0.3*inch
    c.line(1*inch, y, width - 1*inch, y)

    # 支付信息
    y -= 0.35*inch
    c.setFont("Helvetica", 10)
    c.drawString(1*inch, y, "Payment: VISA **** 1234")
    y -= 0.2*inch
    c.drawString(1*inch, y, "Cashier: John Smith")

    # 页脚
    y -= 1*inch
    c.setFont("Helvetica-Oblique", 8)
    c.drawCentredString(width/2, y, "Thank you for shopping at Best Buy!")
    c.drawCentredString(width/2, y - 0.15*inch, "Return policy: 30 days with receipt")

    # 保存 PDF
    c.save()

    print(f"✅ 测试收据 PDF 已创建: {filename}")
    print(f"")
    print(f"📊 收据信息:")
    print(f"   商家: Best Buy Canada")
    print(f"   日期: 2026-01-12")
    print(f"   发票号: 87654321")
    print(f"   小计: ${subtotal:.2f}")
    print(f"   GST: ${gst:.2f} (5%)")
    print(f"   PST: ${pst:.2f} (8%)")
    print(f"   总计: ${total:.2f}")
    print(f"")
    print(f"测试方法:")
    print(f"   1. 访问 https://erp.juloai.com/app/purchase-invoice")
    print(f"   2. 点击 Actions → Upload Receipt (OCR)")
    print(f"   3. 上传 {filename}")
    print(f"   4. 查看识别结果")

if __name__ == "__main__":
    create_test_receipt_pdf()
