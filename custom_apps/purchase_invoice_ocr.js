/**
 * Purchase Invoice OCR - List View Integration
 * 在列表页添加上传收据按钮，自动创建 Purchase Invoice
 */

frappe.listview_settings["Purchase Invoice"] = Object.assign(
    frappe.listview_settings["Purchase Invoice"] || {},
    {
        onload: function(listview) {
            // 保留原有的按钮
            if (frappe.model.can_create("Purchase Receipt")) {
                listview.page.add_action_item(__("Purchase Receipt"), () => {
                    erpnext.bulk_transaction_processing.create(listview, "Purchase Invoice", "Purchase Receipt");
                });
            }

            if (frappe.model.can_create("Payment Entry")) {
                listview.page.add_action_item(__("Payment"), () => {
                    erpnext.bulk_transaction_processing.create(listview, "Purchase Invoice", "Payment Entry");
                });
            }

            // 添加 OCR 上传按钮（主按钮，更显眼）
            if (frappe.model.can_create("Purchase Invoice")) {
                listview.page.add_inner_button(__("📤 Upload Receipt (OCR)"), () => {
                    show_receipt_upload_dialog(listview);
                }, __("Actions"));
            }
        }
    }
);

function show_receipt_upload_dialog(listview) {
    const dialog = new frappe.ui.Dialog({
        title: __("Upload Receipt for OCR Recognition"),
        fields: [
            {
                fieldtype: "HTML",
                fieldname: "info_html",
                options: `
                    <div class="alert alert-info" style="margin-bottom: 15px;">
                        <b>📋 功能说明：</b>
                        <ul style="margin-bottom: 0;">
                            <li>上传加拿大收据（图片或 PDF 文件）</li>
                            <li>支持格式：JPG, PNG, PDF</li>
                            <li>AI 自动识别商家、日期、金额、税额、明细</li>
                            <li>自动创建并填充 Purchase Invoice</li>
                            <li>成本约 $0.0002/张（DeepSeek）</li>
                        </ul>
                    </div>
                `
            },
            {
                fieldtype: "HTML",
                fieldname: "file_upload_html",
                options: `
                    <div class="form-group">
                        <label class="control-label" style="padding-right: 0px;">
                            Receipt File <span class="text-danger">*</span>
                        </label>
                        <div class="control-input-wrapper">
                            <input type="file"
                                   id="receipt_file_input"
                                   accept=".jpg,.jpeg,.png,.pdf"
                                   class="form-control"
                                   style="padding: 6px 12px; height: auto;">
                        </div>
                        <p class="help-box small text-muted">Upload receipt file (JPG/PNG/PDF)</p>
                    </div>
                `
            },
            {
                fieldtype: "Section Break"
            },
            {
                fieldtype: "Select",
                fieldname: "ocr_provider",
                label: __("OCR Provider"),
                options: ["", "DeepSeek (Recommended)", "OpenAI", "Claude"],
                default: "DeepSeek (Recommended)",
                description: __("Leave blank to use default from settings")
            },
            {
                fieldtype: "HTML",
                fieldname: "draft_notice",
                options: `
                    <div class="alert alert-warning" style="margin-top: 15px;">
                        <b>⚠️ 重要提示：</b> 所有发票将以 <b>Draft（草稿）</b> 状态创建，
                        OCR 识别后您必须手动审核所有字段，确认无误后再提交。
                    </div>
                `
            }
        ],
        primary_action_label: __("🚀 Process Receipt"),
        primary_action: function(values) {
            const fileInput = document.getElementById('receipt_file_input');
            if (!fileInput || !fileInput.files || fileInput.files.length === 0) {
                frappe.msgprint(__("Please select a receipt file"));
                return;
            }

            const file = fileInput.files[0];

            // Validate file type
            const validExtensions = ['.jpg', '.jpeg', '.png', '.pdf'];
            const fileName = file.name.toLowerCase();
            const isValidType = validExtensions.some(ext => fileName.endsWith(ext));

            if (!isValidType) {
                frappe.msgprint(__("Please upload a valid file (JPG, PNG, or PDF)"));
                return;
            }

            dialog.hide();

            // Upload file first, then process
            upload_file_and_process(file, values, listview);
        },
        secondary_action_label: __("Cancel")
    });

    dialog.show();
}

function upload_file_and_process(file, values, listview) {
    // Show uploading message
    frappe.show_alert({
        message: __("Uploading file... Please wait"),
        indicator: "blue"
    }, 5);

    console.log("Starting file upload:", file.name);

    // Use Frappe's file uploader with correct API
    new frappe.ui.FileUploader({
        files: [file],
        folder: "Home",
        make_attachments_public: false,
        restrictions: {
            allowed_file_types: ['.jpg', '.jpeg', '.png', '.pdf'],
            max_file_size: 10485760 // 10MB
        },
        on_success(file_doc) {
            console.log("File uploaded successfully:", file_doc);

            frappe.show_alert({
                message: __("File uploaded! Starting OCR..."),
                indicator: "green"
            }, 2);

            // Process the receipt
            setTimeout(() => {
                console.log("Calling OCR processing...");
                values.receipt_image = file_doc.file_url;
                process_receipt_and_create_invoice(values, listview, file_doc.name, file_doc.file_url);
            }, 500);
        }
    });
}

function process_receipt_and_create_invoice(values, listview, file_name_param, file_url_param) {
    console.log("process_receipt_and_create_invoice called with:", {
        file_name_param,
        file_url_param,
        values
    });

    // 显示处理提示
    frappe.show_alert({
        message: __("Processing receipt with AI... Please wait"),
        indicator: "blue"
    }, 10);

    // Use parameters if provided, otherwise extract from values
    const file_url = file_url_param || values.receipt_image;
    const file_name = file_name_param || file_url.split("/").pop();

    console.log("Processing with file_url:", file_url, "file_name:", file_name);

    // 处理 provider 选择
    let provider = values.ocr_provider;
    if (provider === "DeepSeek (Recommended)") {
        provider = "DeepSeek";
    }

    console.log("Calling API with method: erpnext.accounts.doctype.purchase_invoice.purchase_invoice.process_receipt_and_create");

    // 调用 OCR 处理
    frappe.call({
        method: "erpnext.accounts.doctype.purchase_invoice.purchase_invoice.process_receipt_and_create",
        args: {
            file_name: file_name,
            file_url: file_url,
            provider: provider || null,
            auto_submit: 0  // 始终为 0，禁用自动提交
        },
        freeze: true,
        freeze_message: __("🤖 AI is recognizing receipt..."),
        callback: function(r) {
            if (r.message && r.message.success) {
                const result = r.message;

                // 显示成功消息
                frappe.show_alert({
                    message: __("Receipt recognized! Confidence: {0}%", [
                        (result.confidence * 100).toFixed(1)
                    ]),
                    indicator: "green"
                }, 5);

                // 显示识别结果摘要
                show_ocr_result_summary(result);

                // 跳转到新创建的 Purchase Invoice
                setTimeout(() => {
                    frappe.set_route("Form", "Purchase Invoice", result.invoice_name);
                }, 2000);

                // 刷新列表
                listview.refresh();
            }
        },
        error: function(r) {
            frappe.msgprint({
                title: __("OCR Error"),
                message: r.message || __("Failed to process receipt. Please check OCR Settings."),
                indicator: "red"
            });
        }
    });
}

function show_ocr_result_summary(result) {
    const data = result.ocr_data;

    const html = `
        <div style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;">
            <div class="alert alert-warning" style="margin-bottom: 15px;">
                <strong>⚠️ Please Review and Edit</strong><br>
                OCR recognition may not be 100% accurate. Please verify all fields before submitting the invoice.
            </div>
            <table class="table table-bordered" style="font-size: 13px;">
                <tr><th width="40%">Merchant</th><td>${data.merchant_name || "N/A"}</td></tr>
                <tr><th>Address</th><td>${data.merchant_address || "N/A"}</td></tr>
                <tr><th>Date</th><td>${data.date || "N/A"} ${data.time || ""}</td></tr>
                <tr><th>Invoice #</th><td>${data.invoice_number || "N/A"}</td></tr>
                <tr><td colspan="2"><hr style="margin: 5px 0;"></td></tr>
                <tr><th>Subtotal</th><td>${format_currency(data.subtotal, data.currency)}</td></tr>
                ${format_tax_row("GST", data.gst, data.currency)}
                ${format_tax_row("PST", data.pst, data.currency)}
                ${format_tax_row("HST", data.hst, data.currency)}
                <tr><th>Total Tax</th><td>${format_currency(data.total_tax, data.currency)}</td></tr>
                <tr style="background-color: #f8f9fa;"><th><b>TOTAL</b></th><td><b>${format_currency(data.total, data.currency)}</b></td></tr>
                <tr><td colspan="2"><hr style="margin: 5px 0;"></td></tr>
                <tr><th>Payment</th><td>${data.payment_method || "N/A"}</td></tr>
                <tr><th>Items</th><td>${data.items ? data.items.length : 0}</td></tr>
                <tr><th>Confidence</th><td>
                    <span class="indicator ${get_confidence_color(data.confidence)}">
                        ${(data.confidence * 100).toFixed(1)}%
                    </span>
                </td></tr>
            </table>
            <div class="alert alert-success" style="margin-top: 10px;">
                <b>✅ Purchase Invoice Created:</b> ${result.invoice_name}<br>
                <b>📝 Status:</b> Draft (All fields are editable)<br>
                Redirecting to form in 2 seconds for review and editing...
            </div>
        </div>
    `;

    frappe.msgprint({
        title: __("📋 Receipt Recognition Summary"),
        message: html,
        indicator: "green",
        wide: true
    });
}

function format_currency(amount, currency) {
    if (!amount || amount === 0) return "-";
    return `${currency || "CAD"} ${parseFloat(amount).toFixed(2)}`;
}

function format_tax_row(label, tax_data, currency) {
    if (!tax_data || !tax_data.amount || tax_data.amount === 0) {
        return "";
    }
    const rate_pct = (tax_data.rate * 100).toFixed(1);
    return `<tr><th>${label} (${rate_pct}%)</th><td>${format_currency(tax_data.amount, currency)}</td></tr>`;
}

function get_confidence_color(confidence) {
    if (confidence >= 0.9) return "green";
    if (confidence >= 0.7) return "orange";
    return "red";
}
