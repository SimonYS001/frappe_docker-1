# -*- coding: utf-8 -*-
"""
Receipt OCR Processor - Multi-Provider Support
Supports: OpenAI, DeepSeek, Claude
"""

import frappe
import requests
import base64
import json
from PIL import Image
from io import BytesIO


def recognize_receipt(file_path, provider=None):
    """
    Main entry point for receipt recognition

    Args:
        file_path: Path to receipt image file
        provider: OCR provider (OpenAI/DeepSeek/Claude), uses settings default if None

    Returns:
        dict: Extracted receipt data with structure:
        {
            "merchant_name": str,
            "merchant_address": str,
            "date": str (YYYY-MM-DD),
            "time": str (HH:MM),
            "invoice_number": str,
            "subtotal": float,
            "gst": {"amount": float, "rate": float},
            "pst": {"amount": float, "rate": float},
            "hst": {"amount": float, "rate": float},
            "total_tax": float,
            "total": float,
            "payment_method": str,
            "currency": str,
            "items": [{"description": str, "quantity": int, "unit_price": float, "total": float}],
            "confidence": float (0.0-1.0)
        }
    """
    # Get OCR settings
    settings = frappe.get_single("OCR Settings")

    if not provider:
        provider = settings.provider

    # Read and preprocess image
    image_base64 = get_image_base64(file_path)

    # Use Tesseract OCR preprocessing if enabled
    ocr_text = None
    if settings.enable_tesseract and provider == "DeepSeek":
        ocr_text = extract_text_with_tesseract(file_path, settings.tesseract_lang or "eng")

    # Call appropriate provider
    if provider == "OpenAI":
        result = recognize_with_openai(image_base64, settings)
    elif provider == "DeepSeek":
        result = recognize_with_deepseek(image_base64, ocr_text, settings)
    elif provider == "Claude":
        result = recognize_with_claude(image_base64, settings)
    else:
        frappe.throw(f"Unsupported OCR provider: {provider}")

    # Validate and clean result
    result = validate_and_clean(result)

    return result


def get_image_base64(file_path):
    """Convert image to base64 with compression"""
    with open(file_path, "rb") as f:
        image_data = f.read()

    # Compress image to save costs
    image = Image.open(BytesIO(image_data))

    # Resize if too large
    max_size = (1280, 1280)
    if image.size[0] > max_size[0] or image.size[1] > max_size[1]:
        image.thumbnail(max_size, Image.Resampling.LANCZOS)

        buffer = BytesIO()
        image.save(buffer, format="JPEG", quality=85)
        image_data = buffer.getvalue()

    return base64.b64encode(image_data).decode()


def extract_text_with_tesseract(file_path, lang="eng"):
    """Extract text using Tesseract OCR"""
    try:
        import pytesseract
        from PIL import Image as PILImage

        img = PILImage.open(file_path)
        ocr_text = pytesseract.image_to_string(img, lang=lang)
        return ocr_text
    except ImportError:
        frappe.log_error("Tesseract not installed", "OCR Error")
        return None
    except Exception as e:
        frappe.log_error(f"Tesseract OCR failed: {str(e)}", "OCR Error")
        return None


def get_receipt_prompt():
    """Get the standardized prompt for Canadian receipt recognition"""
    return """You are an expert at extracting information from Canadian receipts.

Analyze this receipt and extract ALL information. Return ONLY valid JSON with this structure:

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


def recognize_with_openai(image_base64, settings):
    """Recognize receipt using OpenAI GPT-4o"""
    if not settings.openai_api_key:
        frappe.throw("OpenAI API Key not configured")

    headers = {
        "Authorization": f"Bearer {settings.get_password('openai_api_key')}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": settings.openai_model or "gpt-4o",
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": get_receipt_prompt()
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{image_base64}"
                        }
                    }
                ]
            }
        ],
        "max_tokens": 2048,
        "temperature": 0.1
    }

    base_url = settings.openai_base_url or "https://api.openai.com/v1"
    response = requests.post(
        f"{base_url}/chat/completions",
        headers=headers,
        json=payload,
        timeout=60
    )

    if response.status_code != 200:
        frappe.throw(f"OpenAI API Error: {response.text}")

    result = response.json()
    content = result["choices"][0]["message"]["content"]

    # Log usage for cost tracking
    usage = result.get("usage", {})
    frappe.log_error(f"OpenAI Usage: {usage}", "OCR Usage")

    return extract_json(content)


def recognize_with_deepseek(image_base64, ocr_text, settings):
    """Recognize receipt using DeepSeek (text-based mode)"""
    if not settings.deepseek_api_key:
        frappe.throw("DeepSeek API Key not configured")

    headers = {
        "Authorization": f"Bearer {settings.get_password('deepseek_api_key')}",
        "Content-Type": "application/json"
    }

    # If OCR text is available, use text mode; otherwise try image mode
    if ocr_text:
        payload = {
            "model": settings.deepseek_model or "deepseek-chat",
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
    else:
        frappe.throw("DeepSeek requires Tesseract OCR preprocessing. Please enable Tesseract in OCR Settings.")

    base_url = settings.deepseek_base_url or "https://api.deepseek.com/v1"
    response = requests.post(
        f"{base_url}/chat/completions",
        headers=headers,
        json=payload,
        timeout=60
    )

    if response.status_code != 200:
        frappe.throw(f"DeepSeek API Error: {response.text}")

    result = response.json()
    content = result["choices"][0]["message"]["content"]

    # Log usage for cost tracking
    usage = result.get("usage", {})
    frappe.log_error(f"DeepSeek Usage: {usage}", "OCR Usage")

    return extract_json(content)


def recognize_with_claude(image_base64, settings):
    """Recognize receipt using Claude"""
    if not settings.claude_api_key:
        frappe.throw("Claude API Key not configured")

    headers = {
        "x-api-key": settings.get_password('claude_api_key'),
        "Content-Type": "application/json",
        "anthropic-version": "2023-06-01"
    }

    payload = {
        "model": settings.claude_model or "claude-3-5-sonnet-20241022",
        "max_tokens": 2048,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": "image/jpeg",
                            "data": image_base64
                        }
                    },
                    {
                        "type": "text",
                        "text": get_receipt_prompt()
                    }
                ]
            }
        ],
        "temperature": 0.1
    }

    response = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers=headers,
        json=payload,
        timeout=60
    )

    if response.status_code != 200:
        frappe.throw(f"Claude API Error: {response.text}")

    result = response.json()
    content = result["content"][0]["text"]

    # Log usage for cost tracking
    usage = result.get("usage", {})
    frappe.log_error(f"Claude Usage: {usage}", "OCR Usage")

    return extract_json(content)


def extract_json(text):
    """Extract JSON from AI response (handles markdown code blocks)"""
    import re

    # Case 1: Pure JSON
    if text.strip().startswith("{"):
        try:
            return json.loads(text.strip())
        except:
            pass

    # Case 2: Markdown code block with ```json
    if "```json" in text:
        json_text = text.split("```json")[1].split("```")[0].strip()
        return json.loads(json_text)

    # Case 3: Markdown code block with ```
    if "```" in text:
        json_text = text.split("```")[1].split("```")[0].strip()
        return json.loads(json_text)

    # Case 4: Find JSON object
    match = re.search(r'\{[\s\S]*\}', text)
    if match:
        return json.loads(match.group(0))

    frappe.throw("Failed to extract JSON from AI response")


def validate_and_clean(data):
    """Validate and clean extracted data"""
    # Ensure required fields exist
    required_fields = ["merchant_name", "date", "total", "currency"]
    for field in required_fields:
        if field not in data or not data[field]:
            data[field] = "" if field in ["merchant_name", "date", "currency"] else 0.0

    # Set default currency
    if not data.get("currency"):
        data["currency"] = "CAD"

    # Calculate confidence if not provided
    if "confidence" not in data:
        # Simple heuristic: check how many fields are filled
        filled_fields = sum(1 for v in data.values() if v)
        total_fields = len(data)
        data["confidence"] = filled_fields / total_fields

    # Ensure tax structure
    for tax_type in ["gst", "pst", "hst"]:
        if tax_type not in data:
            data[tax_type] = {"amount": 0.0, "rate": 0.0}

    # Ensure items is a list
    if "items" not in data:
        data["items"] = []

    return data


@frappe.whitelist()
def process_receipt_file(file_name, provider=None):
    """
    Frappe whitelisted method to process receipt file

    Args:
        file_name: Name of the uploaded file in Frappe File DocType
        provider: Optional provider override

    Returns:
        dict: Extracted receipt data
    """
    # Get file path from Frappe File
    file_doc = frappe.get_doc("File", {"file_name": file_name})
    file_path = file_doc.get_full_path()

    # Process receipt
    result = recognize_receipt(file_path, provider)

    return result
