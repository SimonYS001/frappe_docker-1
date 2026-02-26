# -*- coding: utf-8 -*-
"""
Purchase Invoice OCR Processor
集成到 ERPNext Purchase Invoice
支持图片 (JPG, PNG) 和 PDF 文件
"""

import frappe
import requests
import base64
import json
import os
from PIL import Image
from io import BytesIO


@frappe.whitelist()
def process_receipt_and_create(file_name, file_url, provider=None, auto_submit=0):
    """
    处理收据并自动创建 Purchase Invoice

    Args:
        file_name: 文件名
        file_url: 文件 URL
        provider: OCR 提供商
        auto_submit: 是否自动提交

    Returns:
        dict: {
            "success": True,
            "invoice_name": "PI-00001",
            "ocr_data": {...},
            "confidence": 0.95
        }
    """
    try:
        # 1. 获取文件路径
        file_doc = frappe.get_doc("File", {"file_url": file_url})
        file_path = file_doc.get_full_path()

        # 2. 检查文件类型
        file_extension = os.path.splitext(file_path)[1].lower()

        # 3. OCR 识别（支持图片和 PDF）
        ocr_data = recognize_receipt(file_path, file_extension, provider)

        # 3. 创建 Purchase Invoice
        invoice = create_purchase_invoice_from_ocr(ocr_data, file_url)

        # 4. 始终保持为 Draft 状态，需要用户手动审核后提交
        # OCR 识别不是 100% 准确，必须人工检查
        # auto_submit 功能已禁用

        return {
            "success": True,
            "invoice_name": invoice.name,
            "ocr_data": ocr_data,
            "confidence": ocr_data.get("confidence", 0)
        }

    except Exception as e:
        frappe.log_error(f"OCR Processing Error: {str(e)}", "Purchase Invoice OCR")
        frappe.throw(f"Failed to process receipt: {str(e)}")


def recognize_receipt(file_path, file_extension, provider=None):
    """
    识别收据（支持图片和 PDF）

    Args:
        file_path: 文件路径
        file_extension: 文件扩展名 (.jpg, .png, .pdf)
        provider: OCR 提供商

    Returns:
        dict: 结构化的收据数据
    """
    # 判断文件类型
    is_pdf = file_extension == '.pdf'

    if is_pdf:
        # PDF 文件处理
        image_base64 = convert_pdf_to_image_base64(file_path)
        ocr_text = extract_text_from_pdf(file_path)
    else:
        # 图片文件处理
        image_base64 = get_image_base64(file_path)
        ocr_text = extract_text_with_tesseract(file_path)

    # 如果没有指定 provider，使用 DeepSeek
    if not provider:
        provider = "DeepSeek"

    # 调用 AI Provider
    if provider == "DeepSeek":
        result = recognize_with_deepseek(ocr_text, image_base64)
    elif provider == "OpenAI":
        result = recognize_with_openai(image_base64)
    elif provider == "Claude":
        result = recognize_with_claude(image_base64)
    else:
        result = recognize_with_deepseek(ocr_text, image_base64)

    # 验证和清洗数据
    result = validate_and_clean(result)

    return result


def get_image_base64(file_path):
    """压缩图片并转换为 base64"""
    with open(file_path, "rb") as f:
        image_data = f.read()

    image = Image.open(BytesIO(image_data))

    # 压缩
    max_size = (1280, 1280)
    if image.size[0] > max_size[0] or image.size[1] > max_size[1]:
        image.thumbnail(max_size, Image.Resampling.LANCZOS)
        buffer = BytesIO()
        image.save(buffer, format="JPEG", quality=85)
        image_data = buffer.getvalue()

    return base64.b64encode(image_data).decode()


def extract_text_with_tesseract(file_path):
    """使用 Tesseract OCR 提取文本"""
    try:
        import pytesseract
        from PIL import Image as PILImage

        img = PILImage.open(file_path)
        ocr_text = pytesseract.image_to_string(img, lang="eng")
        return ocr_text
    except Exception as e:
        frappe.log_error(f"Tesseract OCR failed: {str(e)}", "OCR Error")
        return None


def extract_text_from_pdf(file_path):
    """从 PDF 提取文本（支持文本型和图片型 PDF）"""
    try:
        # 方法 1: 使用 PyPDF2 提取文本型 PDF
        try:
            import PyPDF2

            text = ""
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"

            if text.strip():
                return text
        except Exception as e:
            frappe.log_error(f"PyPDF2 extraction failed: {str(e)}", "PDF Text Extraction")

        # 方法 2: 使用 pdf2image + Tesseract 处理图片型 PDF
        try:
            from pdf2image import convert_from_path
            import pytesseract

            # 转换 PDF 为图片（只处理第一页）
            images = convert_from_path(file_path, first_page=1, last_page=1)

            if images:
                # 对第一页进行 OCR
                text = pytesseract.image_to_string(images[0], lang="eng")
                return text
        except Exception as e:
            frappe.log_error(f"pdf2image + Tesseract failed: {str(e)}", "PDF OCR")

        # 方法 3: 使用 pdfplumber（更强大的文本提取）
        try:
            import pdfplumber

            text = ""
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"

            if text.strip():
                return text
        except Exception as e:
            frappe.log_error(f"pdfplumber extraction failed: {str(e)}", "PDF Text Extraction")

        # 如果所有方法都失败
        frappe.throw("Failed to extract text from PDF. Please ensure pdf2image, PyPDF2, or pdfplumber is installed.")

    except Exception as e:
        frappe.log_error(f"PDF text extraction error: {str(e)}", "PDF Error")
        return None


def convert_pdf_to_image_base64(file_path):
    """将 PDF 第一页转换为图片 base64（用于发送给 AI）"""
    try:
        from pdf2image import convert_from_path

        # 转换第一页为图片
        images = convert_from_path(file_path, first_page=1, last_page=1, dpi=200)

        if not images:
            frappe.throw("Failed to convert PDF to image")

        # 转换为 base64
        img = images[0]

        # 压缩
        max_size = (1280, 1280)
        if img.size[0] > max_size[0] or img.size[1] > max_size[1]:
            img.thumbnail(max_size, Image.Resampling.LANCZOS)

        # 转为 JPEG 并编码
        buffer = BytesIO()
        img.save(buffer, format="JPEG", quality=85)
        image_data = buffer.getvalue()

        return base64.b64encode(image_data).decode()

    except Exception as e:
        frappe.log_error(f"PDF to image conversion failed: {str(e)}", "PDF Conversion Error")
        frappe.throw("Failed to convert PDF to image. Please ensure pdf2image and poppler are installed.")


def recognize_with_deepseek(ocr_text, image_base64):
    """使用 DeepSeek 识别（需要 API Key: sk-e7fcd115caac40bab792fbd5dc54087b）"""
    if not ocr_text:
        frappe.throw("Tesseract OCR failed. Cannot use DeepSeek without OCR text.")

    headers = {
        "Authorization": "Bearer sk-e7fcd115caac40bab792fbd5dc54087b",
        "Content-Type": "application/json"
    }

    payload = {
        "model": "deepseek-chat",
        "messages": [
            {
                "role": "system",
                "content": "You are an expert at extracting structured data from Canadian receipt OCR text."
            },
            {
                "role": "user",
                "content": f"""Extract all information from this Canadian receipt OCR text and return as JSON.

OCR Text:
{ocr_text}

{get_receipt_prompt()}"""
            }
        ],
        "max_tokens": 2048,
        "temperature": 0.1
    }

    response = requests.post(
        "https://api.deepseek.com/v1/chat/completions",
        headers=headers,
        json=payload,
        timeout=60
    )

    if response.status_code != 200:
        frappe.throw(f"DeepSeek API Error: {response.text}")

    result = response.json()
    content = result["choices"][0]["message"]["content"]

    return extract_json(content)


def recognize_with_openai(image_base64):
    """使用 OpenAI GPT-4o"""
    frappe.throw("OpenAI not configured. Please use DeepSeek or configure OpenAI API Key in settings.")


def recognize_with_claude(image_base64):
    """使用 Claude"""
    frappe.throw("Claude not configured. Please use DeepSeek or configure Claude API Key in settings.")


def get_receipt_prompt():
    """获取标准化的 Prompt"""
    return """Return ONLY valid JSON with this structure:

{
  "merchant_name": "string",
  "merchant_address": "string",
  "date": "YYYY-MM-DD",
  "time": "HH:MM",
  "invoice_number": "string",
  "subtotal": number,
  "gst": {"amount": number, "rate": number},
  "pst": {"amount": number, "rate": number},
  "hst": {"amount": number, "rate": number},
  "total_tax": number,
  "total": number,
  "payment_method": "string",
  "currency": "CAD",
  "items": [
    {
      "description": "string",
      "quantity": number,
      "unit_price": number,
      "total": number
    }
  ],
  "confidence": number (0.0-1.0)
}

RULES:
1. All amounts are numbers (no $ or comma)
2. Date format: YYYY-MM-DD
3. Tax rates as decimals (0.05 for 5%)
4. GST = 5% (federal)
5. PST varies by province
6. Return ONLY JSON"""


def extract_json(text):
    """从 AI 响应中提取 JSON"""
    import re

    # 纯 JSON
    if text.strip().startswith("{"):
        try:
            return json.loads(text.strip())
        except:
            pass

    # Markdown 代码块
    if "```json" in text:
        json_text = text.split("```json")[1].split("```")[0].strip()
        return json.loads(json_text)

    if "```" in text:
        json_text = text.split("```")[1].split("```")[0].strip()
        return json.loads(json_text)

    # 正则查找
    match = re.search(r'\{[\s\S]*\}', text)
    if match:
        return json.loads(match.group(0))

    frappe.throw("Failed to extract JSON from AI response")


def validate_and_clean(data):
    """验证和清洗数据"""
    # 确保必填字段
    if not data.get("merchant_name"):
        data["merchant_name"] = "Unknown Merchant"

    if not data.get("currency"):
        data["currency"] = "CAD"

    if not data.get("total"):
        data["total"] = 0.0

    # 税额结构
    for tax_type in ["gst", "pst", "hst"]:
        if tax_type not in data:
            data[tax_type] = {"amount": 0.0, "rate": 0.0}

    # Items
    if "items" not in data:
        data["items"] = []

    # 置信度
    if "confidence" not in data:
        filled_fields = sum(1 for v in data.values() if v)
        data["confidence"] = filled_fields / len(data)

    return data


def create_purchase_invoice_from_ocr(ocr_data, receipt_file_url):
    """
    从 OCR 数据创建 Purchase Invoice

    Args:
        ocr_data: OCR 识别的数据
        receipt_file_url: 收据文件 URL

    Returns:
        Purchase Invoice doc
    """
    # 创建新的 Purchase Invoice
    invoice = frappe.new_doc("Purchase Invoice")

    # 基本信息
    invoice.posting_date = ocr_data.get("date") or frappe.utils.today()
    invoice.bill_no = ocr_data.get("invoice_number")
    invoice.bill_date = ocr_data.get("date")

    # 供应商（尝试匹配或创建默认）
    merchant_name = ocr_data.get("merchant_name")
    supplier = None

    if merchant_name:
        # 尝试查找现有供应商
        supplier = frappe.db.get_value("Supplier", {"supplier_name": merchant_name}, "name")

    if not supplier:
        # 如果没有找到，使用或创建默认供应商
        default_supplier = frappe.db.get_value("Supplier", {"supplier_name": "OCR Unmatched Supplier"}, "name")

        if not default_supplier:
            # 创建默认供应商
            try:
                default_supplier_doc = frappe.get_doc({
                    "doctype": "Supplier",
                    "supplier_name": "OCR Unmatched Supplier",
                    "supplier_group": "All Supplier Groups",
                    "supplier_type": "Company"
                })
                default_supplier_doc.insert(ignore_permissions=True)
                frappe.db.commit()
                default_supplier = default_supplier_doc.name
            except:
                # 如果创建失败，使用第一个可用的供应商
                default_supplier = frappe.db.get_value("Supplier", {}, "name")

        supplier = default_supplier

        if merchant_name:
            invoice.add_comment("Comment", f"⚠️ Supplier '{merchant_name}' not found in system. Using default supplier. Please update manually.")

    invoice.supplier = supplier

    # 币种
    invoice.currency = ocr_data.get("currency", "CAD")

    # 获取默认费用科目
    default_expense_account = frappe.db.get_value(
        "Company",
        invoice.company,
        "default_expense_account"
    ) or "Cost of Goods Sold - JULO"

    # 添加商品明细
    items = ocr_data.get("items", [])
    if items:
        for item_data in items:
            item = invoice.append("items", {})
            item.item_name = item_data.get("description", "OCR Extracted Item")
            item.description = item_data.get("description", "")
            item.qty = item_data.get("quantity", 1)
            item.rate = item_data.get("unit_price", item_data.get("total", 0))
            item.amount = item_data.get("total", 0)
            item.expense_account = default_expense_account
    else:
        # 没有明细，添加一个总额行
        item = invoice.append("items", {})
        item.item_name = f"Receipt from {merchant_name or 'Unknown'}"
        item.description = f"OCR extracted from receipt {ocr_data.get('invoice_number', '')}"
        item.qty = 1
        item.rate = ocr_data.get("subtotal", ocr_data.get("total", 0))
        item.amount = ocr_data.get("subtotal", ocr_data.get("total", 0))
        item.expense_account = default_expense_account

    # 添加备注
    notes = []
    notes.append(f"📋 **Created from OCR Receipt Recognition**")
    notes.append(f"")
    notes.append(f"⚠️ **IMPORTANT: Please Review and Edit All Fields**")
    notes.append(f"OCR recognition may not be 100% accurate. Please verify:")
    notes.append(f"  • Supplier name and details")
    notes.append(f"  • Item descriptions and quantities")
    notes.append(f"  • Amounts and tax calculations")
    notes.append(f"  • Expense accounts")
    notes.append(f"")
    notes.append(f"🤖 Provider: DeepSeek")
    notes.append(f"🎯 Confidence: {(ocr_data.get('confidence', 0) * 100):.1f}%")
    notes.append(f"📅 Receipt Date: {ocr_data.get('date', 'N/A')}")
    notes.append(f"🏪 Merchant: {merchant_name or 'N/A'}")

    if ocr_data.get("gst", {}).get("amount", 0) > 0:
        notes.append(f"💰 GST: ${ocr_data['gst']['amount']:.2f} ({ocr_data['gst']['rate']*100:.1f}%)")
    if ocr_data.get("pst", {}).get("amount", 0) > 0:
        notes.append(f"💰 PST: ${ocr_data['pst']['amount']:.2f} ({ocr_data['pst']['rate']*100:.1f}%)")
    if ocr_data.get("hst", {}).get("amount", 0) > 0:
        notes.append(f"💰 HST: ${ocr_data['hst']['amount']:.2f} ({ocr_data['hst']['rate']*100:.1f}%)")

    invoice.remarks = "\n".join(notes)

    # 保存为 Draft（不提交，允许编辑）
    invoice.insert()

    # 添加评论提醒用户审核
    invoice.add_comment("Comment", """
        <strong>⚠️ OCR Data Requires Manual Review</strong><br><br>
        This invoice was automatically created from OCR recognition.
        Please carefully review and edit the following before submitting:<br>
        <ul>
            <li><strong>Supplier:</strong> Verify or update the supplier information</li>
            <li><strong>Items:</strong> Check item descriptions, quantities, and prices</li>
            <li><strong>Amounts:</strong> Verify subtotal, taxes, and total amounts</li>
            <li><strong>Accounts:</strong> Confirm expense accounts are correct</li>
            <li><strong>Dates:</strong> Verify posting date and bill date</li>
        </ul>
        <strong>All fields are editable in Draft status.</strong>
    """)

    # 附加收据图片
    attach_receipt_to_invoice(invoice.name, receipt_file_url)

    return invoice


def attach_receipt_to_invoice(invoice_name, file_url):
    """附加收据到发票"""
    try:
        file_name = file_url.split("/").pop()
        file_doc = frappe.get_doc("File", {"file_url": file_url})

        file_doc.attached_to_doctype = "Purchase Invoice"
        file_doc.attached_to_name = invoice_name
        file_doc.save(ignore_permissions=True)
        frappe.db.commit()
    except Exception as e:
        frappe.log_error(f"Failed to attach file: {str(e)}", "OCR Attachment Error")
