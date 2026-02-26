# Frappe Docker 项目完整技术文档

> **版本**: v15.94.1
> **作者**: Simon Yang
> **最后更新**: 2026-01-12
> **项目地址**: `/home/simon/Repo/frappe_docker`

---

## 目录

1. [项目概述](#1-项目概述)
2. [快速开始](#2-快速开始)
3. [项目架构](#3-项目架构)
4. [Docker 服务详解](#4-docker-服务详解)
5. [Frappe 框架核心](#5-frappe-框架核心)
6. [ERPNext 业务模块](#6-erpnext-业务模块)
7. [自定义开发指南](#7-自定义开发指南)
8. [数据库与存储](#8-数据库与存储)
9. [API 开发](#9-api-开发)
10. [部署运维](#10-部署运维)
11. [常见问题](#11-常见问题)
12. [资源索引](#12-资源索引)

---

## 1. 项目概述

### 1.1 什么是 Frappe Docker？

Frappe Docker 是一个**完整的容器化 ERP 系统部署方案**，将 Frappe 框架和 ERPNext 应用打包成 Docker 容器，提供：

- ✅ **开箱即用**的企业级 ERP 系统
- ✅ **容器化部署**，一键启动所有服务
- ✅ **开发生产分离**，支持多环境配置
- ✅ **高度可扩展**，支持自定义应用开发
- ✅ **多租户架构**，一套系统服务多个站点

### 1.2 核心组件

```
┌─────────────────────────────────────────────────┐
│              Frappe Docker 技术栈                │
├─────────────────────────────────────────────────┤
│  前端层  │ Nginx + Vue.js 3 + Frappe Desk UI    │
├─────────────────────────────────────────────────┤
│  应用层  │ Python 3.11 + Gunicorn + Frappe      │
├─────────────────────────────────────────────────┤
│  业务层  │ ERPNext (20+ 业务模块)                │
├─────────────────────────────────────────────────┤
│  数据层  │ MariaDB 11.8 + Redis 6.2             │
├─────────────────────────────────────────────────┤
│  容器层  │ Docker + Docker Compose              │
└─────────────────────────────────────────────────┘
```

### 1.3 项目目录结构

```
frappe_docker/
├── 📦 compose.yaml              # 生产环境配置
├── 📦 compose.dev.yaml          # 开发环境配置
├── 📦 pwd.yml                   # 快速演示配置
├── 📄 apps.json                 # 应用安装列表
├── 📄 .env.dev                  # 开发环境变量
├── 📄 example.env               # 环境变量模板
├── 📜 build-image.sh            # 镜像构建脚本
├── 📜 dev-start.sh              # 开发启动脚本
├── 📜 sync-to-production.sh     # 生产同步脚本
│
├── 📁 images/                   # Docker 镜像定义
│   ├── bench/                   # 基础开发镜像
│   ├── custom/                  # 自定义镜像
│   ├── layered/                 # 分层构建镜像
│   └── production/              # 生产环境镜像
│
├── 📁 overrides/                # 场景化配置扩展
│   ├── compose.mariadb.yaml    # MariaDB 数据库
│   ├── compose.redis.yaml      # Redis 缓存
│   ├── compose.traefik.yaml    # Traefik 代理
│   └── compose.https.yaml      # HTTPS/SSL
│
├── 📁 resources/                # 运行时资源
│   ├── nginx-template.conf     # Nginx 配置模板
│   └── nginx-entrypoint.sh     # Nginx 入口脚本
│
├── 📁 docs/                     # 完整官方文档
├── 📁 custom_apps/              # 自定义应用目录
├── 📁 source_code/              # Frappe + ERPNext 源码
│   ├── frappe/                  # Frappe 框架源码
│   └── erpnext/                 # ERPNext 应用源码
└── 📁 tests/                    # 测试套件
```

---

## 2. 快速开始

### 2.1 环境准备

**系统要求**：
- Docker 20.10+
- Docker Compose 2.0+
- 最低 4GB RAM
- 推荐 8GB+ RAM（生产环境）

**检查环境**：
```bash
docker --version
docker compose version
```

### 2.2 启动开发环境

```bash
# 1. 进入项目目录
cd /home/simon/Repo/frappe_docker

# 2. 启动开发环境
docker compose --env-file .env.dev -f compose.dev.yaml up -d

# 3. 查看日志
docker compose -f compose.dev.yaml logs -f

# 4. 等待所有服务就绪（约 2-3 分钟）
docker compose -f compose.dev.yaml ps
```

**访问系统**：
- 开发环境：http://localhost:8081
- 默认账号：`Administrator`
- 默认密码：`admin`

### 2.3 启动生产环境

```bash
# 1. 配置环境变量
cp example.env .env
vim .env  # 修改数据库密码等

# 2. 启动完整服务栈
docker compose \
  -f compose.yaml \
  -f overrides/compose.mariadb.yaml \
  -f overrides/compose.redis.yaml \
  up -d

# 3. 创建站点
docker compose exec backend bash
bench new-site mysite.com \
  --mariadb-root-password yourpassword \
  --admin-password admin \
  --install-app erpnext
```

**访问系统**：
- 生产环境：http://localhost:8080

---

## 3. 项目架构

### 3.1 服务架构图

```
                    ┌──────────────┐
                    │   用户浏览器   │
                    └───────┬──────┘
                            │
                    ┌───────▼────────┐
                    │   Nginx:8080   │
                    │   (frontend)   │
                    └───┬────────┬───┘
                        │        │
          ┌─────────────┘        └────────────┐
          │                                   │
    ┌─────▼──────┐                    ┌──────▼────────┐
    │  Gunicorn  │                    │  Socket.IO    │
    │  :8000     │                    │  :9000        │
    │ (backend)  │                    │ (websocket)   │
    └─────┬──────┘                    └───────────────┘
          │
    ┌─────▼─────────────────────────┐
    │     configurator (初始化)      │
    └─────┬─────────────────────────┘
          │
    ┌─────▼──────┬──────────────────┐
    │            │                  │
┌───▼────┐  ┌────▼────┐      ┌─────▼──────┐
│MariaDB │  │ Redis   │      │   Worker   │
│  :3306 │  │ :6379   │      │ Queues     │
└────────┘  └─────────┘      └────────────┘
                              ├ queue-short
                              ├ queue-long
                              └ scheduler
```

### 3.2 核心服务说明

| 服务名 | 端口 | 作用 | 技术栈 |
|--------|------|------|--------|
| **frontend** | 8080/8081 | 反向代理 + 静态资源 | Nginx 1.27 |
| **backend** | 8000 | 应用服务器 | Gunicorn + Python 3.11 |
| **websocket** | 9000 | 实时通信 | Socket.IO + Node.js |
| **queue-short** | - | 快速任务队列 | RQ (Redis Queue) |
| **queue-long** | - |长时间任务队列 | RQ (Redis Queue) |
| **scheduler** | - | 定时任务调度 | Bench Scheduler |
| **db** | 3306 | 数据库 | MariaDB 11.8 |
| **redis-cache** | 6379 | 缓存 | Redis 6.2 |
| **redis-queue** | 6379 | 队列存储 | Redis 6.2 |

### 3.3 数据流转

**HTTP 请求流程**：
```
1. 浏览器 → Nginx (frontend:8080)
2. Nginx 判断请求类型：
   ├─ /assets/* → 直接返回静态文件
   ├─ /socket.io/* → 转发到 websocket:9000
   └─ 其他 API/页面 → 转发到 backend:8000
3. Backend 处理：
   ├─ 认证验证
   ├─ 权限检查
   ├─ 业务逻辑
   └─ 数据库操作
4. 返回响应（JSON/HTML/PDF）
```

**异步任务流程**：
```
1. 业务代码：frappe.enqueue(method, queue='short')
2. 任务写入 Redis Queue
3. Worker 进程监听队列
4. 执行任务方法
5. 结果回调/通知
```

---

## 4. Docker 服务详解

### 4.1 Frontend (Nginx)

**配置文件**：`resources/nginx-template.conf`

**核心功能**：
1. **静态资源服务**：直接提供 `/assets` 下的 JS/CSS/图片
2. **反向代理**：转发动态请求到 backend
3. **WebSocket 代理**：支持实时通信
4. **Gzip 压缩**：减少传输大小
5. **安全头**：X-Frame-Options, X-Content-Type-Options

**关键配置**：
```nginx
# 静态资源缓存
location /assets {
    expires 1y;
    add_header Cache-Control "public, immutable";
}

# 文件上传限制
client_max_body_size 100m;

# 超时配置
proxy_read_timeout 300s;
proxy_connect_timeout 300s;
```

**在哪里修改**：
- 模板文件：`/home/simon/Repo/frappe_docker/resources/nginx-template.conf`
- 生效方式：重启 frontend 服务

### 4.2 Backend (Gunicorn)

**启动命令**：
```bash
gunicorn \
  --chdir=/home/frappe/frappe-bench/sites \
  --bind=0.0.0.0:8000 \
  --threads=4 \
  --workers=2 \
  --worker-class=gthread \
  --timeout=120 \
  frappe.app:application
```

**参数说明**：
- `--workers=2`：工作进程数（建议：CPU 核心数 × 2 + 1）
- `--threads=4`：每进程线程数
- `--timeout=120`：请求超时时间（秒）
- `--worker-class=gthread`：多线程模式

**性能调优**：
```bash
# 高并发场景（8 核 CPU）
--workers=17 --threads=2

# 内存受限场景（4GB RAM）
--workers=4 --threads=4

# 长时间请求场景
--timeout=600
```

**在哪里修改**：
- Dockerfile：`/home/simon/Repo/frappe_docker/images/production/Containerfile`
- 重新构建镜像后生效

### 4.3 WebSocket (Socket.IO)

**入口文件**：`/home/frappe/frappe-bench/apps/frappe/socketio.js`

**主要功能**：
1. **实时通知**：新消息、任务分配、系统提醒
2. **文档协作**：多用户同时编辑检测
3. **进度推送**：长任务执行进度实时更新
4. **在线状态**：用户在线状态同步

**服务端推送示例**：
```python
# Python 后端推送
frappe.publish_realtime(
    event='notification',
    message={'title': '新订单', 'count': 5},
    user='user@example.com'
)
```

**客户端监听示例**：
```javascript
// 前端 JavaScript 监听
frappe.realtime.on('notification', function(data) {
    console.log('收到通知:', data);
    show_notification(data.title, data.count);
});
```

### 4.4 队列系统

**队列分类**：

| 队列名 | 用途 | 超时时间 | 典型任务 |
|--------|------|----------|----------|
| **short** | 快速任务 | 300s (5分钟) | 发送邮件、更新缓存、生成 PDF |
| **default** | 普通任务 | 300s (5分钟) | 数据计算、小批量导入 |
| **long** | 长任务 | 1500s (25分钟) | 大批量导入、复杂报表、系统备份 |

**入队示例**：
```python
# 快速任务
frappe.enqueue(
    method='app.email.send_welcome_email',
    queue='short',
    timeout=60,
    user_email='user@example.com'
)

# 长任务
frappe.enqueue(
    method='app.import_data',
    queue='long',
    timeout=3600,
    file_path='/tmp/data.csv',
    on_success='app.import_data.on_success',
    on_failure='app.import_data.on_failure'
)
```

**查看队列状态**：
```bash
# 进入容器
docker exec -it frappe-dev-backend bash

# 查看队列任务
bench doctor

# 清空失败任务
bench purge-jobs --queue default
```

### 4.5 调度器 (Scheduler)

**定时任务配置**：

在应用的 `hooks.py` 中配置：
```python
scheduler_events = {
    # 全部事件（每次调度都运行）
    "all": [
        "app.tasks.log_system_status"
    ],

    # 每小时
    "hourly": [
        "app.tasks.sync_external_data"
    ],

    # 每天（午夜）
    "daily": [
        "erpnext.stock.repost_item_valuation.repost_entries",
        "app.tasks.send_daily_report"
    ],

    # 每周（周日）
    "weekly": [
        "app.tasks.cleanup_old_logs"
    ],

    # 每月（1号）
    "monthly": [
        "app.tasks.generate_monthly_invoice"
    ],

    # Cron 表达式（更灵活）
    "cron": {
        # 每 15 分钟
        "*/15 * * * *": [
            "app.tasks.check_inventory_levels"
        ],
        # 每天早上 9 点
        "0 9 * * *": [
            "app.tasks.send_morning_report"
        ],
        # 每周一早上 8 点
        "0 8 * * 1": [
            "app.tasks.weekly_meeting_reminder"
        ]
    }
}
```

**手动触发任务**：
```bash
# 运行所有待处理的任务
bench execute frappe.utils.scheduler.enqueue_events

# 运行特定任务
bench execute app.tasks.send_daily_report
```

---

## 5. Frappe 框架核心

### 5.1 框架概览

**Frappe** 是一个全栈 Web 应用框架，提供：
- 🎯 **元数据驱动**：通过 DocType 定义数据模型和 UI
- 🔐 **完整权限系统**：基于角色的多维度权限控制
- 🌐 **RESTful API**：自动生成 CRUD API
- 📊 **报表引擎**：查询构建器 + 可视化
- 🔄 **工作流**：可配置的业务流程
- 📧 **邮件系统**：发送、接收、模板
- 🌍 **多语言**：国际化和本地化
- 📱 **响应式 UI**：桌面 + 移动端

**版本信息**：
```python
# /home/simon/Repo/frappe_docker/source_code/frappe/frappe/__init__.py
__version__ = "15.95.0"
__title__ = "Frappe Framework"
```

### 5.2 DocType 系统（核心概念）

**什么是 DocType？**

DocType = **数据库表** + **ORM 模型** + **UI 表单** + **权限规则** 的集合

**示例：客户 (Customer) DocType**

**JSON 定义**（`erpnext/crm/doctype/customer/customer.json`）：
```json
{
  "doctype": "DocType",
  "name": "Customer",
  "module": "CRM",
  "naming_rule": "By fieldname",
  "autoname": "field:customer_name",
  "is_tree": 0,
  "is_submittable": 0,
  "fields": [
    {
      "fieldname": "customer_name",
      "fieldtype": "Data",
      "label": "客户名称",
      "reqd": 1,
      "bold": 1
    },
    {
      "fieldname": "customer_type",
      "fieldtype": "Select",
      "label": "客户类型",
      "options": "Company\nIndividual",
      "default": "Company"
    },
    {
      "fieldname": "customer_group",
      "fieldtype": "Link",
      "options": "Customer Group",
      "label": "客户分组"
    },
    {
      "fieldname": "territory",
      "fieldtype": "Link",
      "options": "Territory",
      "label": "地区"
    }
  ],
  "permissions": [
    {
      "role": "Sales User",
      "read": 1,
      "write": 1,
      "create": 1
    }
  ]
}
```

**Python 控制器**（`customer.py`）：
```python
import frappe
from frappe.model.document import Document

class Customer(Document):
    def validate(self):
        """保存前验证（每次保存都执行）"""
        # 验证客户名称唯一性
        if frappe.db.exists("Customer", self.customer_name):
            frappe.throw("客户名称已存在")

        # 自动设置默认值
        if not self.customer_group:
            self.customer_group = "Commercial"

    def before_save(self):
        """保存前触发"""
        # 生成客户代码
        self.customer_code = self.name.upper()

    def after_insert(self):
        """插入后触发"""
        # 创建欢迎邮件
        send_welcome_email(self.email_id)

    def on_update(self):
        """更新后触发"""
        # 同步到 CRM 系统
        sync_to_crm(self)

    def on_trash(self):
        """删除前触发"""
        # 检查是否有关联订单
        if frappe.db.exists("Sales Order", {"customer": self.name}):
            frappe.throw("无法删除：存在关联的销售订单")
```

**字段类型 (FieldType)**：

| 类型 | 说明 | 示例 |
|------|------|------|
| **Data** | 短文本（<140字符） | 姓名、代码 |
| **Text** | 长文本 | 描述、备注 |
| **Select** | 下拉选择 | 状态、类别 |
| **Link** | 外键关联 | 客户、物料 |
| **Table** | 子表（一对多） | 订单明细 |
| **Int** | 整数 | 数量 |
| **Float** | 浮点数 | 金额、重量 |
| **Currency** | 货币 | 价格 |
| **Date** | 日期 | 2026-01-12 |
| **Datetime** | 日期时间 | 2026-01-12 14:30:00 |
| **Check** | 复选框 | 是否启用 |
| **Attach** | 文件附件 | 文档、图片 |
| **Attach Image** | 图片 | 产品图片 |
| **Dynamic Link** | 动态外键 | 灵活引用 |

### 5.3 Document API

**创建文档**：
```python
# 方式1：字典方式
doc = frappe.get_doc({
    "doctype": "Customer",
    "customer_name": "张三公司",
    "customer_type": "Company",
    "customer_group": "Commercial"
})
doc.insert()
frappe.db.commit()

# 方式2：属性方式
doc = frappe.new_doc("Customer")
doc.customer_name = "李四公司"
doc.customer_type = "Company"
doc.insert(ignore_permissions=True)  # 跳过权限检查
```

**读取文档**：
```python
# 按名称读取
doc = frappe.get_doc("Customer", "CUST-001")
print(doc.customer_name)

# 缓存读取（推荐）
doc = frappe.get_cached_doc("Customer", "CUST-001")

# 转为字典
data = doc.as_dict()
```

**更新文档**：
```python
# 方式1：加载后修改
doc = frappe.get_doc("Customer", "CUST-001")
doc.customer_group = "VIP"
doc.save()

# 方式2：直接更新（不触发钩子）
frappe.db.set_value("Customer", "CUST-001", "customer_group", "VIP")

# 方式3：批量更新
frappe.db.set_value("Customer",
    {"customer_type": "Company"},
    "status",
    "Active"
)
```

**删除文档**：
```python
# 软删除（移到回收站）
doc = frappe.get_doc("Customer", "CUST-001")
doc.delete()

# 强制删除（不可恢复）
frappe.delete_doc("Customer", "CUST-001", force=1)
```

**查询文档**：
```python
# 简单查询
customers = frappe.get_all("Customer",
    filters={"customer_type": "Company"},
    fields=["name", "customer_name", "territory"],
    order_by="creation desc",
    limit=10
)

# 条件查询
customers = frappe.get_all("Customer",
    filters=[
        ["customer_type", "=", "Company"],
        ["territory", "in", ["North", "South"]],
        ["creation", ">", "2026-01-01"]
    ]
)

# OR 查询
customers = frappe.get_all("Customer",
    or_filters=[
        ["customer_group", "=", "VIP"],
        ["territory", "=", "North"]
    ]
)

# 获取单个值
customer_name = frappe.db.get_value("Customer", "CUST-001", "customer_name")

# 获取多个值
name, group = frappe.db.get_value("Customer", "CUST-001",
    ["customer_name", "customer_group"])
```

### 5.4 权限系统

**权限维度**：

```
┌─────────────────────────────────────┐
│        Frappe 权限系统架构           │
├─────────────────────────────────────┤
│  1. 角色权限 (Role Permission)       │
│     └─ DocType 级别的 CRUD 权限      │
├─────────────────────────────────────┤
│  2. 用户权限 (User Permission)       │
│     └─ 限制可访问的记录范围          │
├─────────────────────────────────────┤
│  3. 文档级权限 (has_permission)      │
│     └─ Python 代码自定义逻辑         │
├─────────────────────────────────────┤
│  4. 字段级权限 (Field Permission)    │
│     └─ 控制字段可见性和可编辑性       │
├─────────────────────────────────────┤
│  5. 共享权限 (Share Permission)      │
│     └─ 用户之间共享特定文档          │
└─────────────────────────────────────┘
```

**权限类型**：
```python
# frappe/permissions.py
PERMISSION_TYPES = (
    "select",   # 查看列表
    "read",     # 读取详情
    "write",    # 编辑
    "create",   # 创建
    "delete",   # 删除
    "submit",   # 提交
    "cancel",   # 取消
    "amend",    # 修订
    "print",    # 打印
    "email",    # 发邮件
    "report",   # 运行报表
    "import",   # 导入
    "export",   # 导出
    "share",    # 分享
)
```

**权限检查**：
```python
# 检查权限
has_perm = frappe.has_permission("Customer", "read", "CUST-001")

if not has_perm:
    frappe.throw("无权限访问", frappe.PermissionError)

# 获取允许访问的文档列表
allowed_customers = frappe.get_list("Customer",
    filters={"customer_type": "Company"},
    ignore_permissions=False  # 应用权限过滤
)
```

**自定义权限检查**：
```python
# customer.py
def has_permission(doc, ptype, user):
    """
    自定义文档级权限
    返回 True 允许访问，False 拒绝
    """
    # 示例：销售员只能看自己的客户
    if frappe.session.user == "Administrator":
        return True

    if ptype == "read":
        # 检查用户是否是客户的负责人
        return doc.account_manager == user

    return False

# hooks.py 注册
permission_query_conditions = {
    "Customer": "app.customer.get_permission_query_conditions"
}

# 权限查询条件
def get_permission_query_conditions(user):
    """返回 SQL WHERE 条件"""
    if user == "Administrator":
        return ""

    return f"`tabCustomer`.account_manager = '{user}'"
```

### 5.5 Hooks 系统

**hooks.py** 是 Frappe 应用的核心配置文件，定义了应用的行为。

**位置**：`custom_apps/my_app/my_app/hooks.py`

**完整示例**：
```python
# 应用基本信息
app_name = "my_app"
app_title = "My Custom App"
app_publisher = "Your Company"
app_description = "自定义业务应用"
app_version = "1.0.0"
app_license = "MIT"

# 应用包含的模块
app_include_css = [
    "/assets/my_app/css/custom.css"
]
app_include_js = [
    "/assets/my_app/js/custom.js"
]

# 文档事件钩子
doc_events = {
    # 针对特定 DocType
    "Sales Order": {
        "validate": "my_app.sales.validate_sales_order",
        "before_save": "my_app.sales.before_save_sales_order",
        "on_submit": "my_app.sales.on_submit_sales_order",
        "on_cancel": "my_app.sales.on_cancel_sales_order",
        "on_trash": "my_app.sales.on_trash_sales_order"
    },

    # 针对所有 DocType
    "*": {
        "on_update": "my_app.utils.log_all_updates",
        "after_insert": "my_app.utils.notify_new_doc"
    }
}

# 定时任务
scheduler_events = {
    "all": [
        "my_app.tasks.every_event"
    ],
    "hourly": [
        "my_app.tasks.sync_inventory"
    ],
    "daily": [
        "my_app.tasks.send_daily_report",
        "my_app.tasks.cleanup_old_files"
    ],
    "weekly": [
        "my_app.tasks.weekly_summary"
    ],
    "monthly": [
        "my_app.tasks.monthly_closing"
    ],
    "cron": {
        "*/30 * * * *": [  # 每 30 分钟
            "my_app.tasks.frequent_sync"
        ],
        "0 0 * * *": [  # 每天午夜
            "my_app.tasks.daily_backup"
        ]
    }
}

# 用户会话事件
on_session_creation = [
    "my_app.auth.on_session_creation"
]
on_login = "my_app.auth.on_login"
on_logout = "my_app.auth.on_logout"

# 权限查询条件
permission_query_conditions = {
    "Customer": "my_app.customer.get_permission_query_conditions"
}

# 文档权限
has_permission = {
    "Sales Order": "my_app.sales.has_permission"
}

# 覆盖标准方法
override_whitelisted_methods = {
    "frappe.desk.search.search_link": "my_app.search.custom_search_link"
}

# 固定装置（数据导入）
fixtures = [
    {"dt": "Custom Field", "filters": [["module", "=", "My App"]]},
    {"dt": "Property Setter", "filters": [["module", "=", "My App"]]}
]

# Jinja 过滤器
jinja = {
    "methods": [
        "my_app.utils.custom_filter"
    ]
}
```

---

## 6. ERPNext 业务模块

### 6.1 模块总览

ERPNext 包含 **20+ 业务模块**，覆盖企业运营的方方面面。

**模块位置**：`/home/simon/Repo/frappe_docker/source_code/erpnext/erpnext/`

| 模块 | 说明 | 核心 DocType |
|------|------|-------------|
| **Accounts** | 财务会计 | Account, Journal Entry, Sales Invoice, Payment Entry |
| **Selling** | 销售管理 | Customer, Sales Order, Quotation, Sales Team |
| **Buying** | 采购管理 | Supplier, Purchase Order, Purchase Receipt |
| **Stock** | 库存管理 | Item, Warehouse, Stock Entry, Serial No, Batch |
| **Manufacturing** | 生产制造 | BOM, Work Order, Production Plan, Job Card |
| **CRM** | 客户关系 | Lead, Opportunity, Campaign, Newsletter |
| **Projects** | 项目管理 | Project, Task, Timesheet, Activity |
| **HR** | 人力资源 | Employee, Attendance, Salary Structure, Leave |
| **Assets** | 资产管理 | Asset, Asset Maintenance, Asset Movement |
| **Support** | 客户支持 | Issue, Warranty Claim, Service Level Agreement |
| **Quality** | 质量管理 | Quality Inspection, Quality Goal, Quality Procedure |
| **Maintenance** | 维护管理 | Maintenance Schedule, Maintenance Visit |

### 6.2 Accounts（财务会计）模块

**位置**：`/home/simon/Repo/frappe_docker/source_code/erpnext/erpnext/accounts/`

**核心功能**：

1. **总账系统**
   - Chart of Accounts（会计科目表）
   - General Ledger（总账）
   - Journal Entry（记账凭证）

2. **应收应付**
   - Sales Invoice（销售发票）
   - Purchase Invoice（采购发票）
   - Payment Entry（付款条目）

3. **银行管理**
   - Bank Account（银行账户）
   - Bank Reconciliation（银行对账）
   - Payment Order（付款指令）

4. **财务报表**
   - Balance Sheet（资产负债表）
   - Profit and Loss（损益表）
   - Cash Flow（现金流量表）

**业务流程示例：销售发票**

```python
# 创建销售发票
invoice = frappe.get_doc({
    "doctype": "Sales Invoice",
    "customer": "CUST-001",
    "posting_date": "2026-01-12",
    "due_date": "2026-02-12",
    "items": [
        {
            "item_code": "ITEM-001",
            "qty": 10,
            "rate": 100,
            "amount": 1000
        }
    ],
    "taxes": [
        {
            "account_head": "VAT - Company",
            "rate": 13,
            "tax_amount": 130
        }
    ]
})
invoice.insert()
invoice.submit()  # 提交后自动生成会计分录
```

**自动生成的会计分录**：
```
借：应收账款 - CUST-001    1130
    贷：销售收入            1000
    贷：应交增值税           130
```

### 6.3 Stock（库存管理）模块

**位置**：`/home/simon/Repo/frappe_docker/source_code/erpnext/erpnext/stock/`

**核心文件**：
- `stock_ledger.py` (79KB) - 库存账本核心逻辑
- `serial_batch_bundle.py` (44KB) - 序列号批次管理
- `get_item_details.py` (49KB) - 物料详情获取

**核心 DocTypes**：

```
Item (物料)
  ├─ Item Group (物料分组)
  ├─ Item Price (价格)
  ├─ Item Barcode (条形码)
  └─ Item Supplier (供应商)

Warehouse (仓库)
  └─ Bin (库位) - 每个物料在每个仓库的库存记录

Stock Entry (库存调整)
  ├─ Material Receipt (入库)
  ├─ Material Issue (出库)
  ├─ Material Transfer (调拨)
  └─ Manufacture (生产)

Serial No (序列号) - 单品追踪
Batch (批次) - 批量追踪
```

**库存估值方法**：
- **FIFO** (先进先出)
- **Moving Average** (移动平均)

**库存调整示例**：
```python
# 创建入库单
stock_entry = frappe.get_doc({
    "doctype": "Stock Entry",
    "stock_entry_type": "Material Receipt",
    "to_warehouse": "Stores - Company",
    "items": [
        {
            "item_code": "ITEM-001",
            "qty": 100,
            "basic_rate": 50,
            "basic_amount": 5000
        }
    ]
})
stock_entry.insert()
stock_entry.submit()

# 查询当前库存
stock_qty = frappe.db.get_value("Bin",
    {"item_code": "ITEM-001", "warehouse": "Stores - Company"},
    "actual_qty"
)
print(f"当前库存: {stock_qty}")
```

### 6.4 Selling（销售）模块

**业务流程**：
```
1. Lead (线索)
     ↓
2. Opportunity (机会)
     ↓
3. Quotation (报价单)
     ↓
4. Sales Order (销售订单)
     ↓
5. Delivery Note (发货单)
     ↓
6. Sales Invoice (销售发票)
     ↓
7. Payment Entry (收款)
```

**完整示例**：
```python
# 1. 创建销售订单
so = frappe.get_doc({
    "doctype": "Sales Order",
    "customer": "张三公司",
    "delivery_date": "2026-01-20",
    "items": [
        {
            "item_code": "笔记本电脑",
            "qty": 5,
            "rate": 5000,
            "warehouse": "成品仓"
        }
    ]
})
so.insert()
so.submit()

# 2. 创建发货单（从销售订单）
dn = frappe.get_doc({
    "doctype": "Delivery Note",
    "customer": "张三公司",
    "items": [
        {
            "item_code": "笔记本电脑",
            "qty": 5,
            "against_sales_order": so.name,
            "warehouse": "成品仓"
        }
    ]
})
dn.insert()
dn.submit()  # 提交后自动减少库存

# 3. 创建销售发票
si = frappe.get_doc({
    "doctype": "Sales Invoice",
    "customer": "张三公司",
    "items": [
        {
            "item_code": "笔记本电脑",
            "qty": 5,
            "rate": 5000,
            "delivery_note": dn.name
        }
    ]
})
si.insert()
si.submit()  # 提交后生成会计分录

# 4. 创建收款
pe = frappe.get_doc({
    "doctype": "Payment Entry",
    "payment_type": "Receive",
    "party_type": "Customer",
    "party": "张三公司",
    "paid_amount": 25000,
    "references": [
        {
            "reference_doctype": "Sales Invoice",
            "reference_name": si.name,
            "allocated_amount": 25000
        }
    ]
})
pe.insert()
pe.submit()
```

### 6.5 Manufacturing（生产制造）模块

**核心概念**：

```
BOM (Bill of Materials - 物料清单)
  ├─ 原材料列表
  ├─ 工序 (Operations)
  ├─ 工作站 (Workstation)
  └─ 成本计算

Work Order (工单)
  ├─ 生产数量
  ├─ 计划开始/结束时间
  ├─ 原材料需求
  └─ 完成数量

Job Card (工作卡)
  └─ 工序执行记录
```

**生产流程示例**：
```python
# 1. 创建 BOM
bom = frappe.get_doc({
    "doctype": "BOM",
    "item": "成品A",
    "quantity": 1,
    "items": [  # 原材料
        {"item_code": "原料1", "qty": 2},
        {"item_code": "原料2", "qty": 3}
    ],
    "operations": [  # 工序
        {
            "operation": "切割",
            "workstation": "切割机1",
            "time_in_mins": 10
        },
        {
            "operation": "组装",
            "workstation": "组装线1",
            "time_in_mins": 20
        }
    ]
})
bom.insert()
bom.submit()

# 2. 创建工单
wo = frappe.get_doc({
    "doctype": "Work Order",
    "production_item": "成品A",
    "bom_no": bom.name,
    "qty": 100,
    "wip_warehouse": "在制品仓",
    "fg_warehouse": "成品仓"
})
wo.insert()
wo.submit()

# 3. 开始生产
wo.start_production()

# 4. 完成生产
wo.make_stock_entry(purpose="Manufacture")
```

---

## 7. 自定义开发指南

### 7.1 创建自定义应用

**步骤 1：生成应用骨架**

```bash
# 进入开发容器
docker exec -it frappe-dev-backend bash

# 创建新应用
cd /home/frappe/frappe-bench
bench new-app my_custom_app
```

**交互式提示**：
```
App Title: 我的自定义应用
App Description: 业务定制化功能
App Publisher: 你的公司
App Email: dev@company.com
App License: MIT
```

**生成的目录结构**：
```
my_custom_app/
├── my_custom_app/
│   ├── __init__.py
│   ├── hooks.py              # 核心配置
│   ├── modules.txt           # 模块列表
│   ├── patches.txt           # 数据补丁
│   ├── config/
│   │   ├── desktop.py        # 桌面图标
│   │   └── docs.py           # 文档配置
│   ├── templates/            # Jinja 模板
│   ├── www/                  # 网站页面
│   └── public/
│       ├── css/
│       ├── js/
│       └── images/
├── requirements.txt
├── setup.py
├── README.md
└── license.txt
```

**步骤 2：安装应用到站点**

```bash
bench --site frontend install-app my_custom_app
```

### 7.2 创建自定义 DocType

**方式 1：Web UI（推荐）**

1. 访问：http://localhost:8081/app/doctype/new
2. 填写 DocType 信息：
   - Module: 选择模块
   - DocType Name: `Custom Order`
   - Naming: `By fieldname` → `order_number`
3. 添加字段：
   - `order_number` (Data) - 订单号
   - `customer_name` (Data) - 客户名称
   - `order_date` (Date) - 订单日期
   - `items` (Table) - 订单明细
   - `total_amount` (Currency) - 总金额
   - `status` (Select) - 状态
4. 保存

**方式 2：Python 代码**

```python
import frappe

# 创建 DocType
frappe.get_doc({
    "doctype": "DocType",
    "module": "My Custom App",
    "name": "Custom Order",
    "naming_rule": "By fieldname",
    "autoname": "field:order_number",
    "fields": [
        {
            "fieldname": "order_number",
            "fieldtype": "Data",
            "label": "订单号",
            "reqd": 1,
            "unique": 1
        },
        {
            "fieldname": "customer_name",
            "fieldtype": "Data",
            "label": "客户名称",
            "reqd": 1
        },
        {
            "fieldname": "order_date",
            "fieldtype": "Date",
            "label": "订单日期",
            "default": "Today"
        },
        {
            "fieldname": "items",
            "fieldtype": "Table",
            "label": "订单明细",
            "options": "Custom Order Item"
        },
        {
            "fieldname": "total_amount",
            "fieldtype": "Currency",
            "label": "总金额",
            "read_only": 1
        },
        {
            "fieldname": "status",
            "fieldtype": "Select",
            "label": "状态",
            "options": "Draft\nSubmitted\nCancelled",
            "default": "Draft"
        }
    ],
    "permissions": [
        {
            "role": "System Manager",
            "read": 1,
            "write": 1,
            "create": 1,
            "delete": 1
        }
    ]
}).insert()
```

### 7.3 添加业务逻辑

**文件位置**：`my_custom_app/my_custom_app/custom_order/custom_order.py`

```python
import frappe
from frappe.model.document import Document

class CustomOrder(Document):
    def validate(self):
        """保存前验证"""
        # 验证订单号格式
        if not self.order_number.startswith("ORD-"):
            frappe.throw("订单号必须以 ORD- 开头")

        # 计算总金额
        self.calculate_total()

        # 验证库存
        self.check_stock_availability()

    def calculate_total(self):
        """计算总金额"""
        total = 0
        for item in self.items:
            item.amount = item.qty * item.rate
            total += item.amount

        self.total_amount = total

    def check_stock_availability(self):
        """检查库存"""
        for item in self.items:
            available_qty = frappe.db.get_value("Bin",
                {"item_code": item.item_code, "warehouse": "Stores"},
                "actual_qty"
            ) or 0

            if available_qty < item.qty:
                frappe.throw(f"物料 {item.item_code} 库存不足")

    def before_save(self):
        """保存前"""
        # 自动设置订单日期
        if not self.order_date:
            self.order_date = frappe.utils.today()

    def on_submit(self):
        """提交时"""
        # 更新状态
        self.status = "Submitted"

        # 预留库存
        self.reserve_stock()

        # 发送通知
        self.send_notification()

    def reserve_stock(self):
        """预留库存"""
        for item in self.items:
            # 创建库存预留记录
            frappe.get_doc({
                "doctype": "Stock Reservation Entry",
                "item_code": item.item_code,
                "warehouse": "Stores",
                "reserved_qty": item.qty,
                "voucher_type": self.doctype,
                "voucher_no": self.name
            }).insert()

    def send_notification(self):
        """发送通知"""
        # 邮件通知
        frappe.sendmail(
            recipients=["sales@company.com"],
            subject=f"新订单: {self.order_number}",
            message=f"客户 {self.customer_name} 提交了新订单"
        )

        # 实时通知
        frappe.publish_realtime(
            event="new_order",
            message={"order_no": self.order_number},
            user="sales@company.com"
        )

    def on_cancel(self):
        """取消时"""
        self.status = "Cancelled"
        self.release_stock()

    def release_stock(self):
        """释放库存"""
        frappe.db.delete("Stock Reservation Entry", {
            "voucher_type": self.doctype,
            "voucher_no": self.name
        })
```

### 7.4 前端脚本（表单行为）

**文件位置**：`custom_order.js`

```javascript
frappe.ui.form.on('Custom Order', {
    // 表单刷新时
    refresh: function(frm) {
        // 添加自定义按钮
        if (frm.doc.docstatus === 0) {  // 草稿状态
            frm.add_custom_button(__('从模板加载'), function() {
                load_from_template(frm);
            });
        }

        if (frm.doc.docstatus === 1) {  // 已提交
            frm.add_custom_button(__('生成发货单'), function() {
                create_delivery_note(frm);
            });
        }

        // 设置字段属性
        frm.set_df_property('total_amount', 'read_only', 1);

        // 设置查询过滤器
        frm.set_query('customer_name', function() {
            return {
                filters: {
                    'disabled': 0
                }
            };
        });
    },

    // 订单日期改变时
    order_date: function(frm) {
        // 自动设置交货日期（订单日期 + 7 天）
        if (frm.doc.order_date) {
            let delivery_date = frappe.datetime.add_days(frm.doc.order_date, 7);
            frm.set_value('delivery_date', delivery_date);
        }
    },

    // 客户改变时
    customer_name: function(frm) {
        // 加载客户信息
        if (frm.doc.customer_name) {
            frappe.call({
                method: 'my_custom_app.api.get_customer_info',
                args: {
                    customer: frm.doc.customer_name
                },
                callback: function(r) {
                    if (r.message) {
                        frm.set_value('customer_address', r.message.address);
                        frm.set_value('customer_phone', r.message.phone);
                    }
                }
            });
        }
    },

    // 提交前验证
    before_submit: function(frm) {
        if (!frm.doc.items || frm.doc.items.length === 0) {
            frappe.throw(__('请至少添加一个订单明细'));
        }
    }
});

// 订单明细表事件
frappe.ui.form.on('Custom Order Item', {
    // 数量或单价改变时
    qty: function(frm, cdt, cdn) {
        calculate_item_amount(frm, cdt, cdn);
    },

    rate: function(frm, cdt, cdn) {
        calculate_item_amount(frm, cdt, cdn);
    },

    // 物料改变时
    item_code: function(frm, cdt, cdn) {
        let row = locals[cdt][cdn];
        if (row.item_code) {
            // 获取物料信息
            frappe.call({
                method: 'frappe.client.get_value',
                args: {
                    doctype: 'Item',
                    filters: {name: row.item_code},
                    fieldname: ['item_name', 'standard_rate']
                },
                callback: function(r) {
                    if (r.message) {
                        frappe.model.set_value(cdt, cdn, 'item_name', r.message.item_name);
                        frappe.model.set_value(cdt, cdn, 'rate', r.message.standard_rate);
                    }
                }
            });
        }
    }
});

// 辅助函数
function calculate_item_amount(frm, cdt, cdn) {
    let row = locals[cdt][cdn];
    let amount = flt(row.qty) * flt(row.rate);
    frappe.model.set_value(cdt, cdn, 'amount', amount);

    // 重新计算总金额
    calculate_total(frm);
}

function calculate_total(frm) {
    let total = 0;
    $.each(frm.doc.items || [], function(i, item) {
        total += flt(item.amount);
    });
    frm.set_value('total_amount', total);
}

function load_from_template(frm) {
    // 从模板加载
    frappe.prompt([
        {
            label: '模板',
            fieldname: 'template',
            fieldtype: 'Link',
            options: 'Order Template'
        }
    ], function(values) {
        frappe.call({
            method: 'my_custom_app.api.load_template',
            args: {
                template: values.template
            },
            callback: function(r) {
                if (r.message) {
                    frm.clear_table('items');
                    $.each(r.message.items, function(i, item) {
                        let row = frm.add_child('items');
                        row.item_code = item.item_code;
                        row.qty = item.qty;
                        row.rate = item.rate;
                    });
                    frm.refresh_field('items');
                    calculate_total(frm);
                }
            }
        });
    }, '选择模板', '加载');
}

function create_delivery_note(frm) {
    frappe.call({
        method: 'my_custom_app.api.create_delivery_note',
        args: {
            order: frm.doc.name
        },
        callback: function(r) {
            if (r.message) {
                frappe.msgprint(__('发货单已创建: {0}', [r.message]));
                frappe.set_route('Form', 'Delivery Note', r.message);
            }
        }
    });
}
```

### 7.5 创建自定义 API

**文件位置**：`my_custom_app/my_custom_app/api.py`

```python
import frappe
from frappe import _

@frappe.whitelist()
def get_customer_info(customer):
    """
    获取客户信息
    API: POST /api/method/my_custom_app.api.get_customer_info
    """
    customer_doc = frappe.get_doc("Customer", customer)

    # 获取默认地址
    address = frappe.get_value("Address",
        {"link_doctype": "Customer", "link_name": customer},
        ["address_line1", "city", "country"],
        as_dict=True
    )

    return {
        "customer_name": customer_doc.customer_name,
        "customer_type": customer_doc.customer_type,
        "address": f"{address.address_line1}, {address.city}, {address.country}" if address else "",
        "phone": customer_doc.mobile_no
    }

@frappe.whitelist()
def load_template(template):
    """加载订单模板"""
    template_doc = frappe.get_doc("Order Template", template)

    return {
        "items": [
            {
                "item_code": item.item_code,
                "qty": item.qty,
                "rate": item.rate
            }
            for item in template_doc.items
        ]
    }

@frappe.whitelist()
def create_delivery_note(order):
    """
    从订单创建发货单
    """
    order_doc = frappe.get_doc("Custom Order", order)

    # 创建发货单
    dn = frappe.get_doc({
        "doctype": "Delivery Note",
        "customer": order_doc.customer_name,
        "posting_date": frappe.utils.today(),
        "items": [
            {
                "item_code": item.item_code,
                "qty": item.qty,
                "rate": item.rate,
                "warehouse": "Stores"
            }
            for item in order_doc.items
        ]
    })
    dn.insert()

    return dn.name

@frappe.whitelist(allow_guest=True)
def public_api_example(param1, param2):
    """
    公开 API（无需登录）
    API: POST /api/method/my_custom_app.api.public_api_example
    """
    return {
        "status": "success",
        "data": {
            "param1": param1,
            "param2": param2
        }
    }

@frappe.whitelist()
def bulk_update_status(orders, new_status):
    """
    批量更新订单状态
    """
    frappe.only_for("System Manager")  # 仅系统管理员可用

    updated = []
    for order_name in orders:
        doc = frappe.get_doc("Custom Order", order_name)
        doc.status = new_status
        doc.save()
        updated.append(order_name)

    frappe.db.commit()

    return {
        "updated_count": len(updated),
        "updated_orders": updated
    }
```

**API 调用示例**：

```javascript
// 前端调用
frappe.call({
    method: 'my_custom_app.api.get_customer_info',
    args: {
        customer: 'CUST-001'
    },
    callback: function(r) {
        console.log(r.message);
    }
});

// 外部 REST API 调用
fetch('http://localhost:8081/api/method/my_custom_app.api.public_api_example', {
    method: 'POST',
    headers: {
        'Content-Type': 'application/json'
    },
    body: JSON.stringify({
        param1: 'value1',
        param2: 'value2'
    })
})
.then(r => r.json())
.then(data => console.log(data));
```

### 7.6 创建报表

**Script Report（脚本报表）**

**文件位置**：`my_custom_app/my_custom_app/report/sales_summary/sales_summary.py`

```python
import frappe
from frappe import _

def execute(filters=None):
    """
    报表执行函数
    返回: columns, data
    """
    columns = get_columns()
    data = get_data(filters)

    return columns, data

def get_columns():
    """定义列"""
    return [
        {
            "label": _("客户"),
            "fieldname": "customer",
            "fieldtype": "Link",
            "options": "Customer",
            "width": 150
        },
        {
            "label": _("订单数量"),
            "fieldname": "order_count",
            "fieldtype": "Int",
            "width": 100
        },
        {
            "label": _("总金额"),
            "fieldname": "total_amount",
            "fieldtype": "Currency",
            "width": 150
        },
        {
            "label": _("平均金额"),
            "fieldname": "avg_amount",
            "fieldtype": "Currency",
            "width": 150
        }
    ]

def get_data(filters):
    """获取数据"""
    conditions = get_conditions(filters)

    data = frappe.db.sql(f"""
        SELECT
            customer,
            COUNT(*) as order_count,
            SUM(total_amount) as total_amount,
            AVG(total_amount) as avg_amount
        FROM `tabCustom Order`
        WHERE docstatus = 1 {conditions}
        GROUP BY customer
        ORDER BY total_amount DESC
    """, filters, as_dict=1)

    return data

def get_conditions(filters):
    """构建查询条件"""
    conditions = []

    if filters.get("from_date"):
        conditions.append("order_date >= %(from_date)s")

    if filters.get("to_date"):
        conditions.append("order_date <= %(to_date)s")

    if filters.get("customer"):
        conditions.append("customer = %(customer)s")

    return " AND " + " AND ".join(conditions) if conditions else ""
```

**报表 JSON 配置**：`sales_summary.json`

```json
{
    "doctype": "Report",
    "name": "Sales Summary",
    "ref_doctype": "Custom Order",
    "report_name": "Sales Summary",
    "report_type": "Script Report",
    "is_standard": "Yes",
    "module": "My Custom App",
    "filters": [
        {
            "fieldname": "from_date",
            "label": "From Date",
            "fieldtype": "Date",
            "default": "Today",
            "reqd": 1
        },
        {
            "fieldname": "to_date",
            "label": "To Date",
            "fieldtype": "Date",
            "default": "Today",
            "reqd": 1
        },
        {
            "fieldname": "customer",
            "label": "Customer",
            "fieldtype": "Link",
            "options": "Customer"
        }
    ]
}
```

---

## 8. 数据库与存储

### 8.1 MariaDB 数据库

**连接信息**：
```bash
主机: frappe_docker-db-1 (或 localhost:3306)
用户: root
密码: yangsu2911 (从 .env 配置)
数据库: _frontend (站点名加下划线前缀)
```

**连接方式**：
```bash
# 方式 1：通过 bench
docker exec -it frappe-dev-backend bash
bench --site frontend mariadb

# 方式 2：直接连接
docker exec -it frappe_docker-db-1 mysql -u root -p
```

**数据库结构**：

```sql
-- 查看所有表
SHOW TABLES;

-- 标准表命名：tab + DocType Name
-- 示例表
tabCustomer               -- 客户
tabSales Order            -- 销售订单
tabSales Order Item       -- 销售订单明细（子表）
tabUser                   -- 用户
tabRole                   -- 角色

-- 系统表
tabDocType                -- DocType 定义
tabDocField               -- 字段定义
tabSingles                -- 单值配置
__Auth                    -- 认证信息
__global_search           -- 全局搜索索引
```

**标准字段**：

每个表都包含以下标准字段：
```sql
CREATE TABLE `tabCustom Order` (
  `name` varchar(140) PRIMARY KEY,     -- 文档唯一标识
  `owner` varchar(140),                -- 创建者
  `creation` datetime(6),              -- 创建时间
  `modified` datetime(6),              -- 修改时间
  `modified_by` varchar(140),          -- 修改者
  `docstatus` int(1) DEFAULT 0,        -- 文档状态 0/1/2
  `idx` int(8) DEFAULT 0,              -- 排序索引
  `parent` varchar(140),               -- 父文档（子表用）
  `parentfield` varchar(140),          -- 父字段（子表用）
  `parenttype` varchar(140),           -- 父类型（子表用）

  -- 业务字段
  `order_number` varchar(140),
  `customer_name` varchar(140),
  `order_date` date,
  `total_amount` decimal(18,6),
  `status` varchar(140),

  -- 索引
  KEY `modified` (`modified`)
);
```

**常用查询**：

```sql
-- 查询所有已提交的销售订单
SELECT name, customer, grand_total
FROM `tabSales Order`
WHERE docstatus = 1
ORDER BY creation DESC
LIMIT 10;

-- 查询用户权限
SELECT u.name, u.email, hr.role
FROM tabUser u
LEFT JOIN `tabHas Role` hr ON hr.parent = u.name
WHERE u.enabled = 1;

-- 查询库存
SELECT item_code, warehouse, actual_qty, stock_value
FROM tabBin
WHERE actual_qty > 0;

-- 查询财务账目余额
SELECT account, debit - credit as balance
FROM `tabGL Entry`
GROUP BY account;
```

### 8.2 Redis 缓存

**两个 Redis 实例**：

1. **redis-cache** - 纯内存缓存（不持久化）
   - 用途：会话、查询结果、临时数据
   - 数据丢失：可接受（重启后重新缓存）

2. **redis-queue** - 队列存储（持久化）
   - 用途：后台任务队列、实时事件
   - 数据丢失：不可接受（有 AOF 持久化）

**缓存使用示例**：

```python
import frappe

# 设置缓存
frappe.cache().set_value("my_key", "my_value", expires_in_sec=3600)

# 获取缓存
value = frappe.cache().get_value("my_key")

# 哈希缓存
frappe.cache().hset("user_settings", "theme", "dark")
theme = frappe.cache().hget("user_settings", "theme")

# 删除缓存
frappe.cache().delete_value("my_key")

# 清空站点缓存
frappe.clear_cache()
```

**缓存键命名规范**：
```
frappe:{site_name}:cache:{key}
frappe:{site_name}:session:{sid}
frappe:{site_name}:rq:queue:short
frappe:{site_name}:rq:queue:long
frappe:events:{event_name}
```

**查看 Redis 数据**：
```bash
# 进入 Redis 容器
docker exec -it frappe_docker-redis-cache-1 redis-cli

# 查看所有键
KEYS frappe:*

# 查看队列长度
LLEN frappe:frontend:rq:queue:short

# 查看缓存值
GET frappe:frontend:cache:my_key
```

### 8.3 文件存储

**存储路径**：
```
/home/frappe/frappe-bench/sites/{site_name}/
├── private/
│   └── files/              # 私有文件（需要权限验证）
│       ├── invoice.pdf
│       └── report.xlsx
└── public/
    └── files/              # 公开文件（直接访问）
        ├── product.jpg
        └── banner.png
```

**上传文件示例**：

```python
# 上传文件
file_doc = frappe.get_doc({
    "doctype": "File",
    "file_name": "contract.pdf",
    "attached_to_doctype": "Customer",
    "attached_to_name": "CUST-001",
    "is_private": 1,
    "content": file_content  # 二进制内容
})
file_doc.save()

# 或使用 frappe.attach_file
frappe.attach_file(
    file_name="invoice.pdf",
    content=pdf_content,
    doctype="Sales Invoice",
    docname="SI-00001"
)
```

**访问文件**：
```
# 私有文件（需要登录）
http://localhost:8081/private/files/invoice.pdf

# 公开文件（无需登录）
http://localhost:8081/files/product.jpg
```

---

## 9. API 开发

### 9.1 RESTful API

**资源 API（自动生成）**：

```bash
# 获取列表
GET /api/resource/Customer
GET /api/resource/Customer?fields=["name","customer_name"]&limit_page_length=20

# 获取单个文档
GET /api/resource/Customer/CUST-001

# 创建文档
POST /api/resource/Customer
Content-Type: application/json
{
    "customer_name": "新客户",
    "customer_type": "Company"
}

# 更新文档
PUT /api/resource/Customer/CUST-001
{
    "customer_group": "VIP"
}

# 删除文档
DELETE /api/resource/Customer/CUST-001
```

**方法 API（自定义）**：

```bash
# 调用白名单方法
POST /api/method/my_custom_app.api.get_customer_info
Content-Type: application/json
{
    "customer": "CUST-001"
}
```

**认证方式**：

1. **Session Cookie**（Web 登录后自动）
2. **API Key + Secret**（推荐用于外部集成）
3. **Token**（OAuth）

**生成 API Key**：
```python
# 为用户生成 API Key
user = frappe.get_doc("User", "user@example.com")
api_key = frappe.generate_hash(length=15)
api_secret = frappe.generate_hash(length=15)

user.api_key = api_key
user.api_secret = api_secret
user.save()

print(f"API Key: {api_key}")
print(f"API Secret: {api_secret}")
```

**使用 API Key 调用**：
```bash
curl -X GET \
  'http://localhost:8081/api/resource/Customer' \
  -H 'Authorization: token api_key:api_secret'
```

### 9.2 完整 API 示例

**Python 客户端**：
```python
import requests

class FrappeClient:
    def __init__(self, url, api_key, api_secret):
        self.url = url
        self.headers = {
            'Authorization': f'token {api_key}:{api_secret}',
            'Content-Type': 'application/json'
        }

    def get_list(self, doctype, fields=None, filters=None, limit=20):
        """获取文档列表"""
        params = {
            'fields': fields or ["name"],
            'filters': filters or {},
            'limit_page_length': limit
        }
        r = requests.get(
            f'{self.url}/api/resource/{doctype}',
            headers=self.headers,
            json=params
        )
        return r.json()['data']

    def get_doc(self, doctype, name):
        """获取单个文档"""
        r = requests.get(
            f'{self.url}/api/resource/{doctype}/{name}',
            headers=self.headers
        )
        return r.json()['data']

    def create_doc(self, doctype, data):
        """创建文档"""
        data['doctype'] = doctype
        r = requests.post(
            f'{self.url}/api/resource/{doctype}',
            headers=self.headers,
            json=data
        )
        return r.json()['data']

    def update_doc(self, doctype, name, data):
        """更新文档"""
        r = requests.put(
            f'{self.url}/api/resource/{doctype}/{name}',
            headers=self.headers,
            json=data
        )
        return r.json()['data']

    def delete_doc(self, doctype, name):
        """删除文档"""
        r = requests.delete(
            f'{self.url}/api/resource/{doctype}/{name}',
            headers=self.headers
        )
        return r.json()

# 使用示例
client = FrappeClient(
    url='http://localhost:8081',
    api_key='your_api_key',
    api_secret='your_api_secret'
)

# 创建客户
customer = client.create_doc('Customer', {
    'customer_name': '测试客户',
    'customer_type': 'Company'
})

# 查询客户
customers = client.get_list('Customer',
    fields=['name', 'customer_name', 'territory'],
    filters={'customer_type': 'Company'}
)

# 更新客户
client.update_doc('Customer', 'CUST-001', {
    'customer_group': 'VIP'
})
```

---

## 10. 部署运维

### 10.1 生产环境部署

**单服务器部署**：

```bash
# 1. 克隆项目
git clone https://github.com/frappe/frappe_docker
cd frappe_docker

# 2. 配置环境变量
cp example.env .env
vim .env

# 必需配置
FRAPPE_SITE_NAME_HEADER=mysite.com
LETSENCRYPT_EMAIL=admin@mysite.com
DB_PASSWORD=secure_password_123

# 3. 启动服务
docker compose \
  -f compose.yaml \
  -f overrides/compose.mariadb.yaml \
  -f overrides/compose.redis.yaml \
  -f overrides/compose.https.yaml \
  up -d

# 4. 创建站点
docker compose exec backend bash
bench new-site mysite.com \
  --db-root-password secure_password_123 \
  --admin-password admin \
  --install-app erpnext

# 5. 设置默认站点
bench use mysite.com

# 6. 启用 SSL
# Traefik 会自动申请 Let's Encrypt 证书
```

### 10.2 备份与恢复

**自动备份配置**：

```python
# 在 hooks.py 中配置
scheduler_events = {
    "daily": [
        "frappe.core.doctype.backup.backup.take_backups_daily"
    ]
}
```

**手动备份**：
```bash
# 完整备份（包含文件）
docker exec frappe_docker-backend-1 \
  bench --site mysite.com backup --with-files

# 仅数据库备份
docker exec frappe_docker-backend-1 \
  bench --site mysite.com backup

# 备份文件位置
# /home/frappe/frappe-bench/sites/mysite.com/private/backups/
```

**下载备份**：
```bash
# 复制到本地
docker cp frappe_docker-backend-1:/home/frappe/frappe-bench/sites/mysite.com/private/backups/ ./backups/
```

**恢复备份**：
```bash
# 1. 上传备份文件到容器
docker cp backup.sql.gz frappe_docker-backend-1:/tmp/

# 2. 恢复数据库
docker exec frappe_docker-backend-1 \
  bench --site mysite.com restore /tmp/backup.sql.gz

# 3. 恢复文件（如果有）
docker cp files.tar frappe_docker-backend-1:/tmp/
docker exec frappe_docker-backend-1 \
  bench --site mysite.com restore /tmp/files.tar --with-private-files
```

### 10.3 性能优化

**数据库优化**：

```sql
-- 添加索引
ALTER TABLE `tabCustomer` ADD INDEX idx_customer_type (customer_type);
ALTER TABLE `tabSales Order` ADD INDEX idx_customer_date (customer, transaction_date);

-- 查看慢查询
SELECT * FROM mysql.slow_log ORDER BY query_time DESC LIMIT 10;
```

**应用优化**：

```python
# 1. 使用缓存
@frappe.whitelist()
@frappe.cache(ttl=3600)
def get_dashboard_data():
    # 耗时计算
    return data

# 2. 批量操作
# 不好的做法
for item in items:
    frappe.db.set_value("Item", item, "status", "Active")

# 好的做法
frappe.db.set_value("Item",
    [item.name for item in items],
    "status",
    "Active"
)

# 3. 使用 Query Builder
from frappe.query_builder import DocType

Customer = DocType("Customer")
customers = (
    frappe.qb.from_(Customer)
    .select(Customer.name, Customer.customer_name)
    .where(Customer.disabled == 0)
    .limit(100)
).run(as_dict=True)
```

**Gunicorn 调优**：

```bash
# 高并发场景
--workers=17 --threads=2 --worker-class=gthread

# CPU 密集
--workers=8 --threads=1 --worker-class=sync

# IO 密集
--workers=4 --threads=8 --worker-class=gthread
```

### 10.4 监控和日志

**查看日志**：

```bash
# 应用日志
docker compose logs -f backend

# 队列日志
docker compose logs -f queue-short queue-long

# 调度器日志
docker compose logs -f scheduler

# 数据库日志
docker exec frappe_docker-db-1 tail -f /var/log/mysql/error.log
```

**Frappe 日志位置**：
```
/home/frappe/frappe-bench/sites/{site}/logs/
├── web.error.log
├── web.log
├── worker.error.log
├── worker.log
├── schedule.log
└── backup.log
```

**监控指标**：

```python
# 在应用中记录指标
import frappe
from frappe.utils import cint

@frappe.whitelist()
def process_order(order_id):
    start_time = frappe.utils.now_datetime()

    # 业务逻辑
    process(order_id)

    # 记录执行时间
    duration = (frappe.utils.now_datetime() - start_time).total_seconds()
    frappe.logger().info(f"Order {order_id} processed in {duration}s")

    return {"status": "success", "duration": duration}
```

---

## 11. 常见问题

### 11.1 容器相关

**Q: 容器启动失败？**

```bash
# 检查容器状态
docker compose ps

# 查看错误日志
docker compose logs backend

# 常见问题：端口被占用
sudo lsof -i :8080
sudo lsof -i :3306

# 清理并重启
docker compose down
docker compose up -d
```

**Q: 如何重置数据库？**

```bash
# 删除数据卷
docker compose down -v

# 重新启动
docker compose up -d

# 重新创建站点
docker compose exec backend bench new-site frontend --install-app erpnext
```

### 11.2 开发相关

**Q: 修改 Python 代码不生效？**

```bash
# 重启 backend 服务
docker restart frappe-dev-backend

# 或者进入容器手动重启
docker exec -it frappe-dev-backend bash
supervisorctl restart all
```

**Q: 修改 JS/CSS 不生效？**

```bash
# 重新构建资源
docker exec frappe-dev-backend bench build --app my_custom_app

# 清除缓存
docker exec frappe-dev-backend bench --site frontend clear-cache
```

**Q: 如何调试代码？**

```python
# 使用 frappe.log_error
frappe.log_error("调试信息", "调试标题")

# 使用 print（会输出到容器日志）
print("DEBUG:", variable)

# 使用 pdb（需要交互式容器）
import pdb; pdb.set_trace()
```

### 11.3 权限问题

**Q: 用户无法访问某个 DocType？**

1. 检查角色权限：
   - 进入 DocType 设置
   - 查看 Permissions 表
   - 确保用户角色有相应权限

2. 检查用户权限：
   - User Permission 可能限制了访问范围

3. 检查文档级权限：
   - 自定义的 `has_permission` 方法

**Q: API 调用返回 403？**

```bash
# 检查方法是否加了 @frappe.whitelist()
# 检查用户是否登录
# 检查 API Key 是否正确
```

---

## 12. 资源索引

### 12.1 关键文件路径

**配置文件**：
```
/home/simon/Repo/frappe_docker/
├── compose.yaml                    # 生产环境配置
├── compose.dev.yaml                # 开发环境配置
├── .env.dev                        # 开发环境变量
├── apps.json                       # 应用列表
└── overrides/                      # 场景配置
    ├── compose.mariadb.yaml
    ├── compose.redis.yaml
    └── compose.https.yaml
```

**源码位置**：
```
/home/simon/Repo/frappe_docker/source_code/
├── frappe/                         # Frappe 框架
│   ├── frappe/                     # 核心代码
│   │   ├── __init__.py
│   │   ├── app.py                  # WSGI 入口
│   │   ├── database.py             # 数据库抽象
│   │   ├── model/                  # ORM 模型
│   │   ├── api/                    # REST API
│   │   └── desk/                   # 桌面 UI
│   └── apps/                       # 应用目录
│
└── erpnext/                        # ERPNext 应用
    └── erpnext/                    # 业务模块
        ├── accounts/               # 财务会计
        ├── stock/                  # 库存管理
        ├── selling/                # 销售管理
        ├── buying/                 # 采购管理
        └── manufacturing/          # 生产制造
```

**自定义应用**：
```
/home/simon/Repo/frappe_docker/custom_apps/
└── my_custom_app/
    └── my_custom_app/
        ├── hooks.py                # 应用配置
        ├── api.py                  # API 方法
        └── [module]/               # 业务模块
            └── doctype/            # DocType 定义
```

### 12.2 常用命令

**Docker**：
```bash
# 启动服务
docker compose -f compose.dev.yaml up -d

# 停止服务
docker compose -f compose.dev.yaml down

# 查看日志
docker compose -f compose.dev.yaml logs -f backend

# 进入容器
docker exec -it frappe-dev-backend bash

# 重启服务
docker restart frappe-dev-backend
```

**Bench**：
```bash
# 创建站点
bench new-site mysite.com --install-app erpnext

# 创建应用
bench new-app my_app

# 安装应用
bench --site mysite.com install-app my_app

# 迁移数据库
bench --site mysite.com migrate

# 构建资源
bench build --app my_app

# 清除缓存
bench --site mysite.com clear-cache

# 备份
bench --site mysite.com backup --with-files

# 恢复
bench --site mysite.com restore backup.sql.gz

# 控制台
bench --site mysite.com console

# 执行命令
bench --site mysite.com execute frappe.clear_cache
```

**Frappe Console**：
```python
# 进入 Frappe 控制台
bench --site frontend console

# 常用操作
frappe.get_doc("Customer", "CUST-001")
frappe.db.sql("SELECT * FROM tabCustomer LIMIT 10")
frappe.clear_cache()
frappe.db.commit()
```

### 12.3 官方资源

**文档**：
- Frappe 框架文档：https://frappeframework.com/docs
- ERPNext 用户文档：https://docs.erpnext.com
- Frappe Docker 文档：`/home/simon/Repo/frappe_docker/docs/`

**社区**：
- 官方论坛：https://discuss.frappe.io
- GitHub：https://github.com/frappe/frappe_docker

**学习资源**：
- Frappe School：https://frappe.school
- YouTube 教程：Frappe Framework 官方频道

---

## 附录

### A. 技术栈版本

```yaml
操作系统: Linux (Debian Bookworm)
Python: 3.11
Node.js: 24.12.0
MariaDB: 11.8
Redis: 6.2
Nginx: 1.27
Frappe: 15.95.0
ERPNext: 15.94.1
Docker: 20.10+
Docker Compose: 2.0+
```

### B. 环境变量完整列表

```bash
# 镜像配置
FRAPPE_VERSION=v15.94.1
ERPNEXT_VERSION=v15.94.1
CUSTOM_IMAGE=frappe/erpnext
CUSTOM_TAG=v15.94.1

# 数据库配置
DB_HOST=db
DB_PORT=3306
DB_PASSWORD=yourpassword

# Redis 配置
REDIS_CACHE=redis-cache:6379
REDIS_QUEUE=redis-queue:6379

# 站点配置
FRAPPE_SITE_NAME_HEADER=mysite.com
SITES=mysite.com

# 网络配置
HTTP_PUBLISH_PORT=8080
BACKEND=backend:8000
SOCKETIO=websocket:9000

# Nginx 配置
PROXY_READ_TIMEOUT=300s
CLIENT_MAX_BODY_SIZE=100m

# HTTPS 配置
LETSENCRYPT_EMAIL=admin@example.com

# 开发配置
DEVELOPER_MODE=1
```

### C. 故障排查清单

1. **服务无法启动**
   - [ ] 检查端口是否被占用
   - [ ] 检查 Docker 和 Docker Compose 版本
   - [ ] 查看容器日志
   - [ ] 检查环境变量配置

2. **数据库连接失败**
   - [ ] 检查数据库容器是否运行
   - [ ] 验证数据库密码
   - [ ] 检查网络连接

3. **性能问题**
   - [ ] 检查 CPU 和内存使用
   - [ ] 分析慢查询
   - [ ] 检查缓存命中率
   - [ ] 调整 Gunicorn 参数

4. **权限错误**
   - [ ] 检查用户角色
   - [ ] 验证 DocType 权限配置
   - [ ] 检查用户权限限制

---

**文档结束**

> 本文档涵盖了 Frappe Docker 项目的完整技术细节，包括架构设计、核心概念、开发指南、部署运维等各个方面。
>
> 如有疑问，请参考官方文档或在社区论坛提问。
