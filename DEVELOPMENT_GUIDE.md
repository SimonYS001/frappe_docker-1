# ERPNext 自定义开发指南

## 🎯 开发环境架构

```
[开发环境 :8081] ←→ 热重载、实时调试
       ↓
  (git commit)
       ↓
[生产环境 :8080] ←→ 外网访问
```

## 📦 环境说明

### 开发环境 (localhost:8081)
- 代码热重载
- 开发者模式启用
- 挂载本地 `custom_apps/` 目录
- 独立容器，不影响生产

### 生产环境 (localhost:8080)
- 已运行的稳定环境
- 外网可访问
- 通过同步脚本更新

## 🚀 快速开始

### 1. 构建自定义镜像

```bash
./build-image.sh
```

**预计耗时**：10-20 分钟（首次构建）

### 2. 启动开发环境

```bash
./dev-start.sh
```

### 3. 创建开发站点

```bash
# 进入开发容器
docker exec -it frappe-dev-backend bash

# 创建站点（仅首次需要）
bench new-site dev.frontend \
  --mariadb-root-password yangsu2911 \
  --admin-password admin \
  --no-mariadb-socket

# 如果需要安装 ERPNext
bench --site dev.frontend install-app erpnext
```

### 4. 创建自定义应用

```bash
# 在容器内执行
bench new-app my_custom_app

# 按提示输入信息：
# App Title: My Custom App
# App Description: 我的自定义应用
# App Publisher: Your Name
# App Email: your@email.com
# App License: MIT

# 安装到站点
bench --site dev.frontend install-app my_custom_app
```

## 🔥 热重载工作流

### Python 代码修改（自动重载）

1. 在 `custom_apps/my_custom_app/` 中修改 `.py` 文件
2. 保存文件
3. 后端自动重启（~2秒）
4. 刷新浏览器即可看到效果

### JavaScript/CSS 修改

```bash
# 方式1：手动构建
docker exec frappe-dev-backend bench build --app my_custom_app

# 方式2：启用 watch 模式（推荐）
docker exec -d frappe-dev-backend bench watch
```

### DocType 定义修改

1. 在 Web 界面修改 DocType
2. 导出 JSON：`bench export-fixtures`
3. 提交到 Git

## 📝 常见开发任务

### 创建新 DocType

```bash
# 方式1：Web 界面
# 访问: http://localhost:8081/app/doctype/new

# 方式2：代码创建
bench --site dev.frontend console
>>> bench.new_doc("DocType", {...})
```

### 添加自定义 API

创建文件 `custom_apps/my_custom_app/my_custom_app/api.py`:

```python
import frappe

@frappe.whitelist()
def my_api_endpoint(param1):
    """自定义 API"""
    return {
        "status": "success",
        "data": param1
    }
```

访问：`http://localhost:8081/api/method/my_custom_app.api.my_api_endpoint?param1=test`

### 创建自定义页面

```bash
bench --site dev.frontend make-page "My Custom Page"
```

### 添加钩子函数

编辑 `custom_apps/my_custom_app/my_custom_app/hooks.py`:

```python
doc_events = {
    "Sales Order": {
        "validate": "my_custom_app.api.validate_sales_order",
        "on_submit": "my_custom_app.api.on_sales_order_submit"
    }
}
```

## 🔄 同步到生产环境

### 方式1：手动同步（推荐）

```bash
./sync-to-production.sh
```

这个脚本会：
1. 提交代码到 Git
2. 复制代码到生产容器
3. 运行数据库迁移
4. 清除缓存
5. 重新构建前端资源
6. 重启服务

### 方式2：Git 推送 + 自动部署

```bash
# 提交代码
git add custom_apps/
git commit -m "Add: 新功能描述"
git push origin custom-dev

# 在生产服务器上拉取
git pull origin custom-dev
./sync-to-production.sh
```

## 📊 实用命令速查

### 容器管理

```bash
# 查看开发环境日志
docker logs -f frappe-dev-backend

# 重启开发环境
docker compose --env-file .env.dev -f compose.dev.yaml restart

# 停止开发环境
docker compose --env-file .env.dev -f compose.dev.yaml down

# 重建并启动
docker compose --env-file .env.dev -f compose.dev.yaml up -d --build
```

### Bench 命令

```bash
# 进入容器
docker exec -it frappe-dev-backend bash

# 常用 bench 命令
bench start                    # 启动服务（开发模式）
bench migrate                  # 数据库迁移
bench clear-cache              # 清除缓存
bench build                    # 构建前端资源
bench watch                    # 监听前端文件变化

# 站点管理
bench list-apps                # 列出所有应用
bench --site dev.frontend migrate       # 迁移指定站点
bench --site dev.frontend clear-cache   # 清除站点缓存
bench --site dev.frontend console       # 进入 Python console

# 数据库
bench --site dev.frontend mariadb       # 进入 MariaDB
bench --site dev.frontend backup        # 备份站点
bench --site dev.frontend restore /path/to/backup.sql.gz
```

### 调试技巧

```bash
# 查看错误日志
docker exec frappe-dev-backend tail -f /home/frappe/frappe-bench/logs/web.error.log

# 查看访问日志
docker exec frappe-dev-backend tail -f /home/frappe/frappe-bench/logs/web.log

# 进入 Python shell
docker exec -it frappe-dev-backend bench --site dev.frontend console

# 查看后台任务队列
docker exec -it frappe-dev-backend bench --site dev.frontend console
>>> frappe.get_all('RQ Job')
```

## 🐛 常见问题

### Q1: 修改代码后没有生效？

**Python 代码**：
- 检查容器日志：`docker logs frappe-dev-backend`
- 手动重启：`docker restart frappe-dev-backend`

**JavaScript/CSS**：
- 运行：`docker exec frappe-dev-backend bench build`
- 清除浏览器缓存（Ctrl+Shift+R）

### Q2: 数据库连接错误？

```bash
# 检查数据库容器
docker ps | grep mariadb

# 检查网络连接
docker exec frappe-dev-backend ping frappe_docker-db-1
```

### Q3: 如何重置开发环境？

```bash
# 停止并删除容器和数据
docker compose --env-file .env.dev -f compose.dev.yaml down -v

# 重新启动
./dev-start.sh

# 重新创建站点
docker exec -it frappe-dev-backend bash
bench new-site dev.frontend --mariadb-root-password yangsu2911
```

### Q4: 如何添加第三方 Python 包？

编辑 `custom_apps/my_custom_app/requirements.txt`:

```txt
requests==2.31.0
pandas==2.0.3
```

然后重新构建镜像：

```bash
./build-image.sh
```

## 📚 学习资源

- [Frappe Framework 文档](https://frappeframework.com/docs)
- [ERPNext 用户手册](https://docs.erpnext.com)
- [Frappe School 视频教程](https://frappe.school)
- [社区论坛](https://discuss.erpnext.com)

## 🎨 推荐 IDE 配置

### VS Code 扩展

- Python
- Pylance
- Docker
- GitLens

### settings.json

```json
{
  "python.linting.enabled": true,
  "python.linting.pylintEnabled": true,
  "python.formatting.provider": "black",
  "editor.formatOnSave": true
}
```

## 🔐 安全提示

1. **不要提交敏感信息**：密码、API key 等
2. **使用环境变量**：敏感配置放在 `.env` 文件
3. **定期备份数据**：生产环境数据定期备份
4. **代码审查**：上线前检查代码质量

## 📈 性能优化建议

1. **开发环境**：
   - 使用 `cached` volume 挂载选项
   - 限制日志输出大小

2. **生产环境**：
   - 启用 Redis 缓存
   - 配置 CDN 加速静态资源
   - 优化数据库查询

---

**祝开发顺利！** 🚀

有问题随时查看日志或访问社区论坛。
