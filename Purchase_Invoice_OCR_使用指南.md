# Purchase Invoice OCR - 使用指南

## ✅ 功能已集成到列表页

OCR 上传收据功能已经成功集成到 Purchase Invoice List View！

---

## 📍 功能入口

### 在 Purchase Invoice 列表页

访问：**https://erp.juloai.com/app/purchase-invoice**

你会看到：

```
┌────────────────────────────────────────────────────────┐
│ Purchase Invoice                                       │
│                                                        │
│ [+ New]  [Refresh]  [⚙ Settings]                     │
│                                                        │
│ Actions ▾                                             │
│   ├─ Purchase Receipt                                 │
│   ├─ Payment                                          │
│   └─ 📤 Upload Receipt (OCR)  ← 新增的 OCR 按钮！      │
│                                                        │
│ ┌────────────────────────────────────────────────┐   │
│ │ Filter by status, date, supplier...            │   │
│ └────────────────────────────────────────────────┘   │
│                                                        │
│ Purchase Invoices List                                 │
│ ┌──────────────────────────────────────────────────┐ │
│ │ ID         Supplier        Date       Amount    │ │
│ │ PI-00001   Best Buy       2026-01-12  $2,970   │ │
│ └──────────────────────────────────────────────────┘ │
└────────────────────────────────────────────────────────┘
```

---

## 🚀 使用步骤

### 1. 打开 Purchase Invoice 列表

访问：https://erp.juloai.com/app/purchase-invoice

### 2. 点击 "Actions" → "Upload Receipt (OCR)"

会弹出上传对话框：

```
┌───────────────────────────────────────────────────────┐
│ Upload Receipt for OCR Recognition            [×]    │
├───────────────────────────────────────────────────────┤
│                                                       │
│ 📋 功能说明：                                         │
│   • 上传加拿大收据图片（支持 GST/PST/HST）             │
│   • AI 自动识别商家、日期、金额、税额、明细            │
│   • 自动创建并填充 Purchase Invoice                  │
│   • 成本约 $0.0002/张（DeepSeek）                    │
│                                                       │
│ Receipt Image *                                       │
│ ┌─────────────────────────────────────────────────┐  │
│ │ [📷 Click or Drag & Drop to Upload]            │  │
│ │                                                 │  │
│ │ Supported: JPG, PNG                             │  │
│ └─────────────────────────────────────────────────┘  │
│                                                       │
│ OCR Provider                                          │
│ [DeepSeek (Recommended) ▾]                           │
│                                                       │
│ ☐ Auto Submit Invoice                                │
│   (Automatically submit invoice after creation)      │
│                                                       │
│                          [Cancel]  [🚀 Process Receipt]│
└───────────────────────────────────────────────────────┘
```

### 3. 上传收据图片

- 点击上传框或拖放图片
- 支持 JPG、PNG 格式
- 建议清晰、光线充足的收据照片

### 4. 选择 OCR Provider（可选）

- **DeepSeek (Recommended)** - 成本最低，约 $0.0002/张
- OpenAI - 更高准确率，但成本约 $0.005/张
- Claude - 最高准确率，成本约 $0.006/张

默认使用 DeepSeek。

### 5. 点击 "Process Receipt"

系统会：
1. 显示处理提示："Processing receipt with AI..."
2. 使用 Tesseract OCR 提取文本（约 1-2 秒）
3. 调用 DeepSeek AI 分析（约 2-3 秒）
4. 显示识别结果摘要

### 6. 查看识别结果摘要

```
┌───────────────────────────────────────────────────────┐
│ 📋 Receipt Recognition Summary                 [×]   │
├───────────────────────────────────────────────────────┤
│                                                       │
│ Merchant     │ BEST BUY CANADA                       │
│ Address      │ 123 Main St, Toronto, ON              │
│ Date         │ 2026-01-12 14:30                      │
│ Invoice #    │ 87654321                              │
│ ────────────────────────────────────────────────────  │
│ Subtotal     │ CAD 2628.98                           │
│ GST (5.0%)   │ CAD 131.45                            │
│ PST (8.0%)   │ CAD 210.32                            │
│ Total Tax    │ CAD 341.77                            │
│ TOTAL        │ CAD 2970.75                           │
│ ────────────────────────────────────────────────────  │
│ Payment      │ VISA **** 1234                        │
│ Items        │ 3                                     │
│ Confidence   │ ● 95.0%                               │
│                                                       │
│ ✅ Purchase Invoice Created: PI-00042                │
│ Redirecting to form in 2 seconds...                  │
└───────────────────────────────────────────────────────┘
```

### 7. 自动跳转到新创建的 Purchase Invoice

系统会自动跳转到已填充好的 Purchase Invoice 表单，包括：

- ✅ **Posting Date** - 收据日期
- ✅ **Bill No** - 发票号码
- ✅ **Bill Date** - 收据日期
- ✅ **Supplier** - 自动匹配（如果系统中存在）
- ✅ **Items** - 商品明细（描述、数量、单价、金额）
- ✅ **Remarks** - OCR 识别备注（包含置信度、税额等信息）
- ✅ **Attachments** - 自动附加收据图片

### 8. 检查并调整

- 检查自动填充的信息是否正确
- 如果供应商没有自动匹配，手动选择或创建
- 调整商品明细（如需要）
- 添加其他必填字段

### 9. 保存/提交

- 点击 **Save** 保存草稿
- 或点击 **Submit** 直接提交

---

## 💡 识别结果说明

### Remarks（备注）自动添加

系统会在 Purchase Invoice 的 Remarks 字段自动添加：

```
📋 **Created from OCR Receipt Recognition**
🤖 Provider: DeepSeek
🎯 Confidence: 95.0%
📅 Receipt Date: 2026-01-12
🏪 Merchant: BEST BUY CANADA
💰 GST: $131.45 (5.0%)
💰 PST: $210.32 (8.0%)
```

### 置信度说明

- **🟢 90%+** - 高置信度，信息准确率高
- **🟡 70-90%** - 中等置信度，建议仔细检查
- **🔴 <70%** - 低置信度，请手动核对所有信息

---

## 🛠️ 技术细节

### 工作流程

```
用户上传收据
    ↓
Frappe File Upload
    ↓
调用 purchase_invoice_ocr.process_receipt_and_create()
    ↓
1. Tesseract OCR 提取文本
    ↓
2. DeepSeek AI 分析结构化数据
    ↓
3. 创建 Purchase Invoice
    ↓
4. 填充字段（供应商、日期、明细等）
    ↓
5. 附加收据图片
    ↓
6. 返回结果并跳转
```

### API 使用

- **DeepSeek API Key**: `sk-e7fcd115caac40bab792fbd5dc54087b`（已硬编码）
- **Model**: `deepseek-chat`
- **Endpoint**: `https://api.deepseek.com/v1/chat/completions`

### 成本估算

每张收据约：
- Input tokens: ~800 (OCR 文本)
- Output tokens: ~300 (结构化 JSON)
- **总成本**: ~$0.0002

处理 1000 张收据仅需 ~$0.20！

---

## ❓ 常见问题

### Q1: 找不到 "Upload Receipt (OCR)" 按钮？

**A**: 请确保：
1. 你在 **Purchase Invoice List View**（列表页）
2. 访问的是 https://erp.juloai.com/app/purchase-invoice
3. 点击 **"Actions"** 下拉菜单
4. 清除浏览器缓存（Ctrl+Shift+R）

### Q2: 上传后提示 "OCR Error"？

**A**: 可能原因：
1. **Tesseract 未安装** - 运行安装脚本：
   ```bash
   docker exec -u root frappe-dev-backend apt-get install -y tesseract-ocr
   docker exec frappe-dev-backend pip3 install pytesseract
   ```

2. **DeepSeek API 问题** - 检查 API Key 是否有效

3. **图片格式问题** - 确保是 JPG 或 PNG 格式

### Q3: 供应商没有自动匹配？

**A**: 这是正常的。系统会：
1. 尝试根据 `merchant_name` 匹配 ERPNext 中的 Supplier
2. 如果找不到，会在 Comments 中添加提示
3. 你需要手动选择或创建新的 Supplier

**解决方案**:
- 在 ERPNext 中创建对应的 Supplier
- 确保 Supplier Name 与收据上的商家名称一致

### Q4: 识别准确率低怎么办？

**A**: 提高准确率的方法：
1. **使用高质量收据图片**
   - 清晰、光线充足
   - 平整、无折叠
   - 高分辨率

2. **尝试其他 OCR Provider**
   - OpenAI（准确率更高，但成本更高）
   - Claude（最高准确率）

3. **手动调整**
   - OCR 后手动检查并修正错误

### Q5: 能批量上传多张收据吗？

**A**: 当前版本不支持批量上传。需要逐张处理。

未来版本可能会增加批量上传功能。

---

## 🔐 安全说明

### API Key 安全

- DeepSeek API Key 目前硬编码在 `purchase_invoice_ocr.py` 中
- 仅 System Manager 可访问服务器文件
- 建议生产环境使用环境变量或 Frappe Settings

### 数据隐私

- 收据图片上传到 Frappe File 系统
- OCR 文本发送到 DeepSeek API（外部服务）
- 确保收据不包含敏感个人信息

---

## 📊 支持的收据格式

### ✅ 完全支持

- 🇨🇦 **Canadian Receipts**
  - GST (5% 联邦税)
  - PST (省税，各省不同)
  - HST (合并税)

- 🏪 **零售店收据**
  - Best Buy, Walmart, Costco, etc.

- 🍽️ **餐厅收据**
- ⛽ **加油站收据**
- 🛒 **超市收据**

### ⚠️ 部分支持

- 📝 **手写收据** - 识别率较低
- 🌐 **非英语收据** - 需要配置 Tesseract 语言包
- 📱 **模糊照片** - 建议重新拍照

---

## 🎯 最佳实践

### 拍摄收据照片

1. **光线充足** - 避免阴影和反光
2. **平整展开** - 无折叠、无褶皱
3. **正面拍摄** - 避免倾斜、扭曲
4. **清晰对焦** - 文字清晰可读
5. **适当距离** - 收据占据画面 80%

### 工作流建议

1. **定期处理** - 每天或每周批量上传收据
2. **立即检查** - OCR 后立即检查准确性
3. **备份原件** - 保留纸质收据作为备份
4. **分类整理** - 按供应商或日期组织

---

## 📞 技术支持

如有问题，请联系：
- **开发者**: su.simon.yang@gmail.com
- **文档**: 本文件
- **日志**: 查看 Frappe Error Log

---

## 🔄 版本历史

### v1.0.0 (2026-01-13)

- ✅ List View 集成
- ✅ DeepSeek AI 识别
- ✅ 自动创建 Purchase Invoice
- ✅ 自动填充字段
- ✅ 附件关联
- ✅ Canadian Receipt 支持

---

## 📝 开发者说明

### 文件位置

```
/home/frappe/frappe-bench/apps/erpnext/erpnext/accounts/doctype/purchase_invoice/
├── purchase_invoice_list.js          # List View UI (OCR 按钮)
└── purchase_invoice_ocr.py            # OCR 处理逻辑
```

### 修改 OCR 逻辑

编辑 `purchase_invoice_ocr.py` 中的：
- `recognize_with_deepseek()` - DeepSeek 调用逻辑
- `create_purchase_invoice_from_ocr()` - 创建发票逻辑
- `get_receipt_prompt()` - AI Prompt

### 添加新的 OCR Provider

在 `purchase_invoice_ocr.py` 中实现：
```python
def recognize_with_custom_provider(image_base64):
    # 你的实现
    pass
```

然后在 `recognize_receipt()` 中添加分支。

---

## ✨ 享受智能收据识别吧！

现在你可以：
1. 访问 https://erp.juloai.com/app/purchase-invoice
2. 点击 Actions → Upload Receipt (OCR)
3. 上传收据
4. 让 AI 为你工作！

**节省时间，提高效率！** 🚀
