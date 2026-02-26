#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
创建测试用的加拿大收据图片

生成一张模拟的 Best Buy Canada 收据
"""

from PIL import Image, ImageDraw, ImageFont
import random

def create_test_receipt():
    """创建测试收据"""
    # 创建白色背景
    width, height = 400, 600
    image = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(image)

    # 使用默认字体
    try:
        font_large = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
        font_medium = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
    except:
        font_large = ImageFont.load_default()
        font_medium = ImageFont.load_default()
        font_small = ImageFont.load_default()

    y = 20

    # 商家名称
    draw.text((width//2 - 80, y), "BEST BUY CANADA", fill='black', font=font_large)
    y += 30

    # 地址
    draw.text((width//2 - 100, y), "123 Main St, Toronto, ON M5V 2H1", fill='black', font=font_small)
    y += 20
    draw.text((width//2 - 70, y), "Tel: (416) 123-4567", fill='black', font=font_small)
    y += 30

    # 分隔线
    draw.line([(20, y), (width-20, y)], fill='black', width=1)
    y += 20

    # 日期和发票号
    draw.text((30, y), "Date: Jan 12, 2026  Time: 14:30", fill='black', font=font_small)
    y += 20
    draw.text((30, y), "Invoice #: 87654321", fill='black', font=font_small)
    y += 30

    # 分隔线
    draw.line([(20, y), (width-20, y)], fill='black', width=1)
    y += 20

    # 商品列表
    items = [
        ("MacBook Pro 14\"", 1, 2499.00),
        ("USB-C Cable", 1, 29.99),
        ("Magic Mouse", 1, 99.99)
    ]

    for item_name, qty, price in items:
        draw.text((30, y), f"{item_name}", fill='black', font=font_medium)
        draw.text((320, y), f"${price:.2f}", fill='black', font=font_medium)
        y += 25

    y += 10

    # 分隔线
    draw.line([(20, y), (width-20, y)], fill='black', width=1)
    y += 20

    # 小计
    subtotal = sum(price for _, _, price in items)
    draw.text((30, y), "Subtotal:", fill='black', font=font_medium)
    draw.text((300, y), f"${subtotal:.2f}", fill='black', font=font_medium)
    y += 25

    # GST (5%)
    gst = subtotal * 0.05
    draw.text((30, y), "GST (5%):", fill='black', font=font_medium)
    draw.text((300, y), f"${gst:.2f}", fill='black', font=font_medium)
    y += 25

    # PST (8% - Ontario)
    pst = subtotal * 0.08
    draw.text((30, y), "PST (8%):", fill='black', font=font_medium)
    draw.text((300, y), f"${pst:.2f}", fill='black', font=font_medium)
    y += 30

    # 分隔线
    draw.line([(20, y), (width-20, y)], fill='black', width=2)
    y += 20

    # 总计
    total = subtotal + gst + pst
    draw.text((30, y), "TOTAL:", fill='black', font=font_large)
    draw.text((280, y), f"${total:.2f}", fill='black', font=font_large)
    y += 40

    # 分隔线
    draw.line([(20, y), (width-20, y)], fill='black', width=1)
    y += 20

    # 支付信息
    draw.text((30, y), "Payment: VISA **** 1234", fill='black', font=font_small)
    y += 20
    draw.text((30, y), "Cashier: John Smith", fill='black', font=font_small)

    # 保存图片
    output_file = "test_receipt.jpg"
    image.save(output_file, quality=95)
    print(f"✅ 测试收据已创建: {output_file}")
    print(f"")
    print(f"📊 收据信息:")
    print(f"   商家: Best Buy Canada")
    print(f"   日期: 2026-01-12")
    print(f"   小计: ${subtotal:.2f}")
    print(f"   GST: ${gst:.2f} (5%)")
    print(f"   PST: ${pst:.2f} (8%)")
    print(f"   总计: ${total:.2f}")
    print(f"")
    print(f"现在运行:")
    print(f"   python3 test_deepseek.py {output_file}")

if __name__ == "__main__":
    create_test_receipt()
