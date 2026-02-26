#!/bin/bash
# OCR Setup Script for Frappe Docker
# 一键配置 Purchase Invoice OCR 功能

echo "================================================"
echo "  Purchase Invoice OCR Setup"
echo "================================================"
echo ""

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Step 1: Install Tesseract OCR
echo -e "${BLUE}步骤 1/4: 安装 Tesseract OCR...${NC}"
docker exec -u root frappe-dev-backend apt-get update -qq
docker exec -u root frappe-dev-backend apt-get install -y tesseract-ocr tesseract-ocr-eng > /dev/null 2>&1

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Tesseract OCR 安装成功${NC}"
else
    echo -e "${YELLOW}⚠ Tesseract OCR 可能已安装${NC}"
fi

# Step 2: Install Python dependencies
echo ""
echo -e "${BLUE}步骤 2/4: 安装 Python 依赖...${NC}"
docker exec frappe-dev-backend pip3 install -q pytesseract pillow requests

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Python 依赖安装成功${NC}"
else
    echo -e "${YELLOW}⚠ Python 依赖可能已安装${NC}"
fi

# Step 3: Rebuild assets
echo ""
echo -e "${BLUE}步骤 3/4: 构建前端资源...${NC}"
docker exec frappe-dev-backend bench build --app invoice_ocr > /dev/null 2>&1

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ 前端资源构建成功${NC}"
else
    echo -e "${YELLOW}⚠ 前端资源构建可能有问题${NC}"
fi

# Step 4: Clear cache
echo ""
echo -e "${BLUE}步骤 4/4: 清除缓存...${NC}"
docker exec frappe-dev-backend bench --site frontend clear-cache > /dev/null 2>&1

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ 缓存已清除${NC}"
else
    echo -e "${YELLOW}⚠ 缓存清除可能有问题${NC}"
fi

echo ""
echo "================================================"
echo -e "${GREEN}  OCR 设置完成！${NC}"
echo "================================================"
echo ""
echo "下一步:"
echo "  1. 访问 ERPNext: http://localhost:8080"
echo "  2. 搜索 'OCR Settings'"
echo "  3. 配置 DeepSeek API Key:"
echo "     sk-e7fcd115caac40bab792fbd5dc54087b"
echo "  4. 勾选 'Enable Tesseract OCR Preprocessing'"
echo "  5. 保存设置"
echo ""
echo "使用方法:"
echo "  1. 创建 Purchase Invoice"
echo "  2. 点击 'Actions' -> 'Upload Receipt (OCR)'"
echo "  3. 上传收据图片"
echo "  4. 系统自动识别并填充"
echo ""
echo "详细文档: Receipt_OCR_集成完成指南.md"
echo ""
