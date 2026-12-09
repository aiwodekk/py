# Alembic 迁移执行手册（含 006 user.mobile 唯一索引）

## 1. 适用范围
- 项目：`D:\项目\有方青少\py`（FastAPI + SQLAlchemy + Alembic + MySQL）
- 当前迁移链：`001 -> 002 -> 003 -> 004 -> 005 -> 006`
- 本次重点：`alembic/versions/006_unique_user_mobile.py`
  - 变更：给 `user.mobile` 创建唯一索引 `uq_user_mobile`
  - 风险：若历史数据存在重复手机号（同一密文重复），迁移会失败

## 2. 执行前结论（先看）
- **必须先做存量重复手机号排查与处理，再执行 006。**
- 生产环境建议“停写/低峰执行”，至少确保绑定手机号、登录注册入口暂停，避免迁移中产生新重复。
- 迁移前务必备份数据库。

## 3. 环境与配置说明

### 3.1 Alembic 配置
- `alembic.ini` 默认：`mysql+pymysql://root:saniter@localhost:3306/research_system_py?charset=utf8mb4`
- `alembic/env.py` 支持环境变量覆盖：若设置了 `DATABASE_URL`，优先使用 `DATABASE_URL`。
- `docker-compose.yml` 中应用容器使用：
  - `mysql+pymysql://root:${MYSQL_ROOT_PASSWORD:-saniter}@db:3306/research_system_py?charset=utf8mb4`

### 3.2 目录/容器
- 后端源码目录：`D:\项目\有方青少\py`
- Docker 服务：`research_api`（应用）、`research_mysql`（MySQL）
- MySQL 对外端口：`3307 -> 3306`（容器内仍是 3306）

## 4. 执行前准备

### 4.1 备份（必须）
任选一种方式（按实际环境）：

**方式 A：宿主机有 mysqldump**
```powershell
cd D:\项目\有方青少\py
$ts = Get-Date -Format "yyyyMMdd_HHmmss"
mysqldump -h 127.0.0.1 -P 3307 -u root -p research_system_py > ".\backup_research_system_py_$ts.sql"
```

**方式 B：在 MySQL 容器内导出**
```powershell
cd D:\项目\有方青少\py
$ts = Get-Date -Format "yyyyMMdd_HHmmss"
docker exec research_mysql sh -c "mysqldump -uroot -p`$MYSQL_ROOT_PASSWORD research_system_py" > ".\backup_research_system_py_$ts.sql"
```

> 恢复示例（谨慎执行）：`mysql -h 127.0.0.1 -P 3307 -u root -p research_system_py < backup_xxx.sql`

### 4.2 确认当前迁移版本
**本地虚拟环境（推荐在项目根目录）**
```powershell
cd D:\项目\有方青少\py
alembic current
alembic heads
alembic history --verbose
```

**Docker 容器内执行（与线上容器环境一致）**
```powershell
cd D:\项目\有方青少\py
docker exec -it research_api alembic current
docker exec -it research_api alembic heads
```

期望结果：
- `heads` 包含 `006`
- `current` 若是 `005`，则本次只需升级到 `006`

## 5. 存量数据排查（006 前置必须）

> 说明：系统中手机号为 AES 确定性加密存储，同一明文手机号会得到相同密文，因此可直接按 `user.mobile` 分组查重。

### 5.1 查重复手机号（必须执行）
```sql
SELECT mobile, COUNT(*) AS cnt, GROUP_CONCAT(id ORDER BY id) AS user_ids
FROM user
WHERE mobile IS NOT NULL AND mobile <> ''
GROUP BY mobile
HAVING COUNT(*) > 1;
```

### 5.2 查看重复明细（用于人工判定主账号）
```sql
SELECT id, openid, mobile, username, nick_name, role, status, login_method, create_time, last_login_time
FROM user
WHERE mobile IN (
  SELECT mobile FROM user
  WHERE mobile IS NOT NULL AND mobile <> ''
  GROUP BY mobile
  HAVING COUNT(*) > 1
)
ORDER BY mobile, id;
```

### 5.3 判定建议（人工确认后再改数据）
- 优先保留：有有效 `openid`、`status=0` 正常、最近有 `last_login_time`/业务数据关联更多的账号。
- 其余账号不要直接物理删除，优先做“解绑手机号”或按业务规则合并。
- 若只是为了放行 006，可先将重复账号中的多余 `mobile` 置空（保留一条），示例：

```sql
-- 示例：保留 user_id=100 的手机号，清空 user_id=101 的重复手机号（先备份！）
UPDATE `user` SET mobile = NULL WHERE id = 101;
```

### 5.4 清理后复查（必须为 0 行）
```sql
SELECT mobile, COUNT(*) AS cnt
FROM user
WHERE mobile IS NOT NULL AND mobile <> ''
GROUP BY mobile
HAVING COUNT(*) > 1;
```

## 6. 执行迁移（006）

### 6.1 本地环境执行（连接 `alembic.ini` / 或 `DATABASE_URL`）
```powershell
cd D:\项目\有方青少\py
$env:DATABASE_URL="mysql+pymysql://root:saniter@127.0.0.1:3307/research_system_py?charset=utf8mb4"  # 按实际修改
alembic upgrade head
alembic current
```

### 6.2 Docker 环境执行（推荐与部署环境一致）
```powershell
cd D:\项目\有方青少\py
docker exec -it research_api alembic upgrade head
docker exec -it research_api alembic current
```

期望结果：
- `alembic current` 显示 `006 (head)`（或等效 head）
- 无报错

### 6.3 仅升级到 006（可选）
```powershell
alembic upgrade 006
```

## 7. 迁移后验证

### 7.1 版本与索引验证
```sql
-- 确认 alembic 版本
SELECT version_num FROM alembic_version;

-- 确认唯一索引存在
SHOW INDEX FROM `user` WHERE Key_name = 'uq_user_mobile';
```

期望：
- `alembic_version.version_num = '006'`
- `uq_user_mobile` 存在且 `Non_unique = 0`

### 7.2 业务冒烟（建议）
1. 小程序微信登录正常。
2. 绑定手机号成功（首次）。
3. 同一手机号再次绑定同一账号（应幂等成功）。
4. 同一手机号绑定到另一个账号（应失败并提示“已绑定其他账号”）。
5. 登录过期后请求接口，前端自动清登录态。

## 8. 回滚方案

### 8.1 代码/Schema 回滚（仅 006）
```powershell
cd D:\项目\有方青少\py
alembic downgrade 005
alembic current
```

Docker 环境：
```powershell
docker exec -it research_api alembic downgrade 005
docker exec -it research_api alembic current
```

回滚效果：
- 删除 `user.mobile` 的唯一索引 `uq_user_mobile`
- 不会恢复被人工清理/合并过的历史数据

### 8.2 数据回滚（异常时）
- 使用第 4.1 步备份 SQL 恢复（会回滚数据与结构到备份时点，需谨慎评估影响）。

## 9. 常见问题

### 9.1 `alembic upgrade head` 报重复键/唯一索引创建失败
- 原因：`user.mobile` 存量重复数据未清理。
- 处理：回到第 5 节，完成查重与清理后重试。

### 9.2 本地执行连不上数据库
- 检查 `DATABASE_URL` / `alembic.ini`。
- Docker MySQL 对宿主机端口是 `3307`，容器内是 `3306`。

### 9.3 容器内执行报 `alembic: not found`
- 进入容器确认依赖与路径：`docker exec -it research_api sh`
- 在容器内使用项目环境中的 `alembic`（或先安装依赖）。

## 10. 本次发布建议顺序
1. 备份数据库
2. 停止手机号绑定/登录高峰流量（或短暂停写）
3. 查重并清理重复手机号（复查 0 行）
4. 执行 `alembic upgrade head`
5. 重启/确认后端版本已加载新代码
6. 冒烟验证（登录、绑定手机号、过期态）
