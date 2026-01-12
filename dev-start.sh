#!/bin/bash
# 启动开发环境脚本

set -e

echo "🚀 启动 Frappe 开发环境..."

# 检查镜像是否存在
if ! docker images | grep -q "my-custom-erpnext.*15-dev"; then
    echo "❌ 自定义镜像不存在，请先运行: ./build-image.sh"
    exit 1
fi

# 启动开发容器
docker compose --env-file .env.dev -f compose.dev.yaml up -d

echo "✅ 开发环境已启动！"
echo ""
echo "📍 访问地址："
echo "   - 开发环境: http://localhost:8081"
echo "   - 生产环境: http://localhost:8080"
echo ""
echo "🔧 常用命令："
echo "   查看日志: docker logs -f frappe-dev-backend"
echo "   进入容器: docker exec -it frappe-dev-backend bash"
echo "   重启服务: docker compose --env-file .env.dev -f compose.dev.yaml restart"
echo "   停止服务: docker compose --env-file .env.dev -f compose.dev.yaml down"
echo ""
echo "📝 下一步："
echo "   1. 进入容器: docker exec -it frappe-dev-backend bash"
echo "   2. 创建站点: bench new-site dev.frontend --mariadb-root-password yangsu2911 --admin-password admin"
echo "   3. 创建应用: bench new-app my_custom_app"
echo "   4. 安装应用: bench --site dev.frontend install-app my_custom_app"
