#!/bin/bash
# 构建自定义镜像脚本

set -e

echo "🔨 开始构建自定义 ERPNext 镜像..."

# 生成 base64 编码
export APPS_JSON_BASE64=$(base64 -w 0 apps.json)

# 构建镜像
docker build \
  --build-arg=FRAPPE_PATH=https://github.com/frappe/frappe \
  --build-arg=FRAPPE_BRANCH=version-15 \
  --build-arg=APPS_JSON_BASE64=$APPS_JSON_BASE64 \
  --tag=my-custom-erpnext:15-dev \
  --file=images/layered/Containerfile .

echo "✅ 镜像构建完成！"
echo "📦 镜像名称: my-custom-erpnext:15-dev"
echo ""
echo "下一步: ./dev-start.sh 启动开发环境"
