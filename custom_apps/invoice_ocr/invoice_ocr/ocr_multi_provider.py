# -*- coding: utf-8 -*-
"""
多 AI 提供商的 Receipt OCR 识别
支持: OpenAI GPT-4 Vision, DeepSeek, Claude 3.5

Author: Simon Yang
Created: 2026-01-12
"""

import frappe
import base64
import json
import requests
from PIL import Image
from io import BytesIO
from frappe.utils import get_files_path, flt, getdate

# ============================================================================
# 核心识别函数（统一入口）
# ============================================================================

def recognize_receipt(file_name, provider=None):
    """
    识别收据（支持多个 AI 提供商）

    Args:
        file_name: File DocType 的名称
        provider: AI 提供商 ("openai", "deepseek", "claude", None=自动)

    Returns:
        dict: 结构化的收据数据
    """
    # 1. 获取配置
    settings = frappe.get_single("OCR Settings")

    # 2. 确定使用哪个提供商
    if not provider:
        provider = settings.default_provider or "openai"

    # 3. 获取文件
    file_doc = frappe.get_doc("File", file_name)

    # 4. 读取图片并转为 base64
    image_base64 = get_image_base64(file_doc)

    # 5. 根据提供商调用对应的 API
    try:
        if provider == "openai":
            result = recognize_with_openai(image_base64, settings)
        elif provider == "deepseek":
            result = recognize_with_deepseek(image_base64, settings)
        elif provider == "claude":
            result = recognize_with_claude(image_base64, settings)
        else:
            frappe.throw(f"不支持的 AI 提供商: {provider}")

        # 6. 验证和清理数据
        validated_result = validate_and_clean(result)
        validated_result["provider"] = provider

        return validated_result

    except Exception as e:
        frappe.log_error(f"AI 识别失败 ({provider}): {str(e)}", "OCR Error")

        # 7. 自动切换到备用提供商
        if provider != settings.fallback_provider and settings.fallback_provider:
            frappe.msgprint(
                f"{provider} 识别失败，切换到 {settings.fallback_provider}",
                indicator="orange"
            )
            return recognize_receipt(file_name, provider=settings.fallback_provider)

        raise


# ============================================================================
# OpenAI GPT-4 Vision 实现
# ============================================================================

def recognize_with_openai(image_base64, settings):
    """
    使用 OpenAI GPT-4 Vision 识别收据

    文档: https://platform.openai.com/docs/guides/vision
    模型: gpt-4-vision-preview 或 gpt-4o
    """
    import openai

    # 配置 API Key
    openai.api_key = settings.get_password("openai_api_key")

    # 可选：自定义 Base URL（用于代理或兼容的 API）
    if settings.openai_base_url:
        openai.api_base = settings.openai_base_url

    # 选择模型
    model = settings.openai_model or "gpt-4o"  # gpt-4o 更便宜更快

    # 构建请求
    response = openai.ChatCompletion.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": get_system_prompt()
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": get_user_prompt()
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{image_base64}",
                            "detail": "high"  # high: 更准确，low: 更快更便宜
                        }
                    }
                ]
            }
        ],
        max_tokens=2048,
        temperature=0.1  # 低温度 = 更确定性的输出
    )

    # 解析响应
    content = response.choices[0].message.content

    # 提取 JSON（可能包含在 markdown 代码块中）
    json_data = extract_json_from_text(content)

    return json_data


# ============================================================================
# DeepSeek 实现
# ============================================================================

def recognize_with_deepseek(image_base64, settings):
    """
    使用 DeepSeek Vision 识别收据

    文档: https://platform.deepseek.com/api-docs/
    模型: deepseek-vl (视觉语言模型)

    注意: DeepSeek 使用 OpenAI 兼容的 API 格式
    """
    # DeepSeek API 端点
    api_base = "https://api.deepseek.com/v1"
    api_key = settings.get_password("deepseek_api_key")

    # 构建请求头
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    # 构建请求体（OpenAI 兼容格式）
    payload = {
        "model": "deepseek-vl",
        "messages": [
            {
                "role": "system",
                "content": get_system_prompt()
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": get_user_prompt()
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

    # 发送请求
    response = requests.post(
        f"{api_base}/chat/completions",
        headers=headers,
        json=payload,
        timeout=60
    )

    response.raise_for_status()

    # 解析响应
    result = response.json()
    content = result["choices"][0]["message"]["content"]

    # 提取 JSON
    json_data = extract_json_from_text(content)

    return json_data


# ============================================================================
# Claude 3.5 实现（备选）
# ============================================================================

def recognize_with_claude(image_base64, settings):
    """
    使用 Claude 3.5 Sonnet 识别收据

    文档: https://docs.anthropic.com/claude/docs/vision
    """
    import anthropic

    client = anthropic.Anthropic(
        api_key=settings.get_password("claude_api_key")
    )

    message = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=2048,
        messages=[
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
                        "text": get_system_prompt() + "\n\n" + get_user_prompt()
                    }
                ]
            }
        ]
    )

    content = message.content[0].text
    json_data = extract_json_from_text(content)

    return json_data


# ============================================================================
# Prompt 模板
# ============================================================================

def get_system_prompt():
    """系统 Prompt（角色定义）"""
    return """You are an expert AI assistant specialized in extracting structured data from Canadian receipts.

You have deep knowledge of:
- Canadian retail formats (Best Buy, Staples, Apple Store, etc.)
- Canadian tax system (GST, PST, HST)
- Common receipt layouts and variations
- Date and currency formats used in Canada

Your task is to accurately extract ALL information from receipt images and return ONLY valid JSON."""


def get_user_prompt():
    """用户 Prompt（具体任务）"""
    return """Analyze this Canadian receipt image and extract the following information.

Return ONLY a valid JSON object (no markdown, no explanation) with this EXACT structure:

{
  "merchant_name": "商家名称（必需）",
  "merchant_address": "商家地址（如果可见）",
  "merchant_phone": "商家电话（如果可见）",
  "date": "YYYY-MM-DD 格式的日期（必需）",
  "time": "HH:MM 格式的时间（如果可见）",
  "invoice_number": "发票/收据号码（如果可见）",
  "subtotal": 小计金额（数字，不含 $ 符号）,
  "gst": {
    "amount": GST 金额（数字，如果没有则为 0）,
    "rate": GST 税率（小数，如 0.05，如果没有则为 0）
  },
  "pst": {
    "amount": PST 金额（数字，如果没有则为 0）,
    "rate": PST 税率（小数，如果没有则为 0）
  },
  "hst": {
    "amount": HST 金额（数字，如果没有则为 0）,
    "rate": HST 税率（小数，如果没有则为 0）
  },
  "total_tax": 总税额（GST + PST 或 HST）,
  "total": 总金额（必需）,
  "payment_method": "支付方式（如 VISA, Cash, Debit）",
  "currency": "CAD",
  "items": [
    {
      "description": "商品描述",
      "quantity": 数量（数字，默认 1）,
      "unit_price": 单价（数字）,
      "total": 该项总价（数字）
    }
  ],
  "confidence": 0.0-1.0 之间的置信度估计
}

CRITICAL RULES:
1. ALL amounts MUST be numbers (float), WITHOUT $ or commas
   ✓ Correct: 2499.99
   ✗ Wrong: "$2,499.99" or "2,499.99"

2. Date MUST be in YYYY-MM-DD format
   ✓ Correct: "2026-01-12"
   ✗ Wrong: "Jan 12, 2026" or "01/12/2026"

3. Tax rates MUST be decimals
   ✓ Correct: 0.05 (for 5%)
   ✗ Wrong: 5 or "5%"

4. If a field is not found:
   - Use null for strings
   - Use 0 for numbers
   - DO NOT guess or make up values

5. Canadian tax knowledge:
   - GST (federal): usually 5% in all provinces
   - PST: varies by province (BC: 7%, ON: 8%, QC: 9.975%, etc.)
   - HST: replaces GST+PST in some provinces (ON: 13%, NS: 15%, etc.)
   - If you see HST, set pst to 0 and put full HST in hst field

6. Extract ALL line items, even if there are many (10+)

7. DO NOT include ANY text before or after the JSON
   ✓ Correct: {"merchant_name": "Best Buy", ...}
   ✗ Wrong: Here is the extracted data: {...}

8. Confidence score guidelines:
   - 0.9-1.0: All key fields extracted, amounts match
   - 0.7-0.9: Most fields extracted, minor uncertainties
   - 0.5-0.7: Some fields missing or unclear
   - < 0.5: Poor quality image or unclear receipt

Return ONLY the JSON object now."""


# ============================================================================
# 工具函数
# ============================================================================

def get_image_base64(file_doc):
    """
    读取文件并转为 base64

    Args:
        file_doc: File DocType 对象

    Returns:
        str: base64 编码的图片
    """
    # 获取文件路径
    if file_doc.is_private:
        file_path = get_files_path(file_doc.file_name, is_private=1)
    else:
        file_path = get_files_path(file_doc.file_name)

    # 读取文件
    with open(file_path, "rb") as f:
        image_data = f.read()

    # 可选：压缩图片以节省成本
    image = Image.open(BytesIO(image_data))

    # 如果图片过大，调整大小
    max_size = (1920, 1920)  # 最大分辨率
    if image.size[0] > max_size[0] or image.size[1] > max_size[1]:
        image.thumbnail(max_size, Image.Resampling.LANCZOS)

        # 保存到内存
        buffer = BytesIO()
        image.save(buffer, format="JPEG", quality=85)
        image_data = buffer.getvalue()

    # 转为 base64
    return base64.b64encode(image_data).decode()


def extract_json_from_text(text):
    """
    从文本中提取 JSON（可能包含在 markdown 代码块中）

    Args:
        text: 可能包含 JSON 的文本

    Returns:
        dict: 解析后的 JSON 对象
    """
    # 情况 1: 纯 JSON
    if text.strip().startswith("{"):
        return json.loads(text.strip())

    # 情况 2: markdown 代码块 ```json ... ```
    if "```json" in text:
        json_text = text.split("```json")[1].split("```")[0].strip()
        return json.loads(json_text)

    # 情况 3: markdown 代码块 ``` ... ```
    if "```" in text:
        json_text = text.split("```")[1].split("```")[0].strip()
        return json.loads(json_text)

    # 情况 4: 尝试查找 JSON 对象
    import re
    match = re.search(r'\{[\s\S]*\}', text)
    if match:
        return json.loads(match.group(0))

    # 无法提取
    frappe.throw(f"无法从响应中提取 JSON:\n{text}")


def validate_and_clean(data):
    """
    验证和清理 AI 返回的数据

    Args:
        data: 原始 JSON 数据

    Returns:
        dict: 清理后的数据
    """
    # 1. 确保必填字段存在
    if not data.get("merchant_name"):
        frappe.log_error("缺少商家名称", "OCR Validation Warning")

    if not data.get("total"):
        frappe.log_error("缺少总金额", "OCR Validation Warning")

    # 2. 数据类型转换
    data["subtotal"] = flt(data.get("subtotal", 0))
    data["total"] = flt(data.get("total", 0))
    data["total_tax"] = flt(data.get("total_tax", 0))

    # 3. 税费结构检查
    if "gst" not in data:
        data["gst"] = {"amount": 0, "rate": 0}
    else:
        data["gst"]["amount"] = flt(data["gst"].get("amount", 0))
        data["gst"]["rate"] = flt(data["gst"].get("rate", 0))

    if "pst" not in data:
        data["pst"] = {"amount": 0, "rate": 0}
    else:
        data["pst"]["amount"] = flt(data["pst"].get("amount", 0))
        data["pst"]["rate"] = flt(data["pst"].get("rate", 0))

    if "hst" not in data:
        data["hst"] = {"amount": 0, "rate": 0}
    else:
        data["hst"]["amount"] = flt(data["hst"].get("amount", 0))
        data["hst"]["rate"] = flt(data["hst"].get("rate", 0))

    # 4. 日期验证和格式化
    if data.get("date"):
        try:
            data["date"] = str(getdate(data["date"]))
        except:
            frappe.log_error(f"日期格式错误: {data.get('date')}", "OCR Date Error")
            data["date"] = frappe.utils.today()
    else:
        data["date"] = frappe.utils.today()

    # 5. 商品明细验证
    if not data.get("items"):
        data["items"] = []

    for item in data["items"]:
        item["quantity"] = flt(item.get("quantity", 1))
        item["unit_price"] = flt(item.get("unit_price", 0))
        item["total"] = flt(item.get("total", 0))

    # 6. 置信度检查
    if not data.get("confidence"):
        data["confidence"] = calculate_confidence(data)
    else:
        data["confidence"] = flt(data["confidence"])

    # 7. 金额逻辑验证
    validate_amounts(data)

    return data


def calculate_confidence(data):
    """
    计算置信度分数（0-1）

    基于:
    1. 必填字段完整性
    2. 商品明细存在
    3. 税费信息完整性
    4. 金额逻辑一致性
    """
    score = 0.0

    # 必填字段（总分 0.4）
    if data.get("merchant_name"):
        score += 0.15
    if data.get("date"):
        score += 0.1
    if data.get("total") and data["total"] > 0:
        score += 0.15

    # 商品明细（0.2）
    if data.get("items") and len(data["items"]) > 0:
        score += 0.2

    # 税费信息（0.2）
    total_tax_from_fields = (
        data.get("gst", {}).get("amount", 0) +
        data.get("pst", {}).get("amount", 0) +
        data.get("hst", {}).get("amount", 0)
    )
    if total_tax_from_fields > 0:
        score += 0.2

    # 金额逻辑一致性（0.2）
    if data.get("subtotal") and data.get("total"):
        calculated_total = data["subtotal"] + data.get("total_tax", 0)
        diff_ratio = abs(calculated_total - data["total"]) / max(data["total"], 1)

        if diff_ratio < 0.01:  # 误差 < 1%
            score += 0.2
        elif diff_ratio < 0.05:  # 误差 < 5%
            score += 0.1

    return min(score, 1.0)


def validate_amounts(data):
    """
    验证金额逻辑一致性

    检查: subtotal + tax = total
    """
    if not data.get("subtotal") or not data.get("total"):
        return

    calculated_total = data["subtotal"] + data.get("total_tax", 0)
    actual_total = data["total"]

    diff = abs(calculated_total - actual_total)
    diff_ratio = diff / max(actual_total, 1)

    if diff_ratio > 0.05:  # 超过 5% 差异
        frappe.log_error(
            f"金额验证失败:\n"
            f"小计: {data['subtotal']}\n"
            f"税额: {data['total_tax']}\n"
            f"计算总额: {calculated_total}\n"
            f"实际总额: {actual_total}\n"
            f"差异: {diff} ({diff_ratio * 100:.2f}%)",
            "OCR Amount Validation"
        )

        # 降低置信度
        if "confidence" in data:
            data["confidence"] *= 0.7


# ============================================================================
# 性能统计（可选）
# ============================================================================

def log_recognition_stats(provider, file_name, processing_time, success=True):
    """
    记录识别统计（用于分析不同提供商的性能）

    Args:
        provider: AI 提供商名称
        file_name: 文件名
        processing_time: 处理时间（秒）
        success: 是否成功
    """
    # 可以保存到自定义 DocType "OCR Stats"
    # 或简单记录到日志
    frappe.logger().info(
        f"OCR Stats: {provider} | {file_name} | "
        f"{processing_time:.2f}s | {'Success' if success else 'Failed'}"
    )
