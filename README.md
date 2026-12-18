# 宿舍电费管理系统（Django 3.1.7 + Xadmin）

Python 程序设计课程设计作品。模拟学生公寓的电费管理业务流程：公寓楼、宿管员、宿舍（电表、照片）、住宿学生、电价方案、电费账单、缴费记录、抄表催缴任务、通知公告。

## 一、运行环境

- Python 3.8（`conda activate djangoproj`，推荐；工作区的 `python38` 环境也可用）
- Django 3.1.7
- Xadmin 0.6.1（已按 Django 3.1 兼容性要求打过补丁）
- Pillow（ImageField 需要）
- SQLite（默认数据库）

## 二、启动方式

```powershell
conda activate djangoproj
cd C:\Users\95661\Documents\deepseek-harness\default-workspace\dorm_electricity
python manage.py migrate
python manage.py seed_data      # 初始化演示数据（可重复执行）
python manage.py runserver 0.0.0.0:8000 --insecure
```

浏览器访问：<http://127.0.0.1:8000/xadmin/>

演示账号：`admin` / `admin123456`

> 默认 `DEBUG=False`；本地开发如需调试信息，可先执行 `$env:DJANGO_DEBUG="1"`。使用 `--insecure` 是为了在关闭 DEBUG 时仍能提供静态文件和上传图片，仅用于课程演示服务器。

### 局域网访问

系统已监听所有网卡的 `8000` 端口，同一局域网/校园网内的设备可通过本机局域网 IP 访问，例如：

<http://172.25.132.136:8000/>

（本机 IP 可能随网络变化，可在命令行执行 `ipconfig` 查看当前 IPv4 地址。）

如果其他设备无法打开，请在 Windows 防火墙中允许 Python 或 TCP 8000 端口入站；管理员 PowerShell 可执行：

```powershell
netsh advfirewall firewall add rule name="Dorm Electricity System 8000" dir=in action=allow protocol=TCP localport=8000
```

### 外网访问

已通过 localtunnel 内网穿透提供临时公网地址：

<https://eighty-dragons-pick.loca.lt/>

隧道客户端命令（在工作区目录执行，需保持运行）：

```powershell
node "C:\Users\95661\Documents\deepseek-harness\default-workspace\.tools\node_modules\localtunnel\bin\lt.js" --port 8000
```

说明：

- 临时隧道地址在重启后可能变化，以命令输出的 `your url is:` 为准；
- 公网访问已关闭 DEBUG，但仍属于课程演示用途，后台演示密码 `admin123456` 上线前建议修改；
- 需要长期稳定地址时，建议部署到服务器并使用域名/HTTPS，而不是依赖临时隧道。

### Render 云端部署

项目根目录（`dorm_electricity`）已准备好 Render Blueprint：

- `Dockerfile`：基于 `python:3.8-slim`，安装 `requirements.txt`（含已内置的兼容版 `xadmin/`）
- `entrypoint.sh`：自动执行数据库迁移、收集静态文件、首次启动初始化演示数据，并用 Gunicorn 启动
- `render.yaml`：Free 计划、Docker 运行时、新加坡区域、健康检查 `/`
- `DJANGO_DATA_DIR=/var/data`：统一存放 SQLite 数据库和上传图片

部署步骤：

1. 在 GitHub 创建空仓库，将本目录作为仓库根目录推送（可执行 `git init && git add . && git commit -m "deploy dorm electricity system"`，再 `git push`）。
2. 打开 Render Dashboard → **New +** → **Blueprint** → 选择该仓库，Render 会读取 `render.yaml`。
3. 部署时会提示填写 `DJANGO_ADMIN_PASSWORD`，请输入自定义管理员密码（不要留空）。
4. 部署完成后访问 `https://<服务名>.onrender.com/`，后台入口为 `/xadmin/`，账号为 `admin`。

注意事项：

- **Free 计划的本地文件在重启、重新部署或空闲休眠（15 分钟无访问）后会丢失**，因此 SQLite 数据和上传图片不会跨重启保存；每次冷启动会自动重新初始化演示数据。
- 如果需要持久保存数据，需要在 Render 升级到付费 Starter 计划，并在 `render.yaml` 的 `services` 中把 `plan` 改为 `starter`，同时添加持久磁盘：

```yaml
    plan: starter
    disk:
      name: dorm-data
      mountPath: /var/data
      sizeGB: 1
```

  当前 `DJANGO_DATA_DIR` 已指向 `/var/data`，添加磁盘后数据库和图片会自动持久化。
- Free 服务空闲 15 分钟后会休眠，首次重新访问大约需要等待 1 分钟唤醒。

## 三、数据表设计（9 张表）

| 序号 | 通用模块类型 | 模型类 | 中文名称 | 主要字段与关联 |
|---|---|---|---|---|
| 1 | 基础维度表 | `Building` | 公寓楼 | `building_name`（唯一）、`address`、`floors`、`remark` |
| 2 | 主体信息表 | `Manager` | 宿管员 | `staff_no`（唯一）、`staff_name`、`gender`、`phone`；外键 `building` → 公寓楼 |
| 3 | 资源/物料表 | `DormRoom` | 宿舍 | `room_no`（唯一）、`meter_no`（唯一）、`floor`、`capacity`、`photo`（ImageField 图片上传）；外键 `building` → 公寓楼 |
| 4 | 主体信息表 | `Student` | 住宿学生 | `student_no`（唯一）、`name`、`gender`、`phone`、`major`、`is_living`；外键 `room` → 宿舍 |
| 5 | 业务规则表 | `PriceRule` | 电价方案 | `rule_name`（唯一）、`unit_price`、`effective_date`、`description`；外键 `manager` → 宿管员 |
| 6 | 核心业务单据表 | `Bill` | 电费账单 | `bill_no`（主键）、`cycle`、`last_reading`、`current_reading`、`usage`、`unit_price`、`amount`、`due_date`、`status`；外键 `room`、`price_rule`、`issued_by` |
| 7 | 状态跟踪表 | `PaymentRecord` | 缴费记录 | `payment_no`（主键）、`pay_time`、`amount`、`method`、`remark`；外键 `bill` → 账单、`operator` → 宿管员 |
| 8 | 关联调度表 | `ServiceTask` | 抄表催缴任务 | `task_no`（主键）、`task_type`、`plan_date`、`status`、`result`；同时外键 `bill`、`room`、`manager` |
| 9 | 通知公告表 | `Notice` | 通知公告 | `title`（唯一）、`contents`、`i_time`、`is_top`；外键 `manager` → 发布人 |

### 业务约束与自动计算

- `Bill`：保存时自动计算 `usage = current_reading - last_reading`，`unit_price` 取自 `PriceRule.unit_price`，`amount = usage × unit_price`；`current_reading` 不能小于 `last_reading`；同一宿舍同一计费周期唯一。
- `PaymentRecord`：缴费金额达到账单应缴金额后，自动将对应 `Bill.status` 置为“已缴费”。
- `DormRoom.photo`：自定义 `get_photo` 上传路径，文件保存到 `media/room_photos/`。

## 四、Xadmin 后台功能

- 9 个模型全部注册到 Xadmin（`electric/adminx.py`），支持增删改查；
- 每个模型配置了 `list_display`、`search_fields`、`list_filter`、`ordering`；
- 自定义登录页：继承 `LoginView`，标题“欢迎登录宿舍电费管理系统”；
- 自定义站点信息：继承 `CommAdminView`，浏览器标题“宿舍电费管理系统”，页脚“宿舍电费管理系统 · 课程设计作品”；
- 图片上传：`DormRoom` 的 `photo` 字段（`ImageField`），`settings.py` 配置 `MEDIA_URL`/`MEDIA_ROOT`，`urls.py` 挂载媒体文件路由。

## 五、演示业务流程（对应指导书 8.2 顺序）

1. 登录页（自定义标题）→ 首页（自定义站点标题/页脚）；
2. 公寓楼（基础维度表）增删改查；
3. 宿管员（主体表，外键选公寓楼）；
4. 宿舍（资源表，外键选公寓楼，上传宿舍照片，查看图片）；
5. 住宿学生（主体表，外键选宿舍）；
6. 电价方案（业务规则表，外键选制定人）；
7. 电费账单（新增时选宿舍、电价方案，填读数自动算电量与金额）；
8. 缴费记录（新增缴费后账单状态自动变为“已缴费”）；
9. 抄表催缴任务（同时选账单、宿舍、宿管员）；
10. 通知公告（发布人外键）；
11. 检索、过滤、排序演示（例如账单列表按状态过滤、搜索宿舍号）。

## 六、Xadmin 兼容性补丁说明

Xadmin 0.6.1 原始版本面向旧版 Django，本项目环境中的 xadmin 已做以下适配（记录于 `django_xadmin_demo/XADMIN_PATCHES.md`）：

- `django.utils.six`、`django.core.urlresolvers`、`pretty_name`、`python_2_unicode_compatible` 等旧 API 替换；
- 外键补充 `on_delete`，`Bookmark.user` 与迁移保持一致；
- `LoginView/LogoutView`、`Field.__init__`、`FieldDoesNotExist`、`QUERY_TERMS`、`MIDDLEWARE_CLASSES`、`Media.add_css` 等适配；
- Django 3.1 的 `Widget.render(renderer=...)` 参数兼容（日期、时间、图片、批量编辑等自定义控件）；
- 时间本地化：`USE_TZ=False` 时对 naive datetime 的 `localtime()` 做保护；
- `DateTime` 组合控件在 Django 3.1 下的渲染修正。

> 注意：`django_xadmin_demo` 与 `dorm_electricity` 两个项目共用同一套已打补丁的 xadmin 环境。重新安装 xadmin 时要使用同一套补丁。
