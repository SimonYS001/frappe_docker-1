#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DeepSeek API 快速测试脚本

使用方法:
python3 test_deepseek.py [图片路径]
"""

import requests
import base64
import json
import sys
from PIL import Image
from io import BytesIO

# DeepSeek API 配置
API_KEY = "sk-e7fcd115caac40bab792fbd5dc54087b"
API_BASE = "https://api.deepseek.com/v1"

def get_image_base64(image_path):
    """读取图片并转为 base64"""
    with open(image_path, "rb") as f:
        image_data = f.read()

    # 压缩图片（节省成本）
    image = Image.open(BytesIO(image_data))

    # 调整大小
    max_size = (1280, 1280)
    if image.size[0] > max_size[0] or image.size[1] > max_size[1]:
        image.thumbnail(max_size, Image.Resampling.LANCZOS)

        buffer = BytesIO()
        image.save(buffer, format="JPEG", quality=85)
        image_data = buffer.getvalue()

    return base64.b64encode(image_data).decode()

def get_receipt_prompt():
    """获取加拿大收据识别 Prompt"""
    return """You are an expert at extracting information from Canadian receipts.

Analyze this receipt image and extract ALL information. Return ONLY valid JSON with this structure:

{
  "merchant_name": "商家名称",
  "merchant_address": "商家地址（如有）",
  "date": "YYYY-MM-DD 格式日期",
  "time": "HH:MM 格式时间（如有）",
  "invoice_number": "发票号",
  "subtotal": 小计金额（数字）,
  "gst": {
    "amount": GST金额（数字）,
    "rate": GST税率（小数，如0.05）
  },
  "pst": {
    "amount": PST金额（数字）,
    "rate": PST税率（小数）
  },
  "hst": {
    "amount": HST金额（数字）,
    "rate": HST税率（小数）
  },
  "total_tax": 总税额,
  "total": 总金额,
  "payment_method": "支付方式",
  "currency": "CAD",
  "items": [
    {
      "description": "商品描述",
      "quantity": 数量,
      "unit_price": 单价,
      "total": 总价
    }
  ],
  "confidence": 0.0-1.0
}

RULES:
1. All amounts must be numbers (no $ or comma)
2. Date format: YYYY-MM-DD
3. Tax rates as decimals (0.05 for 5%)
4. GST = 5% (federal tax)
5. PST varies by province (BC: 7%, ON: 8%)
6. Some provinces use HST (ON: 13%, NS: 15%)
7. Return ONLY JSON, no explanation"""

def recognize_receipt(image_path):
    """使用 DeepSeek 识别收据"""
    print(f"📸 读取图片: {image_path}")
    image_base64 = get_image_base64(image_path)
    print(f"✅ 图片已转换为 base64 (大小: {len(image_base64)} 字符)")

    # 构建请求
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    # DeepSeek 使用文本模式，将图片信息作为文本提示
    # 或者使用 OCR 预处理

    # 先用 Tesseract OCR 提取文本
    try:
        import pytesseract
        from PIL import Image as PILImage

        # 读取图片
        img = PILImage.open(image_path)
        ocr_text = pytesseract.image_to_string(img)

        print(f"📝 OCR 提取的文本:")
        print(f"{'─'*60}")
        print(ocr_text)
        print(f"{'─'*60}\n")

        # 构建请求（纯文本模式）
        payload = {
            "model": "deepseek-chat",
            "messages": [
                {
                    "role": "system",
                    "content": "You are an expert at extracting structured data from Canadian receipt OCR text. The OCR may have errors, so use your intelligence to correct them."
                },
                {
                    "role": "user",
                    "content": f"""Here is the OCR text from a Canadian receipt. Please extract all information and return as JSON.

OCR Text:
{ocr_text}

{get_receipt_prompt()}"""
                }
            ],
            "max_tokens": 2048,
            "temperature": 0.1
        }
    except ImportError:
        print("⚠️  Tesseract 未安装，尝试使用 GPT-4o Vision...")
        print("安装 Tesseract: apt-get install tesseract-ocr pytesseract")
        return None
    except Exception as e:
        print(f"⚠️  OCR 处理失败: {e}")
        return None

    print(f"🚀 发送请求到 DeepSeek API...")

    try:
        response = requests.post(
            f"{API_BASE}/chat/completions",
            headers=headers,
            json=payload,
            timeout=60
        )

        print(f"📡 响应状态码: {response.status_code}")

        if response.status_code != 200:
            print(f"❌ 错误: {response.text}")
            return None

        result = response.json()

        # 提取响应内容
        content = result["choices"][0]["message"]["content"]

        print(f"\n{'='*60}")
        print(f"📄 DeepSeek 原始响应:")
        print(f"{'='*60}")
        print(content)
        print(f"{'='*60}\n")

        # 解析 JSON
        json_data = extract_json(content)

        if json_data:
            print(f"✅ JSON 解析成功！\n")
            print_receipt_summary(json_data)

            # 使用信息
            usage = result.get("usage", {})
            print(f"\n💰 API 使用统计:")
            print(f"   Input tokens: {usage.get('prompt_tokens', 0)}")
            print(f"   Output tokens: {usage.get('completion_tokens', 0)}")
            print(f"   Total tokens: {usage.get('total_tokens', 0)}")

            # 成本估算
            input_cost = usage.get('prompt_tokens', 0) * 0.14 / 1_000_000
            output_cost = usage.get('completion_tokens', 0) * 0.28 / 1_000_000
            total_cost = input_cost + output_cost
            print(f"   估算成本: ${total_cost:.6f} (约 ¥{total_cost * 7:.4f})")

        return json_data

    except requests.exceptions.Timeout:
        print("❌ 请求超时，请重试")
        return None
    except Exception as e:
        print(f"❌ 错误: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

def extract_json(text):
    """从文本中提取 JSON"""
    import re

    # 情况 1: 纯 JSON
    if text.strip().startswith("{"):
        try:
            return json.loads(text.strip())
        except:
            pass

    # 情况 2: markdown 代码块
    if "```json" in text:
        json_text = text.split("```json")[1].split("```")[0].strip()
        return json.loads(json_text)

    if "```" in text:
        json_text = text.split("```")[1].split("```")[0].strip()
        return json.loads(json_text)

    # 情况 3: 查找 JSON 对象
    match = re.search(r'\{[\s\S]*\}', text)
    if match:
        return json.loads(match.group(0))

    print("⚠️  无法提取 JSON")
    return None

def print_receipt_summary(data):
    """打印收据摘要"""
    print(f"📊 识别结果摘要:")
    print(f"{'─'*60}")
    print(f"🏪 商家: {data.get('merchant_name', 'N/A')}")
    print(f"📍 地址: {data.get('merchant_address', 'N/A')}")
    print(f"📅 日期: {data.get('date', 'N/A')} {data.get('time', '')}")
    print(f"🔢 发票号: {data.get('invoice_number', 'N/A')}")
    print(f"")
    print(f"💵 金额信息:")
    print(f"   小计: ${data.get('subtotal', 0):.2f}")

    gst = data.get('gst', {})
    if gst.get('amount', 0) > 0:
        print(f"   GST ({gst.get('rate', 0)*100:.1f}%): ${gst.get('amount', 0):.2f}")

    pst = data.get('pst', {})
    if pst.get('amount', 0) > 0:
        print(f"   PST ({pst.get('rate', 0)*100:.1f}%): ${pst.get('amount', 0):.2f}")

    hst = data.get('hst', {})
    if hst.get('amount', 0) > 0:
        print(f"   HST ({hst.get('rate', 0)*100:.1f}%): ${hst.get('amount', 0):.2f}")

    print(f"   总税额: ${data.get('total_tax', 0):.2f}")
    print(f"   ─────────────────────")
    print(f"   总计: ${data.get('total', 0):.2f} CAD")
    print(f"")
    print(f"💳 支付方式: {data.get('payment_method', 'N/A')}")
    print(f"")

    items = data.get('items', [])
    if items:
        print(f"🛒 商品明细 ({len(items)} 项):")
        for i, item in enumerate(items, 1):
            print(f"   {i}. {item.get('description', 'N/A')}")
            print(f"      数量: {item.get('quantity', 1)} × ${item.get('unit_price', 0):.2f} = ${item.get('total', 0):.2f}")

    print(f"")
    print(f"🎯 置信度: {data.get('confidence', 0)*100:.1f}%")
    print(f"{'─'*60}")

def main():
    """主函数"""
    print(f"{'='*60}")
    print(f"  DeepSeek Receipt OCR 测试")
    print(f"{'='*60}\n")

    if len(sys.argv) < 2:
        print("❌ 请提供图片路径")
        print(f"\n使用方法:")
        print(f"  python3 test_deepseek.py /path/to/receipt.jpg")
        print(f"\n或者使用测试图片:")
        print(f"  python3 test_deepseek.py test_receipt.jpg")
        sys.exit(1)

    image_path = sys.argv[1]

    # 检查文件是否存在
    import os
    if not os.path.exists(image_path):
        print(f"❌ 文件不存在: {image_path}")
        sys.exit(1)

    # 识别
    result = recognize_receipt(image_path)

    if result:
        # 保存结果
        output_file = "deepseek_result.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

        print(f"\n💾 结果已保存到: {output_file}")
        print(f"✅ 测试完成！")
    else:
        print(f"\n❌ 识别失败")
        sys.exit(1)

if __name__ == "__main__":
    main()
