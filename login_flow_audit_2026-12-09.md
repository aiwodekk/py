# 登录功能排查报告（不含短信登录）

## 1. 排查范围
- 小程序登录链路（`uni.login` -> 后端微信登录 -> token -> 用户信息）
- 登录态校验/失效处理
- 登录后手机号绑定（微信手机号授权）
- 报名身份（学校/个人）选择与持久化
- 不包含：短信验证码登录/注册、密码登录/注册（接口仍在后端，但本次不作为主链路）

## 2. 结论
**主链路已可正常工作，但仍有 2 个中风险一致性问题，1 个发布前置风险。**

- 已修复并确认：微信登录建号/回登、首登并发幂等、手机号绑定不再拆号、401/403 前端假登录态、报名身份不入库。
- 仍需处理：`updateWx` 的“微信已被占用”预检查存在并发竞态；“禁用用户 token”在部分场景下仍可通过 `/api/auth/tokenCheck`（存在空格/解析差异风险，需按实际调用验证）。
- 发布前置：`alembic/versions/006_unique_user_mobile.py` 增加了 `user.mobile` 唯一索引，执行前必须清理存量重复手机号。

## 3. 已确认正常/已修复项

### 3.1 微信登录主链路（正常）
- 小程序仅使用微信登录：`youfangYX/composables/useAuth.js:47-75` 调 `uni.login({provider:'weixin'})`，再 `userStore.login(code)`。
- 前端登录调用：`youfangYX/store/user.js:30-47` -> `youfangYX/api/auth.js:3` `POST /api/auth/login/wx`；成功后保存 token/user_id 并拉取用户信息。
- 后端登录：`app/api/auth/login.py:20-26` -> `app/services/auth/auth_service.py:32-68`。
- 后端逻辑：按 `openid` 查用户；不存在创建；存在则复用；封禁用户拒绝；签发 JWT。
- 并发修复：`login_by_wx` 在创建时捕获 `IntegrityError` 后回查同一 `openid`，避免首登并发唯一键冲突（`app/services/auth/auth_service.py:48-61`）。

### 3.2 登录态获取与存储（正常）
- 登录成功后拉取 `/api/info/user`：`youfangYX/store/user.js:49-62`。
- 本地存储键：`access_token`、`user_id`、`userInfo`、`personalSchool`。
- 鉴权头：`youfangYX/utils/request.js:7-17` 自动带 `Authorization: Bearer <token>`。
- 后端用户信息接口：`app/api/stream/actions.py:20-31`（需 `get_current_user`）。

### 3.3 登录失效处理（已修复）
- 请求 401/403 时：清理 `access_token/user_id/userInfo/personalSchool`、提示重新登录、抛错（`youfangYX/utils/request.js:34-43`）。
- 上传 401/403 同样处理（`youfangYX/utils/request.js:71-80`）。
- 触发全局事件：`uni.$emit('auth-expired')`（`youfangYX/utils/request.js:38,76`）。
- App 监听并同步状态：`youfangYX/App.vue:5-30`，`onLaunch/onShow` 时若 storage token 已清则 `logout()`，避免“页面仍显示登录态”。

### 3.4 手机号绑定（已修复拆号风险）
- 小程序绑定入口：`youfangYX/pages/my/index.vue:26-28,185-200`，仅调用 `bindWxPhone(code)`。
- 后端原子绑定接口：`POST /api/actions/bindWxPhone`（`app/api/stream/actions.py:434-464`）
  - 服务端用微信 code 换手机号
  - 校验手机号是否已绑定其他用户
  - 当前用户已是同手机号则幂等返回
  - 写库并处理 `IntegrityError`
- 旧接口已收口：`/actions/updateMobile`、`/actions/updateUserMobile` 返回错误提示改走微信授权绑定（`app/api/stream/actions.py:290-308,401-408`）。

### 3.5 报名身份（学校/个人）持久化（已修复）
- 前端选择后写本地并同步后端：`youfangYX/composables/useAuth.js:6-14,36-45,55-63`。
- 后端 `updateInfo` 支持保存 `personalSchool/personal_school`（0/1 校验）：`app/api/stream/actions.py:270-297`。
- 登录后以服务端值覆盖本地：`youfangYX/store/user.js:49-55`。

## 4. 仍存在的问题（不含短信登录）

### P1-1：`updateWx` 绑定微信存在并发竞态（中）
- 现状：`updateWx` 先查 `openid` 是否被占用，再写入并提交（`app/api/stream/actions.py:352-399`）。
- 风险：并发下可能同时通过预检查，最终由 DB 唯一约束拦截；已捕获 `IntegrityError` 并返回友好提示，但属于“靠异常兜底”，并发行为不够显式。
- 建议：保持现状可接受；如要更稳，统一为“事务 + 唯一冲突重试/明确分支”并补日志。

### P1-2：tokenCheck 语义与真实调用方式需复核（中）
- 现状：后端 `tokenCheck` 已补用户存在/禁用校验（`app/api/auth/utils.py:39-54`）；实际业务接口使用 `get_current_user`（`app/core/deps.py:32-48`）是正确口径。
- 代码现状：`_extract_token` 支持 Bearer/header/query token（`app/core/deps.py:10-23`），但 `tokenCheck` 当前通过函数参数 `token` 取值（Query 形式）而非 `Depends(_extract_token)`。
- 风险：不同客户端传 token 方式不一致时，可能出现“接口能鉴权、tokenCheck 不生效”或反之；小程序当前未调用 tokenCheck，实际影响低。
- 建议：让 `tokenCheck` 复用 `_extract_token`/`get_current_user` 口径，避免双标准。

### P1-3：封禁用户的旧 token 体验（低）
- 现状：业务接口会因 `get_current_user` 拒绝封禁用户（正常）。
- 但若前端只在启动时本地判断 token 存在，会短暂显示登录态；当前已通过 401/403 + `onShow` 同步缓解。
- 建议：保留现方案即可；如要更严谨，可在启动时静默调一次受保护接口校验 token。

## 5. 发布/验证注意事项

### 5.1 数据库迁移前置（重要）
- 新增迁移：`alembic/versions/006_unique_user_mobile.py`（`user.mobile` 唯一索引）。
- 风险：若历史库已存在重复手机号（密文相同），`alembic upgrade` 会失败。
- 上线前先查重：
```sql
SELECT mobile, COUNT(*) AS cnt, GROUP_CONCAT(id) AS user_ids
FROM user
WHERE mobile IS NOT NULL AND mobile <> ''
GROUP BY mobile
HAVING cnt > 1;
```

### 5.2 本次未执行的验证
- 未做真实微信 `code` 联调（`jscode2session` / `getuserphonenumber` 依赖真实小程序环境与微信接口）。
- 未做数据库迁移实跑。
- 未做小程序真机端到端 UI 自动化。

### 5.3 已执行的静态检查
- 后端 Python 语法编译通过：`python -m py_compile app/services/auth/auth_service.py app/api/auth/utils.py app/api/stream/actions.py app/api/auth/login.py app/core/deps.py`

## 6. 手工回归清单（建议）
1. 新用户微信登录：成功进入“我的”页，后端仅新增 1 条 user（openid）。
2. 同一用户重复登录：user 不新增，token 更新可用。
3. token 失效（Storage 改坏或等过期）：任一接口触发后自动清登录态并提示重新登录。
4. 绑定手机号：首次绑定成功；重复绑定同号成功（幂等）；绑定已被其他账号占用手机号返回明确错误。
5. 报名身份选择（学校/个人）：选择后刷新/重登仍保持一致（以后端 `personal_school` 为准）。
6. 并发首登（可选压测）：同一 openid 并发登录不产生重复账号、不出现 500。

## 7. 相关代码索引
- 小程序：`youfangYX/composables/useAuth.js`、`youfangYX/store/user.js`、`youfangYX/utils/request.js`、`youfangYX/pages/my/index.vue`、`youfangYX/App.vue`
- 后端：`app/api/auth/login.py`、`app/services/auth/auth_service.py`、`app/api/auth/utils.py`、`app/api/stream/actions.py`、`app/core/deps.py`
- 迁移：`alembic/versions/006_unique_user_mobile.py`
