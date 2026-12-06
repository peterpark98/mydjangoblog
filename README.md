# MyDjangoBlog

基于 **Django 5.2** 的个人博客系统，支持富文本写作、代码高亮、专栏分类、多级评论、站内通知与后台内容管理。

## 环境要求

- Python `3.10+`
- pip / venv

---

## 本地快速启动（开发环境）

```bash
# 1. 克隆仓库并进入项目目录
git clone <your-repo-url>
cd mydjangoblog

# 2. 创建并激活虚拟环境
python3 -m venv venv
source venv/bin/activate        # Linux / macOS
# venv\Scripts\activate         # Windows

# 3. 安装依赖
pip install -r requirements.txt

# 4. 初始化环境变量配置（可选，默认即支持本地开发运行）
cp .env.example .env

# 5. 执行数据库迁移
python manage.py migrate

# 6. 创建管理员账号
python manage.py createsuperuser

# 7. 启动开发服务器
python manage.py runserver 127.0.0.1:8000
```

启动后即可在浏览器访问：

- **博客前台**：`http://127.0.0.1:8000/`
- **管理后台**：`http://127.0.0.1:8000/admin/`

---

## 环境变量说明（`.env`）

项目根目录下的 `.env` 文件会在启动时自动加载：

| 变量名 | 默认值 | 说明 |
| :--- | :--- | :--- |
| `DJANGO_SECRET_KEY` | 开发内置密钥 | **生产环境必填**，可通过下方命令生成随机高强度密钥 |
| `DJANGO_DEBUG` | `True` | 开发环境设为 `True`，生产环境务必设为 `False` |
| `DJANGO_ALLOWED_HOSTS` | `127.0.0.1,localhost` | 允许访问的域名或服务器 IP，多个值以英文逗号分隔 |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | 空 | 生产环境绑定 HTTPS 域名时填写，例如 `https://blog.example.com` |
| `DJANGO_EMAIL_BACKEND` | `...console.EmailBackend` | 生产环境使用密码找回邮件时改为 `django.core.mail.backends.smtp.EmailBackend` |
| `DJANGO_DEFAULT_FROM_EMAIL` | `noreply@mydjangoblog.local` | 系统发件人邮箱地址 |
| `DJANGO_EMAIL_HOST` | 空 | SMTP 服务器地址（如 `smtp.qq.com`、`smtp.gmail.com`） |
| `DJANGO_EMAIL_PORT` | `587` | SMTP 端口（TLS 常用 `587`，SSL 常用 `465`） |
| `DJANGO_EMAIL_USE_TLS` | `True` | 是否启用 STARTTLS |
| `DJANGO_EMAIL_USE_SSL` | `False` | 是否启用隐式 SSL（与 `USE_TLS` 二选一） |
| `DJANGO_EMAIL_HOST_USER` | 空 | SMTP 登录账号 |
| `DJANGO_EMAIL_HOST_PASSWORD` | 空 | SMTP 授权码或密码 |

---

## 生产环境部署指南（Linux + Gunicorn + Nginx）

### 1. 准备代码与运行环境

```bash
cd /srv/mydjangoblog
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt gunicorn
```

### 2. 配置生产环境变量

生成随机密钥并写入 `/srv/mydjangoblog/.env`：

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

`.env` 生产配置示例：

```ini
DJANGO_SECRET_KEY=替换为上方生成的随机密钥
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=blog.example.com,www.blog.example.com
DJANGO_CSRF_TRUSTED_ORIGINS=https://blog.example.com,https://www.blog.example.com
```

### 3. 迁移数据库与收集静态文件

```bash
source venv/bin/activate
python manage.py migrate
python manage.py collectstatic --no-input
python manage.py createsuperuser
```

> 确保运行 Gunicorn 的系统用户对项目目录、`db.sqlite3` 以及 `media/` 目录拥有读写权限。

### 4. 配置 systemd 守护进程

创建 `/etc/systemd/system/mydjangoblog.service`：

```ini
[Unit]
Description=Gunicorn daemon for MyDjangoBlog
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/srv/mydjangoblog
ExecStart=/srv/mydjangoblog/venv/bin/gunicorn \
    --workers 3 \
    --bind unix:/run/mydjangoblog.sock \
    myblog.wsgi:application
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

启动并设置开机自启：

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now mydjangoblog
```

### 5. 配置 Nginx 反向代理

创建 `/etc/nginx/sites-available/mydjangoblog` 并软链接至 `sites-enabled`：

```nginx
server {
    listen 80;
    server_name blog.example.com;
    client_max_body_size 12M;

    location /static/ {
        alias /srv/mydjangoblog/staticfiles/;
        expires 30d;
        access_log off;
    }

    location /media/ {
        alias /srv/mydjangoblog/media/;
        expires 7d;
    }

    location / {
        proxy_set_header Host $http_host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_pass http://unix:/run/mydjangoblog.sock;
    }
}
```

重载 Nginx（建议配合 Certbot 启用 HTTPS）：

```bash
sudo nginx -t && sudo systemctl reload nginx
```

---

## 常用运维与测试命令

```bash
# 运行自动化测试套件
python manage.py test

# 检查未被引用的孤儿媒体文件（仅预览，不删除）
python manage.py cleanup_files --dry-run

# 清理未被引用的孤儿媒体文件
python manage.py cleanup_files
```
