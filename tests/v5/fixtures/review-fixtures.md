# 评阅定向测试夹具

两份夹具来自 Git 基线 [f8bfa11](https://github.com/liy222/campus-lab-escape/commit/f8bfa11fbd7fff1b6ea365ed2d5c42d422eb7ef1)。Pytest 直接读取本目录的测试输入。历史原件可按下面的来源核查。

- [叙事规则样例](narrative_guard_examples.json)从[历史计划](../../../evidence/upgrade/v5.0/narrative-guard/plan.json)取出策略版本和 8 条拒绝、10 条保留文句，策略版本取分号前的值。文句逐项保留原值。
- [伙伴公开状态样例](round2_public_companion.json)从[关卡公开快照](../../../evidence/upgrade/v5.0/real-samples-round2/companion-actual-stage.json)、[历史请求](../../../evidence/upgrade/v5.0/real-samples-round2/A1-exact-payload.json)和[已脱敏的历史回复](../../../evidence/upgrade/v5.0/real-samples-round2/A1-provider-result.json)选取字段。保留虚构关卡的可见房间、物件、资料、背包和通路，以及问题、三条公开操作和被拒绝回复的答案与资料引用。测试中的模型传输使用 MockTransport 和临时库。
