# Copyright (c) 2026, frappe and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class OCRSettings(Document):
    """OCR Settings for Receipt Recognition"""

    def validate(self):
        """Validate API keys based on selected provider"""
        if self.provider == "OpenAI" and not self.openai_api_key:
            frappe.throw("OpenAI API Key is required when OpenAI is selected as provider")
        elif self.provider == "DeepSeek" and not self.deepseek_api_key:
            frappe.throw("DeepSeek API Key is required when DeepSeek is selected as provider")
        elif self.provider == "Claude" and not self.claude_api_key:
            frappe.throw("Claude API Key is required when Claude is selected as provider")
