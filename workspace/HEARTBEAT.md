# HEARTBEAT.md — 心跳检查

## 频率

- 每日 2 次（09:00, 21:00）
- 每周日回顾

## 检查项

1. 读取 `memory/NOW.md`，确认当前优先级
2. 检查 `memory/backlog.md`，处理待办任务
3. 检查 delivery-queue/failed 目录，清理死信
4. 更新 `memory/NOW.md`

## 投递

心跳结果通过 delivery 发送给 <YOUR_DINGTALK_STAFF_ID>（<YOUR_NAME>）。
