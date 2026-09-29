# 签名历史版本（order_signature）改动说明

> 用途：记录「行前告知书电子签名改为留存历史版本」这次改动的全部内容，供部署到阿里云 Docker 环境时对照执行。
> 改动完成日期：2026-09-29

---

## 1. 需求背景

- 原逻辑：`orders.signature_url` 只保存**最新一次**签署的签名图 URL，每次签署直接覆盖，历史签名丢失。
- 目标：**每次签署都留存一条历史记录**，同时**不改变任何写入接口**（请求路径、请求体、响应结构完全不变）。
- 约定：`orders.signature_url` 作为「最新版本」冗余字段继续保留并同步更新，这样所有既有读取接口无需改动。

---

## 2. 代码改动清单

### 新增文件

| 文件 | 说明 |
|---|---|
| `app/models/order.py` 中的 `OrderSignature` | 新表模型（见第 3 节） |
| `app/services/order_signature.py` | `record_signature(db, order, signature_url) -> int`：取该订单 `max(version)+1` 追加一条历史，同时把 `order.signature_url` 置为最新值，最后 `db.flush()`。**不负责 commit**，由调用方提交 |
| `alembic/versions/005_order_signature_history.py` | 建表 + 把存量 `orders.signature_url` 回填为 `version=1` |

### 修改文件

| 文件 | 改动 |
|---|---|
| `app/models/order.py:1` | import 增加 `UniqueConstraint` |
| `app/models/order.py:31` | 新增 `OrderSignature` 模型 |
| `app/api/stream/actions.py:108` | 签署接口 `save_order_signature` 内部由 `order.signature_url = str(...)` 改为 `record_signature(db, order, str(...))`，**接口签名与响应体未变** |
| `app/api/stream/actions.py:114` | 新增历史查询接口（用户端） |
| `app/api/admin/order.py:16` | import `OrderSignature`、`record_signature` |
| `app/api/admin/order.py:157` | 新增历史查询接口（管理端） |
| `app/api/admin/order.py:587` | `POST /updateOrder` 先 `body.pop("signature_url")`，避免通用 `setattr` 直接覆盖该字段导致丢版本，改为走 `record_signature` |
| `app/api/payment/wechat.py:100` | `POST /prepay` 仍接受 `signature_url` 参数（接口不变），改为建单后调 `record_signature` 记一条 `version=1` |

### 管理后台前端（独立项目 `../研学小程序-管理后台前端代码/后台vue`）

| 文件 | 改动 |
|---|---|
| `src/api/order.js` | 新增 `getOrderSignatures(orderCode)` → `GET /basic/orders/{orderCode}/signatures` |
| `src/views/order/index.vue` | 订单展开区「行前告知书签名」旁新增**签名历史**按钮；新增弹窗（版本 / 是否最新 / 签署时间 / 缩略图 / 放大预览），复用已有的 `previewSignature` 大图预览 |

> 本仓库（后端 py 目录）不含该前端，部署阿里云时前端需单独构建发布。

---

## 3. 数据库变更

### 3.1 新表 `order_signature`

```sql
CREATE TABLE `order_signature` (
  `id` int NOT NULL AUTO_INCREMENT,
  `order_id` int NOT NULL COMMENT '订单id',
  `version` int NOT NULL COMMENT '签名版本号,从1开始递增',
  `signature_url` varchar(2083) NOT NULL COMMENT '行前告知书电子签名图片URL',
  `create_time` datetime DEFAULT CURRENT_TIMESTAMP COMMENT '签署时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_order_signature_order_version` (`order_id`,`version`),
  CONSTRAINT `order_signature_ibfk_1` FOREIGN KEY (`order_id`) REFERENCES `orders`(`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

约束说明：`(order_id, version)` 唯一，保证同一订单版本号不重复；每次签署 `version = max(version)+1`。

### 3.2 存量数据回填（每个有签名的订单补一条 version=1）

```sql
INSERT INTO order_signature (order_id, version, signature_url)
SELECT o.id, 1, o.signature_url
FROM orders o
LEFT JOIN order_signature s ON s.order_id = o.id
WHERE o.signature_url IS NOT NULL
  AND o.signature_url <> ''
  AND s.id IS NULL;
```

### 3.3 顺带补跑的 004（`course.name` 加宽）

本次在开发机上执行时发现 004 从未跑过，与 005 一起补了：

```sql
ALTER TABLE course MODIFY name VARCHAR(100) NOT NULL;
```

（该列当前无 COMMENT，不要在 ALTER 里加 COMMENT，否则会写入新注释。）

### 3.4 迁移版本历史关系

```
001 -> 002 -> 003 -> 004 -> 005(head)
```

- `003`：建 `cloth_size` / `cloth_size_picture` / `pre_trip_notice` / `service_agreement`，加 `orders.signature_url`、`students.weight`、`students.health_desc`
- `004`：`course.name` varchar(40) → varchar(100)
- `005`：本次改动（建表 + 回填）

---

## 4. API 变更

### 4.1 未变更（重点：前端无需改）

| 方法 | 路径 | 行为 |
|---|---|---|
| POST | `/api/info/order/{code}/signature` | 入参仍为 `{"signature_url": "..."}`，响应仍为 `{"code", "signature_url"}`；区别是现在会**追加**一条历史而非覆盖 |
| POST | `/api/payment/prepay` | 入参 `signature_url` 保留，仍写入订单 |
| GET | `/api/info/order` | 列表仍返回 `signature_url`（最新版） |
| GET | `/api/info/order/{code}` | 详情仍返回整个 `order`，含 `signature_url`（最新版） |
| GET | `/api/basic/orders` 系列 | 管理端仍返回 `Orders` 实体，含 `signature_url` |

### 4.2 新增

**用户端**（需登录，校验 `order.user_id == current_user.id`）

```
GET /api/info/order/{code}/signatures
```

返回按 `version` 倒序的历史数组：

```json
{
  "code": 200,
  "message": "查询成功",
  "data": [
    {"id": 1, "order_id": 38, "version": 2,
     "signature_url": "/files/xxx", "create_time": "2026-09-29T15:54:09"},
    {"id": 0, "order_id": 38, "version": 1,
     "signature_url": "/files/yyy", "create_time": "2026-09-29T10:12:00"}
  ]
}
```

**管理端**（SUPER_ADMIN / ADMIN）

```
GET /api/basic/orders/{order_code}/signatures
```

响应结构同上（message 为「请求成功」）。订单不存在返回 404。

---

## 5. 阿里云 Docker 部署步骤

compose 结构与开发机一致：`app` + `db`（`research_mysql`），`./app` 与 `./alembic` 挂载进容器，`DATABASE_URL` 由 compose 注入 `db:3306`。

### 5.1 同步代码

同步第 2 节列出的 **6 个文件**（4 改 + 2 新）：

- 修改：`app/models/order.py`、`app/api/stream/actions.py`、`app/api/admin/order.py`、`app/api/payment/wechat.py`
- 新增：`app/services/order_signature.py`、`alembic/versions/005_order_signature_history.py`

前两个（`app/models/order.py`、`app/services/order_signature.py`）是**必须**同步的，否则签署/查询接口会 500。

### 5.2 迁移前检查（重要：先判断 alembic 版本是否漂移）

开发机上就出现过 `alembic_version=002` 但 003 的表已经手工建好的情况，直接 `upgrade head` 会因「表已存在」失败。上阿里云先跑：

```bash
docker compose exec app alembic current
```

再对照实际表结构：

```bash
docker compose exec db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" research_system_py -e "
SELECT version_num FROM alembic_version;
SELECT COUNT(*) AS has_003_tables FROM information_schema.tables
 WHERE table_schema=DATABASE() AND table_name=\"pre_trip_notice\";
SELECT column_type FROM information_schema.columns
 WHERE table_schema=DATABASE() AND table_name=\"course\" AND column_name=\"name\";
SELECT COUNT(*) AS has_order_signature FROM information_schema.tables
 WHERE table_schema=DATABASE() AND table_name=\"order_signature\";"
'
```

按结果决策：

| alembic_version | pre_trip_notice 是否存在 | course.name | 执行 |
|---|---|---|---|
| 空 / 无 alembic_version 表 | 不存在 | varchar(40) | 全新库 → 直接 `alembic upgrade head`（跑 001~005） |
| 002 | 存在 | varchar(40) | **版本漂移** → 先 `alembic stamp 003` 再 `alembic upgrade head` |
| 002 | 不存在 | varchar(40) | 版本正常 → 直接 `alembic upgrade head` |
| 003 | — | varchar(40) | 直接 `alembic upgrade head`（跑 004+005） |
| 004 | — | varchar(100) | 直接 `alembic upgrade head`（只跑 005） |
| 005 | — | varchar(100) | 已完成，无需操作 |

### 5.3 执行迁移

```bash
# 备份受影响的两张表（004 改 course，005 读 orders）
docker compose exec db sh -c 'mysqldump -uroot -p"$MYSQL_ROOT_PASSWORD" --single-transaction --no-tablespaces research_system_py course orders' > pre_migrate_course_orders.sql

docker compose exec app alembic upgrade head
```

如果漂移需要先 stamp：

```bash
docker compose exec app alembic stamp 003
docker compose exec app alembic upgrade head
```

> 迁移在容器里执行即可：`alembic/` 和 `alembic.ini` 已挂载，`DATABASE_URL` 环境变量由 `env.py` 读取。
> 若容器内 alembic 因 `.env` 报 `Extra inputs are not permitted`（pydantic-settings 严格校验 `RELOAD`），见第 7 节。

**不走 alembic 的话**，直接执行 3.1 + 3.2 + 3.3 的 SQL，然后把版本写到位：

```bash
docker compose exec db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" research_system_py -e "UPDATE alembic_version SET version_num=\"005\";"'
```

（没有 `alembic_version` 表时先 `CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL PRIMARY KEY);` 并插入 `005`。）

### 5.4 重启应用

**容器挂载了 `./app` 但 `RELOAD=0`（默认），不会热更新，必须重启：**

```bash
docker compose restart app
# 或改动较多时
docker compose up -d --force-recreate app
```

**注意：`restart` 只重启进程，不会重新读取 `docker-compose.yml`。** 如果目标环境的容器是在 compose 加入 `./app`、`./alembic`、`./alembic.ini` 这几个挂载**之前**创建的，`restart` 后跑的仍是镜像里烧进去的旧代码（现象：新接口 404、容器内 `alembic current` 报 `Can't locate revision identified by '005'`）。这种情况必须用 `up -d --force-recreate app` 重建容器，重建后确认：

```bash
docker inspect research_api --format '{{range .Mounts}}{{.Source}} => {{.Destination}}{{println}}{{end}}'
# 应看到 .../py/app => /app/app、.../py/alembic => /app/alembic、.../py/alembic.ini => /app/alembic.ini
```

### 5.5 回滚

```bash
# 代码回滚：把文件还原后 restart app
docker compose restart app

# 数据回滚到迁移前备份（dump 含 DROP TABLE，备份时间点之后 course/orders 的变更会一并丢失）
docker compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" research_system_py' < pre_migrate_course_orders.sql
docker compose exec db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" research_system_py -e "DROP TABLE IF EXISTS order_signature;"'
docker compose exec app alembic stamp 003   # 撤销 004/005 的版本号（004 的列宽保留即可，无所谓）
```

---

## 6. 部署后验证清单

```bash
# 1. 迁移状态
docker compose exec app alembic current        # 期望 005

# 2. 新表存在且有回填数据
docker compose exec db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" research_system_py -e "SELECT * FROM order_signature;"'

# 3. 路由已注册
docker compose exec app python -c "from app.main import app; print([p for p in app.openapi()['paths'] if 'signature' in p])"
```

期望输出 3 条：

```
/api/basic/orders/{order_code}/signatures
/api/info/order/{code}/signature          <- 旧的，路径未变
/api/info/order/{code}/signatures
```

业务验证：

1. 小程序对同一订单连续签署 2 次，返回体与改动前一致；
2. `GET /api/info/order/{code}/signatures` 能看到 version=2、version=1 两条；
3. `GET /api/info/order/{code}` 的 `signature_url` 为最新一次的值；
4. 换个用户调历史接口应返回 403；
5. 管理端订单详情能取到历史记录。

---

## 7. 已知注意事项 / 遗留问题

1. **容器不热更新**：`docker-compose.yml` 里 `RELOAD` 默认 0，改代码后必须 `docker compose restart app`。
2. **`.env` 里的 `RELOAD=0` 会导致本机报错**：`pydantic_settings.ValidationError: reload Extra inputs are not permitted`。pydantic-settings 2.3.4（requirements 锁定版本，容器内）容忍，本机装的 2.14+ 严格禁止。若在宿主机直接跑 `uvicorn` / `alembic`，需要删掉 `.env` 的 `RELOAD` 行，或给 `Settings` 增加 `RELOAD` 字段。容器内执行 alembic 不受影响。
3. **alembic 版本漂移的通用检查法**见 5.2，历史上开发机出现过 `alembic_version=002` 但 003 表已建的情况，务必先检查再 `upgrade`。
4. **重复提交同一张签名图也会新增一个版本**（当前未做去重），这是刻意的 append-only 行为；如果需要「与最新一条相同则跳过」，改 `app/services/order_signature.py` 即可。
5. **管理端 `exportTable?table=orders`** 会导出 `signature_url`（仅最新版），历史版本目前只能通过新增的两个接口取。
