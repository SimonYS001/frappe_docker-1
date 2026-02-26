/**
 * Purchase Invoice OCR Integration
 * Adds receipt upload and auto-fill functionality to Purchase Invoice
 */

frappe.ui.form.on('Purchase Invoice', {
    refresh: function(frm) {
        // Only show OCR button in draft state
        if (frm.doc.docstatus === 0) {
            frm.add_custom_button(__('Upload Receipt (OCR)'), function() {
                show_receipt_upload_dialog(frm);
            }, __('Actions'));
        }
    }
});

function show_receipt_upload_dialog(frm) {
    const dialog = new frappe.ui.Dialog({
        title: __('Upload Receipt for OCR'),
        fields: [
            {
                fieldtype: 'Attach Image',
                fieldname: 'receipt_image',
                label: __('Receipt Image'),
                reqd: 1,
                description: __('Upload receipt image (JPG, PNG) - Canadian receipts supported')
            },
            {
                fieldtype: 'Select',
                fieldname: 'provider',
                label: __('OCR Provider'),
                options: ['', 'OpenAI', 'DeepSeek', 'Claude'],
                description: __('Leave blank to use default from OCR Settings')
            },
            {
                fieldtype: 'HTML',
                fieldname: 'info',
                options: `
                    <div class="alert alert-info" style="margin-top: 10px;">
                        <b>Supported Receipt Types:</b>
                        <ul>
                            <li>Canadian receipts with GST/PST/HST</li>
                            <li>Clear, well-lit images work best</li>
                            <li>Recommended: DeepSeek (lowest cost, ~$0.0002/receipt)</li>
                        </ul>
                    </div>
                `
            }
        ],
        primary_action_label: __('Process Receipt'),
        primary_action: function(values) {
            if (!values.receipt_image) {
                frappe.msgprint(__('Please upload a receipt image'));
                return;
            }

            dialog.hide();
            process_receipt_ocr(frm, values.receipt_image, values.provider);
        }
    });

    dialog.show();
}

function process_receipt_ocr(frm, file_url, provider) {
    // Show processing indicator
    frappe.show_alert({
        message: __('Processing receipt with AI...'),
        indicator: 'blue'
    }, 5);

    // Extract file name from URL
    const file_name = file_url.split('/').pop();

    // Call backend OCR processor
    frappe.call({
        method: 'invoice_ocr.receipt_ocr.ocr_processor.process_receipt_file',
        args: {
            file_name: file_name,
            provider: provider || null
        },
        freeze: true,
        freeze_message: __('Recognizing receipt...'),
        callback: function(r) {
            if (r.message) {
                fill_invoice_from_ocr(frm, r.message, file_url);
            }
        },
        error: function(r) {
            frappe.msgprint({
                title: __('OCR Error'),
                message: r.message || __('Failed to process receipt'),
                indicator: 'red'
            });
        }
    });
}

function fill_invoice_from_ocr(frm, ocr_data, receipt_url) {
    // Show success message
    frappe.show_alert({
        message: __('Receipt recognized successfully! Confidence: {0}%', [
            (ocr_data.confidence * 100).toFixed(1)
        ]),
        indicator: 'green'
    }, 5);

    // Fill basic invoice information
    if (ocr_data.merchant_name) {
        // Try to find supplier by name
        frappe.db.get_value('Supplier', {
            'supplier_name': ocr_data.merchant_name
        }, 'name', (r) => {
            if (r && r.name) {
                frm.set_value('supplier', r.name);
            } else {
                // Supplier not found, show message
                frappe.msgprint({
                    title: __('Supplier Not Found'),
                    message: __('Supplier "{0}" not found. Please select manually or create new supplier.', [
                        ocr_data.merchant_name
                    ]),
                    indicator: 'orange'
                });
            }
        });
    }

    // Set posting date
    if (ocr_data.date) {
        frm.set_value('posting_date', ocr_data.date);
    }

    // Set bill number and date
    if (ocr_data.invoice_number) {
        frm.set_value('bill_no', ocr_data.invoice_number);
    }
    if (ocr_data.date) {
        frm.set_value('bill_date', ocr_data.date);
    }

    // Clear existing items
    frm.clear_table('items');

    // Add items from OCR
    if (ocr_data.items && ocr_data.items.length > 0) {
        ocr_data.items.forEach(item => {
            const row = frm.add_child('items');
            row.item_name = item.description || 'Unknown Item';
            row.description = item.description || '';
            row.qty = item.quantity || 1;
            row.rate = item.unit_price || item.total || 0;
            row.amount = item.total || 0;
        });
    } else {
        // If no items, add a single row with total
        const row = frm.add_child('items');
        row.item_name = ocr_data.merchant_name || 'Receipt Items';
        row.description = 'Items from ' + (ocr_data.merchant_name || 'receipt');
        row.qty = 1;
        row.rate = ocr_data.subtotal || ocr_data.total || 0;
        row.amount = ocr_data.subtotal || ocr_data.total || 0;
    }

    frm.refresh_field('items');

    // Attach receipt image to invoice
    attach_receipt_to_invoice(frm, receipt_url, ocr_data);

    // Show summary dialog
    show_ocr_summary(ocr_data);

    // Auto-save draft
    frm.save('Save');
}

function attach_receipt_to_invoice(frm, receipt_url, ocr_data) {
    // Add receipt to attachments
    frappe.call({
        method: 'frappe.client.set_value',
        args: {
            doctype: 'File',
            name: receipt_url.split('/').pop(),
            fieldname: {
                attached_to_doctype: 'Purchase Invoice',
                attached_to_name: frm.doc.name,
                attached_to_field: null
            }
        }
    });

    frappe.show_alert({
        message: __('Receipt attached to invoice'),
        indicator: 'green'
    });
}

function show_ocr_summary(data) {
    const html = `
        <div style="font-family: monospace; font-size: 12px;">
            <table class="table table-bordered">
                <tr><th>Merchant</th><td>${data.merchant_name || 'N/A'}</td></tr>
                <tr><th>Address</th><td>${data.merchant_address || 'N/A'}</td></tr>
                <tr><th>Date</th><td>${data.date || 'N/A'} ${data.time || ''}</td></tr>
                <tr><th>Invoice #</th><td>${data.invoice_number || 'N/A'}</td></tr>
                <tr><td colspan="2"><hr></td></tr>
                <tr><th>Subtotal</th><td>${format_currency(data.subtotal, data.currency)}</td></tr>
                ${format_tax_row('GST', data.gst, data.currency)}
                ${format_tax_row('PST', data.pst, data.currency)}
                ${format_tax_row('HST', data.hst, data.currency)}
                <tr><th>Total Tax</th><td>${format_currency(data.total_tax, data.currency)}</td></tr>
                <tr><th><b>TOTAL</b></th><td><b>${format_currency(data.total, data.currency)}</b></td></tr>
                <tr><td colspan="2"><hr></td></tr>
                <tr><th>Payment</th><td>${data.payment_method || 'N/A'}</td></tr>
                <tr><th>Items</th><td>${data.items ? data.items.length : 0}</td></tr>
                <tr><th>Confidence</th><td>${(data.confidence * 100).toFixed(1)}%</td></tr>
            </table>
        </div>
    `;

    frappe.msgprint({
        title: __('Receipt OCR Summary'),
        message: html,
        indicator: 'blue',
        wide: true
    });
}

function format_currency(amount, currency) {
    if (!amount || amount === 0) return '-';
    return `${currency || 'CAD'} ${amount.toFixed(2)}`;
}

function format_tax_row(label, tax_data, currency) {
    if (!tax_data || !tax_data.amount || tax_data.amount === 0) {
        return '';
    }
    const rate_pct = (tax_data.rate * 100).toFixed(1);
    return `<tr><th>${label} (${rate_pct}%)</th><td>${format_currency(tax_data.amount, currency)}</td></tr>`;
}
