# 登录流程整改方案（不含短信登录）

## 1. 范围与目标
- 范围：微信小程序登录、登录态校验、登录后手机号绑定（微信手机号授权）、账号唯一性/并发处理。
- 不包含：短信验证码登录/注册、密码登录/注册（代码保留，但本方案不做流程改造）。
- 目标：保证“同一微信用户 -> 同一账号（openid）”，并防止“同一手机号绑定到多个账号”导致的账号数据分裂。

## 2. 现状流程（以代码为准）

### 2.1 小程序登录
1. `pages/my/index.vue` 触发登录 -> `composables/useAuth.js:selectLoginMethod()` 选择报名方式 -> `doLogin()`。
2. `composables/useAuth.js:49-55` 调用 `uni.login({provider:'weixin'})` 获取 `code`，调用 `store/user.js:login()`。
3. `store/user.js:30-47` 调用 `api/auth.js:wxLogin` (`POST /api/auth/login/wx`)；成功后保存 `access_token/user_id` 到 storage，并拉取 `/api/info/user`。
4. 登录成功后若无手机号，`composables/useAuth.js:79-94` 弹窗提示去“我的”页绑定手机号。

### 2.2 小程序手机号绑定（登录后）
1. `pages/my/index.vue:26-28` 使用 `<button open-type="getPhoneNumber">` 获取微信手机号授权 code。
2. `pages/my/index.vue:185-200` 先调 `POST /api/actions/getPhoneNumber` 换取手机号，再调 `POST /api/actions/updateUserMobile` 写入当前账号，最后更新本地 store。

### 2.3 后端登录/绑定
- 微信登录：`app/api/auth/login.py:20-26` -> `app/services/auth/auth_service.py:31-62`
  - 用 `code` 换 `openid`；按 `openid` 查用户；不存在则自动创建；签发 JWT。
- 获取手机号：`app/api/stream/actions.py:410-433` 用微信 phone code 换手机号，仅返回结果，不落库。
- 更新手机号：`app/api/stream/actions.py:396-408`（`/actions/updateUserMobile`，小程序实际使用）直接加密后覆盖当前用户手机号并提交；`/actions/updateMobile`（289-301）同样。

### 2.4 数据约束
- `app/models/user.py:41-43`：`openid` 唯一；`mobile` 无唯一约束。
- `alembic/versions/001_initial.py:25,36`：`user.mobile` 无唯一索引/约束，`user.openid` 有唯一约束。

## 3. 问题清单（不含短信登录）

### P0（必须整改）
1. **手机号绑定无冲突校验，可产生同手机号多账号**
   - 现状：`updateUserMobile/updateMobile` 直接覆盖写入。
   - 风险：两个不同微信 openid 账号绑定同一手机号后，数据分裂（订单/收藏/课程归属分散）。若后续任何端按手机号查人，会命中歧义账号。
   - 位置：`app/api/stream/actions.py:289-301,396-408`；小程序 `pages/my/index.vue:185-200`。

2. **绑定流程非原子（两步）**
   - 现状：先 `getPhoneNumber` 拿明文手机号，再 `updateUserMobile` 写库；中间可失败/重放/被篡改参数。
   - 风险：绑定状态不一致；客户端可提交任意手机号字符串（当前后端未校验手机号归属）。
   - 位置：`pages/my/index.vue:188-196`，`app/api/stream/actions.py:410-433,396-408`。

3. **微信首登并发竞态**
   - 现状：`login_by_wx` 采用“查 openid -> 不存在则插入”。
   - 风险：并发首登时可能同时插入，触发 `openid` 唯一键冲突，登录失败（500）。
   - 位置：`app/services/auth/auth_service.py:41-58`。

### P1（应整改）
4. **tokenCheck 与实际鉴权语义不一致**
   - 现状：`/api/auth/tokenCheck` 仅校验 JWT 签名/过期（`app/api/auth/utils.py:39-47`）；实际业务鉴权 `get_current_user` 还校验用户存在/未禁用（`app/core/deps.py:32-48`）。
   - 风险：前端若接入 tokenCheck，会出现“tokenCheck 通过但接口 401”的不一致。

5. **前端 401/403 清理不完整**
   - 现状：`utils/request.js:36-43` 仅清 storage，不清 Pinia 用户态。
   - 风险：页面仍显示已登录，后续操作行为不一致。

6. **getPhoneNumber 接口职责不清**
   - 现状：名称/行为像“查询”，实际被用于绑定流程；且不落库不校验。
   - 风险：被误用，扩散不安全绑定模式。

### P2（优化）
7. **登录配置错误可观测性不足**
   - `WX_APPID/WX_APP_SECRET` 为空或微信接口异常时，错误信息不够明确（运维排查成本高）。

8. **缺少登录/绑定审计字段**
   - 无 `unionid`（如后续多端）、无最近绑定时间/绑定来源；排障困难。

## 4. 目标流程（整改后）

### 4.1 微信登录（唯一入口）
1. 小程序 `uni.login()` 获取 code。
2. 后端 `POST /api/auth/login/wx`：换取 openid（可同时记录 unionid，若有）。
3. 后端按 `openid` 查找用户：
   - 存在：更新 `last_login_time`，返回 token。
   - 不存在：创建用户（openid、默认角色/状态/昵称），返回 token。
4. 创建需具备并发安全：唯一键冲突时回查并返回成功（幂等）。
5. 前端保存 token 后拉取 `/api/info/user`，以服务端用户信息为准。

### 4.2 手机号绑定（登录后，原子化）
1. 小程序获取微信手机号授权 code。
2. 小程序仅调用一个接口：`POST /api/actions/bindWxPhone`（新）或改造现有接口，参数 `{ code }`。
3. 后端在同一事务内完成：
   - 校验当前登录用户；
   - 用 code 调微信接口换取手机号；
   - 手机号格式校验与加密；
   - 检查该手机号是否已被其他用户占用；
   - 未占用：写入当前用户并提交；已占用：返回明确业务错误（不覆盖、不自动合并）。
4. 后端返回最新用户信息（或手机号脱敏字段），前端用响应刷新 store/storage。

### 4.3 登录态校验
- `tokenCheck` 应与 `get_current_user` 同口径：签名有效 + 用户存在 + 未禁用。
- 前端收到 401/403 时统一清理：storage + Pinia store，并跳转/提示重新登录。

## 5. 后端整改方案

### 5.1 新增原子绑定接口（推荐）
- 新增 `POST /api/actions/bindWxPhone`（鉴权必需）：
  - 入参：`{ "code": "<wx_phone_code>" }`
  - 步骤：换手机号 -> 查冲突 -> 绑定 -> 返回用户信息。
  - 冲突响应：`code!=0`，message 如“该手机号已绑定其他账号，请联系客服处理”。
- 处理并发：绑定前查询 + 数据库唯一约束兜底（见 5.4），捕获唯一冲突并转业务错误。

### 5.2 收紧旧接口
- `POST /api/actions/getPhoneNumber`：改为内部能力/废弃对前端直接暴露；若保留，禁止作为绑定依据。
- `POST /api/actions/updateUserMobile`、`POST /api/actions/updateMobile`：
  - 禁止客户端直接传明文手机号随意绑定；或仅管理员场景可用。
  - 若保留用户侧能力，必须校验“手机号已通过微信服务端验证”且做唯一性检查（不建议）。

### 5.3 微信登录并发幂等
- `login_by_wx` 改造建议：
  - 先查 openid；未命中尝试插入。
  - 捕获 `IntegrityError`（openid 唯一冲突）后回滚并再次按 openid 查询，返回该用户 token。
  - 保证首次并发登录最终只有一个账号。

### 5.4 数据库约束与迁移
- 给 `user.mobile` 增加唯一约束（或唯一索引）前，先做存量治理：
  1. 查重：同一 `mobile` 密文出现多次的记录。
  2. 以业务规则选主账号（如有 openid 且最近活跃者优先），输出合并/解绑方案。
  3. 清理后再加唯一约束。
- 注意：AES 当前为确定性加密（固定 IV，`app/core/security.py:57-75`），同明文手机号密文一致，可用于唯一约束；但这是排障前提，不代表安全策略最优。

### 5.5 tokenCheck 对齐
- `GET /api/auth/tokenCheck`：复用 `decode_access_token` + 查询用户状态；无效/禁用/不存在均返回错误。
- 可选：增加 `GET /api/auth/me`（鉴权）供前端轻量校验。

### 5.6 日志与错误处理
- 微信接口调用失败（网络、appid/secret 缺失、code 无效）返回可区分错误码/日志。
- 绑定冲突、唯一键冲突记录告警日志（不记录明文手机号）。

## 6. 小程序整改方案

1. **绑定手机号改为单接口调用**
   - `pages/my/index.vue:onGetPhoneNumber` 仅调用 `bindWxPhone({code})`；不再调用 `getPhoneNumber + updateUserMobile`。
   - `api/user.js` 新增 `bindWxPhone`，下线/停用旧绑定组合。

2. **以服务端响应刷新用户信息**
   - 绑定成功后优先使用接口返回的 user/profile；兜底再调用 `fetchUser()`。

3. **统一登录失效处理**
   - `utils/request.js` 在 401/403 时通知 store/logout（清 token/userInfo/personalSchool）或触发全局事件。
   - 避免 storage 已清但页面仍显示登录态。

4. **登录入口保持单一**
   - 继续仅保留微信 code 登录；不增加短信登录入口。

## 7. 验收用例

| 编号 | 场景 | 期望 |
|---|---|---|
| A1 | 新微信用户首次登录 | 创建 1 个用户，仅 openid；返回 token；可获取用户信息 |
| A2 | 同一微信用户重复登录 | 命中同一用户，不重复建号 |
| A3 | 首次登录并发（同一 code/openid） | 仅 1 个账号，均可成功登录或重试后成功，无 500 |
| B1 | 用户绑定本人手机号（未被占用） | 绑定成功，当前用户手机号更新 |
| B2 | 同一用户重复绑定同一手机号 | 幂等成功 |
| B3 | 两个不同 openid 账号绑定同一手机号 | 第二个绑定失败，返回“手机号已被绑定”提示；数据库无重复 |
| B4 | 伪造/篡改手机号参数调用旧接口 | 被拒绝（接口下线或服务端校验不通过） |
| C1 | token 过期/用户被禁用 | tokenCheck 与业务接口均返回未授权/禁用语义一致 |
| C2 | 401 后页面状态 | 本地 token/userInfo 清空，UI 切换为未登录 |

## 8. 发布与回滚注意事项
- 先完成存量手机号重复数据排查与处理，再上唯一约束。
- 先发后端兼容接口（新增 bindWxPhone），再发小程序切换调用，最后下线旧接口。
- 保留审计日志，便于核对“同手机号多账号”历史数据来源。
