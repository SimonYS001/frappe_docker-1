#!/bin/bash
# 同步开发代码到生产环境脚本

set -e

echo "🔄 开始同步代码到生产环境..."

# 1. 提交开发环境的修改
echo "📝 提交代码..."
git add custom_apps/
git commit -m "Update custom apps: $(date '+%Y-%m-%d %H:%M:%S')" || echo "没有新的修改"

# 2. 推送到远程仓库（如果配置了）
# git push origin custom-dev

# 3. 复制自定义应用到生产环境容器
echo "📦 复制自定义应用到生产环境..."
docker cp custom_apps/. frappe_docker-backend-1:/home/frappe/frappe-bench/apps/

# 4. 在生产环境中安装/更新应用
echo "🔧 更新生产环境应用..."
docker exec frappe_docker-backend-1 bash -c "
    cd /home/frappe/frappe-bench
    # 如果是新应用，需要先安装
    # bench --site frontend install-app my_custom_app

    # 更新现有应用
    bench --site frontend migrate
    bench --site frontend clear-cache
    bench build --apps my_custom_app
"

# 5. 重启生产环境服务
echo "♻️  重启生产环境..."
docker restart frappe_docker-backend-1 frappe_docker-queue-short-1 frappe_docker-queue-long-1

echo "✅ 同步完成！"
echo "🌐 访问生产环境: http://localhost:8080"
