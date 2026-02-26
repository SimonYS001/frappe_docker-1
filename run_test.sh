#!/bin/bash
# 一键测试 DeepSeek Receipt OCR

echo "================================================"
echo "  DeepSeek Receipt OCR 快速测试"
echo "================================================"
echo ""

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "❌ 未找到 python3，请先安装 Python"
    exit 1
fi

# 安装依赖
echo "📦 检查依赖..."
pip3 install -q pillow requests 2>/dev/null || {
    echo "⚠️  安装依赖失败，尝试在容器中运行"
}

# 步骤 1: 创建测试收据
echo ""
echo "📝 步骤 1/2: 创建测试收据图片..."
python3 create_test_receipt.py

if [ ! -f "test_receipt.jpg" ]; then
    echo "❌ 测试收据创建失败"
    exit 1
fi

# 步骤 2: 调用 DeepSeek API 识别
echo ""
echo "🤖 步骤 2/2: DeepSeek AI 识别中..."
echo ""
python3 test_deepseek.py test_receipt.jpg

echo ""
echo "================================================"
echo "  测试完成！"
echo "================================================"
echo ""
echo "生成的文件:"
echo "  - test_receipt.jpg (测试收据图片)"
echo "  - deepseek_result.json (识别结果)"
echo ""
echo "下一步:"
echo "  1. 查看 deepseek_result.json 确认识别准确率"
echo "  2. 上传真实的加拿大收据测试"
echo "  3. 集成到 Frappe Purchase Invoice"
echo ""
