# ERPNext 源码深扒开发文档（主线计划 v1）

## 0. 文档目标与方法

### 0.1 目标
本文件用于把 `ERPNext`（业务应用）+ `Frappe`（框架内核）按“从顶层到低层”的方式拆开，形成可持续迭代的开发文档。

### 0.2 研究方法
- 先定全局骨架：部署、进程、模块边界、入口链路。
- 再拆中层机制：Hook、DocType/Document、权限、事件、任务队列。
- 最后进底层实现：SQL 抽象、事务策略、元数据同步、核心业务模块（财务/库存/采购/销售）的调用细节。

### 0.3 你当前代码库定位
你当前工作区不是纯 `erpnext` 单仓库，而是 `frappe_docker` 编排仓库，内含源码镜像：
- `source_code/frappe`：Frappe 框架源码。
- `source_code/erpnext`：ERPNext 应用源码。

这非常适合做“系统级源码深挖”，因为部署层和源码层都在同一目录可追踪。

## 1. 分阶段执行计划（先给计划，再分批展开）

### Phase 1（已开始）：顶层架构与主执行链
输出目标：你能在脑中画出 ERPNext 的“系统总图”。
- 1. 运行形态：容器与服务分工（frontend/backend/websocket/worker/scheduler）。
- 2. 应用装配：Frappe 与 ERPNext 如何通过 hooks/modules 拼装成一个系统。
- 3. 请求主链：HTTP 请求从 WSGI 入口到 API/页面响应的完整路径。
- 4. 文档对象主链：`new_doc/get_doc/Document/BaseDocument` 如何协作。
- 5. 数据库主链：`frappe.db` 抽象层如何承载 SQL、事务与异常映射。

### Phase 2：框架内核机制深挖（Frappe）
输出目标：你能改框架层功能且不破坏行为一致性。
- 1. Meta/DocType 模型装载与缓存。
- 2. 文档生命周期钩子（validate/on_update/on_submit/...）的调用时序。
- 3. 权限体系（Role + User Permission + Permission Query Conditions）。
- 4. Web/API/Desk 三类入口差异。
- 5. 后台任务与调度（queue + scheduler + cron hooks）。

### Phase 3：ERPNext 业务骨架深挖
输出目标：你能定位业务功能应该改在“控制器/服务/DocType 事件”的哪一层。
- 1. 模块分层：Accounts/Stock/Buying/Selling/Manufacturing 等。
- 2. 公共控制器与事务类单据（订单、发票、库存凭证）的共性基类。
- 3. 业务状态流转（草稿/提交/取消）与会计/库存影响路径。
- 4. 启动与会话增强：boot、notifications、filters。

### Phase 4：核心链路实战解剖（按单据场景）
输出目标：你能端到端调试一条业务链路。
- 1. 例：Purchase Invoice 从前端保存到 GL/Stock 影响。
- 2. 例：Sales Order -> Delivery Note -> Sales Invoice 串联。
- 3. 例：Item/Batch/Serial/库存重算链路。

### Phase 5：二开落地点与扩展策略
输出目标：你能稳定做二开并降低升级冲突。
- 1. 最小侵入扩展点（custom app + hooks + override_doctype_class + whitelisted API）。
- 2. Schema 变更与 patch/migration 策略。
- 3. 测试分层（单元/集成/E2E）和回归策略。

---

## 2. Phase 1 正文：顶层到中层全景

## 2.1 系统运行架构（容器/进程层）
依据 `compose.yaml`，系统由以下核心服务构成：
- `frontend`：Nginx 反向代理与静态资源服务，转发到 `backend:8000` 和 `websocket:9000`。
- `backend`：Python 应用进程，承载 Frappe/ERPNext Web 与 API 请求。
- `websocket`：Node 进程运行 `socketio.js`，承载实时消息。
- `queue-short` / `queue-long`：Bench worker 消费异步任务队列。
- `scheduler`：Bench 调度器触发定时任务。
- `configurator`：启动前把数据库、Redis、socket 配置写入站点配置。

结论：
- 请求通道与异步通道是分离的。
- 线上故障定位必须先判定是“同步请求链路”还是“队列任务链路”。

## 2.2 应用装配关系（框架与业务）

### 2.2.1 Frappe 负责“平台能力”
在 `frappe/hooks.py` 中可看到：
- 通用资源注入（`app_include_js/css`）。
- 核心权限规则（`has_permission` / `permission_query_conditions`）。
- 全局文档事件（`doc_events`）。
- 调度任务（`scheduler_events`）。

### 2.2.2 ERPNext 负责“业务能力”
在 `erpnext/hooks.py` 中可看到：
- 业务侧资源与前端逻辑注入。
- `override_doctype_class` 等扩展点。
- setup wizard、boot、notifications、portal route 等业务增强。

### 2.2.3 模块清单是系统边界
- Frappe 模块：`Core, Website, Workflow, Email, Desk...`
- ERPNext 模块：`Accounts, Stock, Buying, Selling, Manufacturing...`

这决定了源码导航策略：
- 涉及权限/框架行为先看 Frappe。
- 涉及财务库存业务再进 ERPNext。

## 2.3 请求主链（HTTP -> Frappe -> ERPNext）

入口在 `frappe/app.py` 的 `application(request)`：
- 初始化请求上下文：`init_request`。
- 鉴权：`validate_auth`。
- 分流：
  - `frappe.form_dict.cmd` -> 旧 RPC 入口 `frappe.handler.handle()`。
  - `/api/*` -> `frappe.api.handle(request)`。
  - `/backups` / `/private/files` -> 专用下载处理。
  - 普通 GET/HEAD/POST -> 网站/Desk 响应 `get_response()`。
- 请求结束：
  - 成功后 `sync_database` 做提交/回滚控制。
  - finally 中处理 `after_request hooks`、请求日志、响应加工。

核心理解：
- `app.py` 是“总闸门”，做统一初始化、分流、事务收口。
- 具体业务执行不在这里，而在 `api/handler/document controller` 等下游层。

## 2.4 API/RPC 执行模型

### 2.4.1 REST API (`frappe/api/__init__.py`)
- `/api/v1` 与 `/api/v2` 通过 URL Map 路由到不同规则集。
- 支持：
  - `/api/method/{method}` 调白名单方法。
  - `/api/resource/{doctype}` 做资源增删改查。
- `handle()` 最终把返回值统一放入 `frappe.response` 再构建 JSON 响应。

### 2.4.2 旧式 RPC (`frappe/handler.py`)
- 从 `cmd` 取方法名，走 `execute_cmd`。
- 做 override、server script、白名单校验、HTTP method 校验。
- 通过 `frappe.call` 动态执行。

核心理解：
- 新代码优先 REST 路径。
- RPC 仍大量存在于历史与兼容场景，二开时需要识别两种入口并存。

## 2.5 文档对象模型（你打开的核心文件主线）

### 2.5.1 `create_new.py`：新文档模板与默认值系统
`get_new_doc()` 流程：
- 首次按 doctype 构建模板并缓存在 `frappe.local.new_doc_templates`。
- 深拷贝模板避免并发污染。
- 结合用户默认值、权限范围、动态默认规则补全字段。

意义：
- “新建单据默认值为什么这样出现”要先看这里，不要直接猜前端。

### 2.5.2 `base_document.py`：文档底座与控制器解析
关键点：
- `get_controller(doctype)`：把 DocType 映射到 Python 控制器类。
- 支持 `override_doctype_class`，允许应用层替换控制器。
- `BaseDocument` 处理字段读写、子表装配、元信息访问等共性能力。

意义：
- 这是 DocType 动态多态的核心。
- 二开时“改哪个类会生效”本质由 controller 解析路径决定。

### 2.5.3 `document.py`：运行态 Document 对象
关键行为：
- `get_doc` 根据参数形态创建或加载文档。
- `Document.__init__` 支持按 `(doctype, name)` 从库加载或按 dict 创建。
- `load_from_db()` 同步主表与子表，构成完整文档树。
- `has_permission/check_permission` 与权限系统耦合。

意义：
- 几乎所有业务单据都通过该模型完成“对象化 + 生命周期动作”。

## 2.6 数据库抽象层（`database.py` + `db_manager.py`）

### 2.6.1 `database.py`：统一 SQL 接口
`Database.sql()` 负责：
- SQL 执行与参数绑定。
- 事务状态检查与写入计数控制。
- 常见错误映射（死锁、超时、只读模式等）。
- 返回结果格式转换（tuple/list/dict/pluck/iterator）。

这层把业务代码与具体数据库驱动细节隔离开。

### 2.6.2 `db_manager.py`：数据库管理动作
`DbManager` 偏运维管理功能：
- 创建/删除库和用户。
- 授权、刷新权限。
- SQL dump 恢复（支持 gz，兼容语句过滤）。

这不是请求主链核心，但对部署/备份/恢复非常关键。

## 2.7 Hook 驱动架构（系统“插件总线”）

在 Frappe/ERPNext 中，`hooks.py` 是最重要的装配中心：
- 前端资源注入。
- DocType 事件绑定（`doc_events`）。
- 定时任务调度（`scheduler_events`）。
- 权限条件与方法覆写。
- 网站路由与 portal 菜单。

核心理解：
- Hook 是框架级依赖注入，不只是配置文件。
- 很多“看起来莫名其妙自动触发”的行为，本质都是 Hook 注册的回调。

---

## 3. 当前阶段结论（你应先掌握的 6 条）
- 1. `frappe/app.py` 是统一请求总入口，负责上下文、鉴权、分流、事务收口。
- 2. API 主链有 REST 与 RPC 双路径并存。
- 3. DocType 不是静态 ORM Model，而是动态控制器加载体系。
- 4. `BaseDocument -> Document -> 业务控制器` 是对象行为分层主线。
- 5. `frappe.db` 的 `Database.sql` 是所有数据操作的基础落点。
- 6. `hooks.py` 决定系统如何把框架能力和 ERP 业务拼装起来。

## 4. 下一阶段（Phase 2）执行方式
下一轮我会按“从框架内核到业务边界”的顺序继续写，聚焦：
- Meta/DocType 的缓存与同步。
- 文档生命周期完整时序图（validate/before_save/on_update/on_submit...）。
- 权限判断链路（含 query condition 与 user permission 交互）。
- 队列与调度如何触发 ERPNext 业务任务。

届时会继续补在同一份文档中，保持单文档持续演进。
