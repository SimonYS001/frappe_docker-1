# OpenAI + DeepSeek Receipt OCR 集成指南

> **支持**: OpenAI GPT-4o, DeepSeek Vision, Claude 3.5（可切换）
>
> **更新**: 2026-01-12

---

## 目录

1. [快速开始](#1-快速开始)
2. [API 配置](#2-api-配置)
3. [成本对比](#3-成本对比)
4. [使用示例](#4-使用示例)
5. [故障排查](#5-故障排查)

---

## 1. 快速开始

### 1.1 安装依赖

```bash
# 进入 Frappe 容器
docker exec -it frappe-dev-backend bash

# 安装 Python 库
pip install openai pillow requests

# 可选：安装 anthropic（如果使用 Claude）
pip install anthropic
```

### 1.2 获取 API Keys

#### **Option A: OpenAI API Key**

1. 访问：https://platform.openai.com/api-keys
2. 登录/注册账号
3. 点击 "Create new secret key"
4. 复制 API Key（格式：`sk-...`）

**首次使用奖励**：
- 新用户：$5 免费额度
- 有效期：3 个月

#### **Option B: DeepSeek API Key**

1. 访问：https://platform.deepseek.com
2. 注册账号
3. 进入 "API Keys" 页面
4. 创建新的 API Key

**免费额度**：
- 新用户：500万 tokens 免费
- 相当于：约 1000-2000 张图片识别

---

## 2. API 配置

### 2.1 在 Frappe 中配置

#### **创建 OCR Settings DocType**

```bash
# 进入 bench 目录
cd /home/frappe/frappe-bench/apps/invoice_ocr

# 创建 DocType
bench --site frontend console
```

```python
# 在 console 中执行
frappe.get_doc({
    "doctype": "DocType",
    "module": "Invoice OCR",
    "name": "OCR Settings",
    "issingle": 1,  # 单例配置
    "fields": [
        # 通用配置
        {
            "fieldname": "default_provider",
            "fieldtype": "Select",
            "label": "默认 AI 提供商",
            "options": "openai\ndeepseek\nclaude",
            "default": "openai",
            "reqd": 1
        },
        {
            "fieldname": "fallback_provider",
            "fieldtype": "Select",
            "label": "备用提供商（失败时自动切换）",
            "options": "\nopenai\ndeepseek\nclaude",
            "description": "当主提供商失败时自动切换"
        },

        # OpenAI 配置
        {
            "fieldname": "section_openai",
            "fieldtype": "Section Break",
            "label": "OpenAI 配置"
        },
        {
            "fieldname": "openai_api_key",
            "fieldtype": "Password",
            "label": "OpenAI API Key",
            "description": "格式: sk-..."
        },
        {
            "fieldname": "openai_model",
            "fieldtype": "Select",
            "label": "OpenAI 模型",
            "options": "gpt-4o\ngpt-4-turbo\ngpt-4-vision-preview",
            "default": "gpt-4o",
            "description": "gpt-4o: 更快更便宜（推荐）"
        },
        {
            "fieldname": "openai_base_url",
            "fieldtype": "Data",
            "label": "OpenAI Base URL（可选）",
            "description": "自定义 API 端点，留空使用默认"
        },

        # DeepSeek 配置
        {
            "fieldname": "section_deepseek",
            "fieldtype": "Section Break",
            "label": "DeepSeek 配置"
        },
        {
            "fieldname": "deepseek_api_key",
            "fieldtype": "Password",
            "label": "DeepSeek API Key"
        },

        # Claude 配置
        {
            "fieldname": "section_claude",
            "fieldtype": "Section Break",
            "label": "Claude 配置（可选）"
        },
        {
            "fieldname": "claude_api_key",
            "fieldtype": "Password",
            "label": "Claude API Key"
        },

        # 高级配置
        {
            "fieldname": "section_advanced",
            "fieldtype": "Section Break",
            "label": "高级配置"
        },
        {
            "fieldname": "confidence_threshold",
            "fieldtype": "Percent",
            "label": "置信度阈值",
            "default": "0.7",
            "description": "低于此阈值将提示人工审核"
        },
        {
            "fieldname": "auto_fill_enabled",
            "fieldtype": "Check",
            "label": "启用自动填充",
            "default": "1"
        }
    ]
}).insert()
```

#### **配置 API Keys**

1. 访问：http://localhost:8081/app/ocr-settings
2. 填写 API Keys：
   - OpenAI API Key: `sk-...`
   - DeepSeek API Key: `sk-...`
3. 选择默认提供商：`openai` 或 `deepseek`
4. 选择备用提供商（可选）
5. 保存

---

## 3. 成本对比

### 3.1 OpenAI GPT-4o 定价

**最新模型：gpt-4o（2024年推出）**

| 项目 | 价格 |
|------|------|
| Input | $2.50 / 1M tokens |
| Output | $10.00 / 1M tokens |
| 图片（高分辨率） | ~255 tokens |

**每张收据成本计算**：
```
图片输入: 255 tokens × $2.50/1M = $0.0006
文本输出: ~500 tokens × $10/1M = $0.005
总计: ~$0.0056 ≈ $0.006/张
```

**月成本估算**：
| 月收据量 | OpenAI 成本 |
|---------|------------|
| 100 张 | $0.6 |
| 500 张 | $3 |
| 1000 张 | $6 |
| 5000 张 | $30 |

---

### 3.2 DeepSeek Vision 定价

**模型：deepseek-vl**

| 项目 | 价格 |
|------|------|
| Input | $0.14 / 1M tokens（便宜 18 倍！）|
| Output | $0.28 / 1M tokens（便宜 36 倍！）|

**每张收据成本计算**：
```
图片输入: 1000 tokens × $0.14/1M = $0.00014
文本输出: ~500 tokens × $0.28/1M = $0.00014
总计: ~$0.0003/张
```

**月成本估算**：
| 月收据量 | DeepSeek 成本 |
|---------|--------------|
| 100 张 | $0.03 |
| 500 张 | $0.15 |
| 1000 张 | $0.30 |
| 5000 张 | $1.50 |

**💰 DeepSeek 比 OpenAI 便宜 20 倍！**

---

### 3.3 Claude 3.5 Sonnet 定价（参考）

| 项目 | 价格 |
|------|------|
| Input | $3.00 / 1M tokens |
| Output | $15.00 / 1M tokens |

**每张成本**: ~$0.01

---

### 3.4 成本总结对比

| AI 提供商 | 每张成本 | 500 张/月 | 1000 张/月 | 准确率 | 推荐度 |
|-----------|---------|----------|-----------|--------|--------|
| **DeepSeek** 🏆 | $0.0003 | $0.15 | $0.30 | 85-90% | ⭐⭐⭐⭐⭐ |
| **OpenAI GPT-4o** | $0.006 | $3 | $6 | 90-95% | ⭐⭐⭐⭐ |
| Claude 3.5 | $0.01 | $5 | $10 | 90-95% | ⭐⭐⭐⭐ |
| Mindee | - | $49 | $49 | 95%+ | ⭐⭐⭐ |

**推荐策略**：
1. **首选 DeepSeek**：成本极低，适合大批量
2. **备用 OpenAI**：准确率稍高，用于疑难收据
3. **混合方案**：80% DeepSeek + 20% OpenAI

---

## 4. 使用示例

### 4.1 基础使用

```python
import frappe
from invoice_ocr.ocr_multi_provider import recognize_receipt

# 自动使用默认提供商
result = recognize_receipt(file_name="file-abc123")

# 打印结果
print(f"商家: {result['merchant_name']}")
print(f"日期: {result['date']}")
print(f"总额: ${result['total']}")
print(f"置信度: {result['confidence'] * 100}%")
```

### 4.2 指定提供商

```python
# 强制使用 OpenAI
result = recognize_receipt(file_name="file-abc123", provider="openai")

# 强制使用 DeepSeek
result = recognize_receipt(file_name="file-abc123", provider="deepseek")

# 强制使用 Claude
result = recognize_receipt(file_name="file-abc123", provider="claude")
```

### 4.3 自动切换（高可用）

```python
# 配置备用提供商后，自动切换
# 例如：default_provider = "deepseek", fallback_provider = "openai"

try:
    result = recognize_receipt(file_name="file-abc123")
    # DeepSeek 识别
except:
    # DeepSeek 失败，自动切换到 OpenAI
    pass
```

### 4.4 完整示例：Purchase Invoice 集成

```python
# invoice_ocr/api.py

@frappe.whitelist()
def ocr_and_fill_invoice(file_name, invoice_name):
    """
    OCR 识别并填充采购发票

    Args:
        file_name: File DocType 名称
        invoice_name: Purchase Invoice 名称
    """
    from invoice_ocr.ocr_multi_provider import recognize_receipt
    from invoice_ocr.matcher import fill_purchase_invoice

    # 1. 识别收据
    result = recognize_receipt(file_name)

    # 2. 自动填充发票
    fill_purchase_invoice(
        invoice_name=invoice_name,
        parsed_data=result,
        ocr_provider=result.get("provider")
    )

    return {
        "success": True,
        "confidence": result["confidence"],
        "provider": result.get("provider")
    }
```

### 4.5 前端调用（JavaScript）

```javascript
// purchase_invoice.js

frappe.ui.form.on('Purchase Invoice', {
    refresh: function(frm) {
        if (frm.doc.docstatus === 0) {
            frm.add_custom_button(__('智能识别收据'), function() {
                // 上传文件对话框
                new frappe.ui.FileUploader({
                    doctype: 'Purchase Invoice',
                    docname: frm.doc.name,
                    fieldname: 'receipt_image',
                    on_success: function(file_doc) {
                        // 调用 OCR API
                        frappe.call({
                            method: 'invoice_ocr.api.ocr_and_fill_invoice',
                            args: {
                                file_name: file_doc.name,
                                invoice_name: frm.doc.name
                            },
                            callback: function(r) {
                                if (r.message.success) {
                                    frappe.show_alert({
                                        message: __('识别成功！置信度: {0}%',
                                                   [r.message.confidence * 100]),
                                        indicator: 'green'
                                    });
                                    frm.reload_doc();
                                }
                            }
                        });
                    }
                });
            }, __('工具'));
        }
    }
});
```

---

## 5. 故障排查

### 5.1 OpenAI 常见问题

#### **问题 1: 认证失败**
```
openai.error.AuthenticationError: Incorrect API key provided
```

**解决**：
1. 检查 API Key 格式（应该以 `sk-` 开头）
2. 确保 API Key 已激活
3. 检查账户余额

#### **问题 2: 速率限制**
```
openai.error.RateLimitError: Rate limit reached
```

**解决**：
1. 升级 OpenAI 账户等级
2. 添加重试逻辑
3. 切换到 DeepSeek

#### **问题 3: 超时**
```
requests.exceptions.Timeout: Request timed out
```

**解决**：
```python
# 增加超时时间
response = openai.ChatCompletion.create(
    ...,
    timeout=120  # 2 分钟
)
```

---

### 5.2 DeepSeek 常见问题

#### **问题 1: API 端点连接失败**

**解决**：
1. 检查网络连接
2. 确认 API 地址：`https://api.deepseek.com/v1`
3. 检查防火墙设置

#### **问题 2: 免费额度用尽**

**解决**：
1. 充值账户
2. 切换到 OpenAI 或其他提供商

---

### 5.3 通用问题

#### **问题 1: JSON 解析失败**

**原因**：AI 返回的不是纯 JSON

**解决**：
- 代码已包含 `extract_json_from_text()` 函数
- 自动处理 markdown 代码块
- 如果仍失败，检查 AI 响应内容

#### **问题 2: 准确率低**

**优化措施**：
1. **图像预处理**：
   ```python
   # 调整对比度、去噪
   image = preprocess_image(image)
   ```

2. **优化 Prompt**：
   - 添加特定商家的示例
   - 强调关键字段

3. **多次识别取平均**：
   ```python
   results = []
   for _ in range(3):
       result = recognize_receipt(file_name)
       results.append(result)
   # 选择置信度最高的
   best = max(results, key=lambda x: x['confidence'])
   ```

4. **切换提供商**：
   - DeepSeek → OpenAI
   - OpenAI → Claude

---

## 6. 生产环境最佳实践

### 6.1 成本优化策略

**混合方案**：
```python
def smart_recognize(file_name):
    """智能选择提供商"""
    # 1. 先用 DeepSeek（便宜）
    result = recognize_receipt(file_name, provider="deepseek")

    # 2. 如果置信度低，用 OpenAI 重试
    if result['confidence'] < 0.7:
        result = recognize_receipt(file_name, provider="openai")

    return result
```

**预期成本**：
- 70% 收据用 DeepSeek：$0.0003/张
- 30% 收据用 OpenAI：$0.006/张
- **平均成本**：$0.002/张
- **500 张/月**：$1

---

### 6.2 性能优化

**1. 图片压缩**：
```python
# 降低分辨率节省成本
max_size = (1280, 1280)  # 而不是 1920x1920
```

**2. 缓存结果**：
```python
# 避免重复识别同一张收据
cache_key = f"ocr:{file_doc.content_hash}"
cached = frappe.cache().get_value(cache_key)
if cached:
    return cached
```

**3. 批量处理**：
```python
# 使用异步队列
for file_name in file_list:
    enqueue("invoice_ocr.ocr_multi_provider.recognize_receipt",
            queue="default", file_name=file_name)
```

---

### 6.3 监控和日志

**记录识别统计**：
```python
# 每次识别后记录
frappe.get_doc({
    "doctype": "OCR Log",
    "file": file_name,
    "provider": "openai",
    "processing_time": 3.2,
    "confidence": 0.92,
    "cost": 0.006,
    "success": True
}).insert()
```

**生成报表**：
```sql
-- 每月成本统计
SELECT
    provider,
    COUNT(*) as total_requests,
    AVG(confidence) as avg_confidence,
    SUM(cost) as total_cost
FROM `tabOCR Log`
WHERE creation >= '2026-01-01'
GROUP BY provider
```

---

## 7. 快速测试

### 7.1 测试脚本

```bash
# 进入 Frappe console
docker exec -it frappe-dev-backend bash
bench --site frontend console
```

```python
# 在 console 中执行
from invoice_ocr.ocr_multi_provider import recognize_receipt

# 上传一张测试收据，获取 File 名称
file_name = "file-xyz123"  # 替换为实际 File name

# 测试 DeepSeek
print("=== 测试 DeepSeek ===")
result_deepseek = recognize_receipt(file_name, provider="deepseek")
print(f"商家: {result_deepseek['merchant_name']}")
print(f"总额: ${result_deepseek['total']}")
print(f"置信度: {result_deepseek['confidence'] * 100:.1f}%")

# 测试 OpenAI
print("\n=== 测试 OpenAI ===")
result_openai = recognize_receipt(file_name, provider="openai")
print(f"商家: {result_openai['merchant_name']}")
print(f"总额: ${result_openai['total']}")
print(f"置信度: {result_openai['confidence'] * 100:.1f}%")

# 对比结果
print("\n=== 对比 ===")
print(f"DeepSeek 置信度: {result_deepseek['confidence']}")
print(f"OpenAI 置信度: {result_openai['confidence']}")
```

---

## 8. 总结

### 8.1 推荐配置

**默认提供商**: **DeepSeek** 🏆
- 成本低 20 倍
- 准确率 85-90%（足够用）
- 免费额度充足

**备用提供商**: **OpenAI GPT-4o**
- 准确率更高（90-95%）
- 处理疑难收据

**配置示例**：
```
Default Provider: deepseek
Fallback Provider: openai
Confidence Threshold: 0.7
```

### 8.2 预期效果

**成本**：
- 月均 $0.5-2（500 张收据）
- 比 Mindee 便宜 25-98 倍

**准确率**：
- DeepSeek: 85-90%
- OpenAI: 90-95%
- 配合人工审核：99%+

**时间节省**：
- 手动录入：5 分钟/张
- OCR 自动：30 秒/张
- **节省 90% 时间**

---

**立即开始使用！**

1. 获取 API Keys（10 分钟）
2. 配置 OCR Settings（5 分钟）
3. 测试识别（10 分钟）
4. 上线使用！🚀
