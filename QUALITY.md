# 发布质量与每日更新

每日 **北京时间 08:17（UTC 00:17）**运行 `.github/workflows/quality-publish.yml`。GitHub 的定时调度可能延迟。也可在 Actions → Quality gate and daily update → Run workflow 手动运行；`collect=false` 只验证并发布当前版本。

## 本地命令

```sh
python3 -m unittest discover -s tests -v
python3 scripts/quality.py
python3 scripts/collect.py                 # 公开接口采集；候选留在 reports
python3 scripts/build.py
python3 scripts/quality.py
npm ci --ignore-scripts
npx playwright install --with-deps chromium webkit
npm run test:browser
python3 scripts/package_site.py
```

核心采集、构建和离线校验只依赖 Python 3.12 标准库。移动端测试使用锁定版本的 Playwright，覆盖 Chromium 桌面、Pixel 7、360px 窄屏和 WebKit/iPhone。GitHub Actions 完成安装与执行；没有浏览器测试通过的产物不得发布。

报告在 `reports/quality.json`、`quality.md`、`collection.json`、`collection.md`、`browser.json`。Actions 保存报告 30 天，失败截图和 trace 14 天。质量 gate 退出 1 阻止发布；采集全部失败退出 2；单个来源失败被记录并保留该来源旧数据。

## 分级与发布门槛

| 编号 | 含义 | 处理 |
|---|---|---|
| STATE / SCHEMA / ID | 数据状态、字段结构、唯一标识 | error，阻止发布 |
| SOURCE001–003 | 信源 URL、缺少引用、搜索/RSS 中转当证据 | error，阻止发布 |
| GRADE / REL | 非法等级、关系端点、来源/边界缺失 | error，阻止发布 |
| METRIC001–007 / SYNC | 平台对象、计数字段、数值类型、卡片/图表同步 | error，阻止发布 |
| TIME001–004 | 无时区、采集早于发布/未来时间、双时区或范围冲突 | error，阻止发布 |
| HISTORY001 | 将未知历史时间伪装成已知，或静默升级历史数据 | error，阻止发布 |
| HISTORY002 | 已隔离的16条历史时间冲突 | warning，保留 T4 和未知时间可继续发布其他独立更新 |
| RAW001–003 | 新响应缺失、哈希不符、对象/指标无法复算 | error，阻止发布 |
| RAW004 | 已审核基线旧响应未随仓库提供 | warning，不能声称已复算；下一次有效采集保存响应 |
| REVIEW001 | 编辑内容变更没有匹配版本的有效编辑审核 | error，阻止发布 |
| REVIEW002 / HUMAN001 | 审核身份、语义、因果、充分性 | manual，不是机器核实通过 |
| ANCHOR / HTML | 历史锚点、内链、ARIA、重复 ID | error，阻止发布 |
| HASH / ASSET / BUILD / EDITION | 哈希、资源、确定性构建、生成页面与共享数据一致 | error，阻止发布 |

HTTP 200 仅表示取得响应。登录页、错误模板、重定向、正文变化均不能使 T3/T4 升级。新闻聚合 RSS 仅作发现线索，候选不进入正式信源。自动工具不能判断复杂命题是否真实；它能阻止无审计记录的编辑变化和机械错误，不能替代人工读原文。仓库管理员仍能修改工作流或审核记录，因此这不是防恶意维护者的安全边界。

## 数据来源与覆盖限制

配置：`data/automation/sources.json`。

- **X 原帖**：复用23条现有记录中的官方公开嵌入接口和 `object_path`，包括主帖、`quoted_tweet`、`parent`。严格检查对象ID、作者、发布时间及已有摘录。提取 `favorite_count`、`conversation_count`、`reply_count`、`retweet_count`。该接口不是稳定服务承诺，可能限流或失效；不调用需付费认证的 X API，不获取私人内容。阅读量未获得可信原帖字段时保持 null，绝不使用视频播放数。
- **HN**：官方 Firebase API，刷新8个既有讨论楼的 `score` 和 `descendants`，同步3个精选讨论楼。现有精选评论保留原采集时间，不冒充本次重采。评论观点与译述不会被机器改写。
- **NVIDIA Newsroom、DOJ RSS、Federal Register API**：发现相关新公告或文件。
- **Google News RSS**：用于发现最新媒体线索，原文未核实的候选不能发布；必须回到原始报道核对。
- **关键原始来源观察列表**：检测有限数量核心官方文件、公司公告、听证安排及相关原报道的访问或正文变化。不是每日重复审计全部历史链接，也不是全网穷尽检索。

以上公开采集不需要额外密钥。受限接口会明确失败并保留旧值，没有备用付费服务或模型依赖。若未来增加认证 API，应仅使用 GitHub Secrets，并在本文件列出字段、价格与覆盖限制。

HTTP 请求使用15秒超时、最多3次重试、最多4个并发请求、8MB响应上限及条件请求缓存。304 保留原响应实际采集时间。成功源采用7天重叠窗口，失败不前移进度；初次发现窗口14天。以规范URL、标题和摘录哈希去重。时间不明的新内容进入人工审核。

指标下降、异常跃升、字段消失、对象/作者/发布时间不匹配、摘录变化会隔离到候选队列，保留正式记录的数值和原时间。普通有效变更将原始响应按 SHA-256 保存到 `data/automation/raw/`；修改前的数据文件保存到 `data/automation/snapshots/`。同一对象一次快照完整替换，避免拼接不同时间字段。没有数值变化时不刷新页面时间，也不产生指标提交；发布任务仍部署检查过的产物，避免上次已提交、部署却失败后无法补发。

## 候选自动审核

每日采集完成后，审核分支同时更新 `inbox/audit.md`（分类统计和优先清单）及 `inbox/audit.json`（逐条规则、处置建议、对应候选 ID、原链接）。不需要模型、额外密钥或网络请求。

- **拦下**：候选格式或 ID 错误、重复 ID、平台对象/来源不符、采集早于发布等。只拦候选，不冒充人工驳回。
- **优先核读**：官方 feed 中发现的原始链接候选；其他直链或正文变化交由人工核对，不从可访问性、来源身份或哈希变化推导事实。已在正式数据里引用的链接不重复增列；不代表其陈述已核实。
- **仅作线索**：搜索聚合和 Google News 条目必须另找原文。**暂缓**：异常指标保留线上旧值；对象初检通过也不代表原始响应或数值正确。
- 保存原候选和已记录的人工处理，不改证据等级、不自动提交编辑审核、不合并 PR、不改写正式数据。符合原规则的常规指标仍可独立发布。

对已有队列可离线复现：`python3 scripts/audit_candidates.py candidates.json --output reports/candidate-audit`。

## 编辑审核（维护者授权的 AI 自审或人工审查）

每日的候选进入独立 `automation/review` 分支的 `inbox/candidates.json`，并创建/更新 PR。它们不参与页面构建；合并候选队列本身不会改写结论。该 PR 和安全指标更新独立，候选疑点不会拦截其他已通过检查的指标。

处理流程：

1. 打开原始文件/原帖/原报道，核对准确对象、正文、日期、原始字段及转载关系。
2. 对拟新增或改变的陈述记录原文支持范围、引用定位、证据等级及不支持的推断。按需修改共享 `data/content.json`、`summary.json`、`relationships.json`、`visuals.json`。
3. 在 `data/automation/editorial-reviews.json` 增加 `record`、`sha256`、`reviewed_by`、`reviewed_at`、`evidence` 和 `rationale`。`record` 为 `event:F-...`、`source:S...`、`document:索引` 或文件名；`sha256` 使用 `scripts/quality.py` 的 `digest` 对完整对应记录计算。摘要、关系图和三轨图按整份文件记录审核。基线指纹只标识既有内容，不证明语义真伪。
4. 维护者于 2026-12-22 明确授权由 AI 自行审核、通过及发布。授权的 AI 编辑审核须逐项核对原文、记录 `reviewer_type: ai`、`owner_authorization`、证据位置及具体理由；不得冒充人类审阅者或伪造 GitHub 人工 approval。没有实际可核证据的记录不得通过，自动采集任务仍不得写入审核账本。人工审核记录标为 `reviewer_type: human`（历史记录可省略）。审核姓名字段不构成身份认证。复核后仍须执行全套检查、生成两版并合并；不跳过 REVIEW001 或浏览器测试。
5. 在候选记录中保留 ID，改 `status` 为 `reviewed` 或 `rejected`，附处理理由，避免反复创建同一候选。

计数下降可能是真实的平台变化；核实后可以人工接受相应快照，不强行保持单调递增。历史阅读量只能在找回逐帖实际采集证据后专门修订；不能用当天时间填补。

## 工作流权限与发布

`check` job 只有 `contents: read`；PR 代码不获得发布权限，不使用 `pull_request_target`。`publish` job 仅在默认 `gh-pages` 分支运行，使用 `contents: write` 提交已验证指标、`pages: write` 与 `id-token: write` 部署同一份 Pages artifact。`review` job 仅为审核分支写入候选并创建 PR，不批准或合并 PR。仓库须允许 Actions 创建 PR；否则 review job 明确失败，候选仍留在报告 artifact，安全指标可以独立发布。

候选队列 PR 只含 `inbox/**`，由正式采集任务生成并初筛，不需要再启动发布质量检查。GitHub Actions 对 GITHUB_TOKEN 创建或更新的 PR 默认要求额外运行审批；针对仅有 inbox 变化的 PR 使用路径过滤，避免每日重复产生 Action required。凡涉及 `data/`、生成页面、代码、配置或其他非 inbox 文件的 PR，仍执行完整质量门禁；默认分支 push、定时采集和手动运行不受过滤影响。候选 PR 不用来发布，也不应通过合并来替代真实编辑审核。

维护者提交编辑更新时，先在临时分支完成所有相关数据、审核账本、构建产物和测试，再创建 PR；若无法单次推送，先在尚未开 PR 的分支完整提交，核对最终提交后才开启 PR。不要把尚未完整审核的中间提交推至已开启的 PR。历史失败运行保留，不重新运行旧版本来制造绿灯。

Pages 来源必须设为 **GitHub Actions**，关闭旧的“分支每次提交即发布”路径，否则旧路径可绕过质量门槛。生产运行串行，不取消正在发布的任务。提交前检查默认分支仍是被验证的版本；出现并发人工提交就停止，下一次运行重新检查，禁止自动重放未经验证的合并结果。

Actions 自动提交使用 GITHUB_TOKEN 不会再次触发 push 工作流，因此同一工作流直接部署已经检查的 artifact。不会重新采集或重新构建。`site-dist/release-manifest.json` 保存所有发布文件的完整 SHA-256，便于与线上内容逐文件对比。发布任务还会读取线上清单，并逐一校验完整版、速读版与本次已测试产物的哈希；若连续不一致，Actions 显示失败而非假成功。审核队列、运行缓存和开发工具不会打包到网站。

## 失败、通知与回滚

检查或浏览器测试失败时不运行发布，线上继续保留上一成功部署。部分来源不可用时保留其旧数据和真实采集时间，并在报告中列出失败来源。启用 GitHub Actions 的失败通知即可收到运行失败提醒；未自动发送邮件或第三方消息。

部署阶段若失败，已验证的指标提交可能已落在分支，而线上仍是旧版。修复部署配置后手动运行 `collect=false`，不要伪造上线成功。

回滚：在仓库通过 `git revert <异常提交>` 恢复前一份数据与生成页面，再让同一质量工作流检查并发布。也可以暂时禁用定时任务，修复后手动运行。不得硬重置远程分支删除审核历史。首次迁移前的基线为 `160a6706668bd58d5bbc9c6b3b92bbdef936f3c8`；如完全撤回本系统，需要同时恢复原 Pages 分支发布设置。

### 官方法定披露和国会文件

候选补采包括 NVIDIA 的 EDGAR CIK 1045810（8-K、10-Q、10-K、延期通知及所列修订，按 accession 去重，另存 SEC 收件时间），众院外交/中国问题特设委员会和参院银行/财委的定向公告索引，以及众院书记官事件 119632。众院两个委员会联合公布的同一份 PDF 只排一条候选并保留发布入口；单独保留访谈、公布和另一场听证的日期。书记官首次读取产生当前排期候选；日期、状态、地点或列名证人变化再产生新候选，忽略导航。原文链接入队不代表读过或采纳其中说法。采集失败不推进对应记录，且不改变正式页面或人审要求。

When the EDGAR submissions feed fails, NVIDIA's issuer-published SEC filings RSS supplies discovery candidates by issuer filing ID. The issuer date is not the SEC acceptance timestamp and the ID is not the accession number. If EDGAR later recovers, reviewers reconcile the official copies rather than assuming filings of the same form on the same date are identical.
