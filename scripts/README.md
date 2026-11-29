# 页面生成

在仓库根目录运行 `python3 scripts/build.py`，从 `data/content.json`、`data/summary.json`、各可视化与社交数据文件及 `templates/market.html` 同时生成 `index.html` 与 `tldr.html`。构建只使用 Python 3 标准库。

## 可视化

`visuals.py` 从 `data/relationships.json` 生成两版共用的真实 SVG 人物关系图，包含14个节点、14条关系、来源详情与六位人物的资料照片，并为全部组织、机构提供图片。2026-11-27采用过的逐对象卡片浏览器已在2026-11-29被此图替代；原有关系、来源和 `#relation-*` 锚点仍保留。布局与照片署名保存在关系数据中，交互由 `assets/visuals.js` 完成，禁用 JavaScript 时保留文字证据回退。

## 社交媒体

`social.py` 的当前主内容使用以下数据，详细版与 TLDR 共享同一来源：

- `data/social-primary.json`：21条精选 X 原帖，其中2条为官方响应内的 `quoted_tweet` 视频对象。内容、时间与互动来自 X 官方公开嵌入接口，保留原帖链接、对象路径、采集时间及响应摘要哈希；不以媒体转述替代已取得的本人原帖。
- `data/social-hn.json`：Hacker News 官方 API 返回的3个重点讨论楼与6条精选评论，保留评论直接链接、原文摘录、观点摘要和采集快照。
- `data/social.json`：折叠的旧社交档案，保留原有回应、链接与旧统计用于追溯。原始回应和旧表也保存在 `data/content.json` 中。

更新时应同时核对原文、语境、指标字段和采集时间。被引帖指标只归于对应 `quoted_tweet` 对象；缺失浏览量、转帖数或评论分数不得从旧表及其他帖子补值。精选内容不是随机舆论样本，新快照不能当作事件当天数据。

## 分级与历史快照

当前 `data/content.json` 有145条记录，主等级为 T1 35、T2 58、T3 47、T4 5。F-057、F-075已将命题收窄为本人公开自述并列为T1，这不把帖内所有事实主张一并升级。较早审计文件与旧版统计保留历史状态；修改展示时以当前记录及具体命题的证据范围为准。

## 多指标互动视图

`social.py` 从 `data/social-engagement.json` 读取23条已核原平台记录与16条历史记录，分别生成点赞、讨论、转帖及历史阅读量列表。讨论只使用conversation_count；reply_count随对应原帖显示。原帖卡片保持21条（TLDR12条），比较列表另纳入2条已有父帖/引用帖对象，原文与数值始终按对象ID关联。
