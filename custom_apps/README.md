# 自定义应用目录

这个目录用于存放您的自定义 Frappe 应用。

## 创建新应用

在开发容器中运行：

```bash
# 进入开发容器
docker exec -it frappe-dev-backend bash

# 创建新应用
bench new-app my_custom_app

# 安装到站点
bench --site dev.frontend install-app my_custom_app
```

## 目录结构

```
custom_apps/
├── my_custom_app/          # 您的自定义应用
│   ├── hooks.py
│   ├── my_custom_app/
│   │   ├── my_module/
│   │   └── public/
│   └── setup.py
└── README.md
```

## 热重载说明

- 修改 `.py` 文件会自动触发后端重启
- 修改 `.js` 文件需要运行 `bench build` 或启用 watch 模式
- 修改 `.json` DocType 定义后需要刷新浏览器
