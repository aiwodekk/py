# 订单状态映射核对与清理（拒绝退款后回到成功）

## 背景
- 提交 `da34e2f`（拒绝退款后状态为支付成功）已修改后端退款审核逻辑：
  - `py/app/api/admin/order.py` `POST /basic/orders/refund/action`
  - 同意(`y`)：`order.status = 6`（退款成功），写 `refund_time/comment`
  - 拒绝(`n`)：`order.status = 3 if order.pay_time else 2`，`refund_time=None`（回到已支付/成功；未支付则回到待支付）
- 结论：**不再存在“商家拒绝”这一订单状态语义**（拒绝退款 ≠ 订单变成商家拒绝，而是回到成功/待支付）。

## 后端状态定义（权威）
`py/app/models/order.py` `Orders.status` 注释：
- `0` 已取消
- `1` 初始
- `2` 未支付
- `3` 成功（已支付）
- `4` 退款申请中
- `5` 其他
- `6` 退款成功

## 核对结果

### 小程序（youfangYX）- 已做部分修正，仍有残留
- `subpkg/order/index.vue`
  - [已改] `1` 映射为 `completed`（显示“已支付”），避免拒绝后显示错误。
  - [已改] 移除“商家拒绝”tab / preselectTab 映射。
  - [残留] `statusClassMap` 仍含 `rejected`；注释/死代码已清理（本次顺手修了重复行）。
- `subpkg/order-detail/index.vue`
  - [已改] `1` 映射为 `completed`。
  - [残留] `statusText` 仍含 `rejected: '商家拒绝'`；页面仍有 `v-if="orderStatus === 'rejected'"` 拒绝理由块和“再次发起退款”按钮（死分支，需删除）。
- `pages/my/index.vue`：“退款/售后”入口文案，非状态映射，无需改。
- `components/OrderCard.vue`：含 `cancelled/refunding` 样式，无“商家拒绝”。

### 后台（后台vue）- 已做部分修正，仍有残留
- `src/views/order/index.vue`
  - [已改] `statusText` 将 `1` 显示为“已支付”（与拒绝后回成功一致）。
  - [已改] 筛选项 `1` 文案改为“初始/已支付”。
  - [残留] 导出弹窗含 `7-商家拒绝记录`（非订单status枚举，历史导出值）——需确认并清理表述。
- `src/views/refund/index.vue`
  - [已改] `statusText`/筛选项 `1` 已去掉“商家拒绝”。
  - [已改] 按钮/弹窗文案改为“拒绝退款/拒绝时间”。
  - [残留] 默认拒绝原因文案仍含“商家拒绝”（`reason || '商家拒绝退款'` 可再统一为“拒绝退款”）。
- `src/utils/format.js`
  - [已改] 覆盖 0-6；`1` 当前为“初始/已支付”。需与最终统一口径一致。

## 统一口径（本次执行）
| status | 中文展示 | 备注 |
|---:|---|---|
| 0 | 已取消 | |
| 1 | 初始 | 历史初始态；不再表示“商家拒绝”。前端展示兜底可按初始处理 |
| 2 | 待支付 | |
| 3 | 已支付 | 支付成功；**拒绝退款后回到此状态** |
| 4 | 待退款 | 退款申请中/审核中 |
| 5 | 其他 | |
| 6 | 已退款 | |

> “商家拒绝”状态映射删除：不再在任何订单状态映射/筛选/展示中出现“商家拒绝”。

## 待执行修改清单
1. `youfangYX/subpkg/order-detail/index.vue`
   - 删除 `rejected` 文案映射、拒绝理由块、`handleRefundAgain`/“再次发起退款”按钮及相关死代码。
2. `youfangYX/subpkg/order/index.vue`
   - 清理 `statusClassMap` 中 `rejected`（无用映射）；确认无“商家拒绝”残留。
3. `后台vue/src/views/order/index.vue`
   - `statusText[1]`/筛选项统一为“初始”（与模型一致）；导出弹窗移除“商家拒绝记录”选项（或按后端真实含义重命名，避免“商家拒绝”）。
4. `后台vue/src/views/refund/index.vue`
   - 筛选项/文案统一；拒绝原因默认值去掉“商家”。
5. `后台vue/src/utils/format.js`
   - `1` 统一为“初始”，与模型一致。
6. 全仓复核：搜索“商家拒绝”确保订单状态相关不再残留（非状态语义的历史文案如有则单独确认）。

## 验证
- `python -m py_compile app/api/admin/order.py`
- 静态检查关键映射文件无“商家拒绝”状态残留。
