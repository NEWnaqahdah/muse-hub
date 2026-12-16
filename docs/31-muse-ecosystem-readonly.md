# Muse 账号生态只读面板

`GET /api/agents/{agent_id}/muse/ecosystem` 聚合账号级只读信息，分区独立容错：

- `identity`：账号名、人设、气质、简介、头像是否存在。
- `wallet`：`payment_methods`。
- `announcements`：账号公告（上游可能为空）。
- `onboarding_state` / `onboarding_questions` / `onboarding_tasks` / `onboarding_variants` / `onboarding_identity`：
  新手引导状态、问题、引导任务卡、变体名，以及精简后的可选名字 / 气质 / 头像数量。
- `feed_prompt`：信息流提示词。

任何分区失败不会阻塞其他分区，错误放在 `errors` 字段。前端入口：FleetControlDrawer「生态」tab → `MuseEcosystemPanel`。
