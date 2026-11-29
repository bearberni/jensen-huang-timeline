# 共享页面资源

完整版与 TLDR 共用 site.css、site.js、market.css、market.js、visuals.css、visuals.js、social.css 和 social.js。

site.js 提供事件和来源筛选、历史锚点兼容与章节导航；market.js 提供收盘价格比较。所有页面内容及静态数据表在禁用 JavaScript 时仍可阅读。

visuals.js 控制2026-11-29更新的真实 SVG 节点连线图，提供人物与连线高亮、原始出处详情、缩放、拖动、双指缩放、全屏、定位、键盘操作及深链接恢复。图谱由 `data/relationships.json` 构建，保留14个节点、14条关系及其证据边界；此前按人物筛选的卡片浏览器已被该图替代。全屏时出处详情进入图框，打印时恢复全图。

social.css 为原帖内容、互动快照、HN 讨论与评论，以及折叠旧档提供响应式样式。当前主内容来自 `data/social-primary.json` 的21条精选 X 原帖（含2条 `quoted_tweet` 视频对象）和 `data/social-hn.json` 的3楼6评论；原帖内容与数据以平台官方接口为依据。`data/social.json` 保留旧档追溯。

## 照片来源与许可

`jensen-portrait.jpg`：Anders Eidesvik 于2026年4月30日在斯坦福大学拍摄；采用 Wikimedia Commons 已有裁剪版，文件为 `Jensen huang stanford 2026-04-30 009 (cropped).jpg`。许可 CC BY 4.0。原文件未再次编辑，仅使用CSS适配版面。

- 来源：https://commons.wikimedia.org/wiki/File:Jensen_huang_stanford_2026-04-30_009_(cropped).jpg
- 许可：https://creativecommons.org/licenses/by/4.0/
- 页面说明这是资料照片，不能作为11月事件现场影像。

2026-11-29新增三张关系图头像，来源与页面署名同步保存在 `data/relationships.json` 的 `image_credits`。图片作为人物识别用的资料照片，通过 SVG 圆形裁切适配节点，不作为事件现场影像。

| 文件 | 摄影者／机构与用途 | 许可 | 来源 |
| --- | --- | --- | --- |
| `portrait-kress.png` | Colette Kress；SiliconANGLE theCUBE | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | [Wikimedia Commons：Colette Kress (1).png](https://commons.wikimedia.org/wiki/File:Colette_Kress_(1).png) |
| `portrait-trump.jpg` | Donald Trump；Daniel Torok / White House，2025官方肖像 | 公有领域 | [Wikimedia Commons：2025官方肖像](https://commons.wikimedia.org/wiki/File:Official_Presidential_Portrait_of_President_Donald_J._Trump_(2025).jpg) |
| `portrait-cotton.jpg` | Tom Cotton；U.S. Senate Photo Office，2015官方肖像 | 公有领域 | [Wikimedia Commons：Tom Cotton official Senate photo.jpg](https://commons.wikimedia.org/wiki/File:Tom_Cotton_official_Senate_photo.jpg) |

## 官方文件预览

三个PNG由官方PDF第一页直接渲染，保留整页，每张600×777。

- `document-cotton.png`：Cotton信函，2025-10-13，原PDF2页。https://www.cotton.senate.gov/wp-content/uploads/media/doc/101325lutnickletter.pdf
- `document-doj.png`：商务部/司法部联合声明，署日2026-11-16，原PDF2页。https://www.justice.gov/opa/media/1472536/dl?inline
- `document-entity-list.png`：《联邦公报》76148页，2026-11-25刊登、11-23生效，原PDF3页。第一页同页保留前项FAA规则，BIS标题在中栏下部。https://www.govinfo.gov/content/pkg/FR-2026-11-25/pdf/2026-23999.pdf

原始PDF SHA-256分别为 `31444f0a31b5f30996b602ad5c5bd491ae060a39639499c222169212a0cf298d`、`b4113d688a02f682d82ceae2ed339a1ccdbe91783ec833ec89e2fe9f2d8a7e9b`、`c7601db5e3db0fee2405af5ae4cf25cf3ba1effa374a7b69b923977fbcdd3af1`。

## 2026-11-29：补齐人物与机构图片

关系图 14 个节点均有本地图片，合计 13 个独立文件；NVIDIA 与董事会共用公司官方标识。六位人物使用资料肖像；机构使用官方标识或国会建筑照片。徽章与公司商标用于识别所述对象，不表示背书。

### `portrait-jones.jpeg`

- 对象：Harvey C. Jones
- 来源：NVIDIA Fall 2022 Shareholder Meetings Presentation, page 9
- 原文：https://s201.q4cdn.com/141608511/files/doc_presentations/2022/12/Fall-2022-Shareholder-Meetings-Presentation-%28final%29.pdf
- 身份依据：Page 9 places this exact portrait immediately above the name Harvey C. Jones and descriptions Former CEO, Synopsys / Former Chairman, Tensilica. The NVIDIA official bio confirms both roles; the current investor board page names Harvey C. Jones as Chair of the Board and Managing Partner, Square Wave Ventures.
- 权利：NVIDIA corporate portrait. No Creative Commons or other open license was found; rights remain with NVIDIA and/or the photographer. Attribute source as NVIDIA. Do not describe as public domain.

### `portrait-alice.png`

- 对象：Alice Huang / 黄乐
- 来源：凤凰网《风暴眼》：一通电话叫来黄仁勋，黄乐到底是谁？
- 原文：https://original.ifeng.com/c/8xuyddchvGI
- 身份依据：The original Phoenix report explicitly labels the left portrait as Huang Le registered at Simuwang and identifies the subject of the report as former Megaspeed executive Alice Huang, also known as Huang Le. The article source caption, rather than facial recognition, is the basis for identification. The original Simuwang company and profile index were found through search, but fetching failed with HTTP 404 and 500, respectively.
- 权利：Editorial portrait credited to Simuwang in the original Phoenix article. No open license found; rights remain with the original rights holder. Attribute both Simuwang and the Phoenix article; do not describe as public domain.
- 显示：原图为拼图，SVG 的 `xMinYMid slice` 仅展示左侧、原报道明确注明的黄乐肖像；不使用拼图右侧照片。没有重新编辑位图。

### `org-nvidia.png`

- 对象：board, nvidia
- 来源：https://nvidianews.nvidia.com/multimedia/corporate/nvidia-logos
- 原文件：https://nvidianews.nvidia.com/_gallery/get_file/?file_id=692f50553d6332b453bbc5c2&file_ext=.png&page_id=5e8bac312cfac277698b5c1f
- 署名：NVIDIA
- 身份依据：NVIDIA 官方新闻中心标示为 NVIDIA Logo (Square) 的下载文件；董事会节点共用公司标识。
- 权利：NVIDIA 商标／官方品牌资产；官方新闻中心提供下载，未声称开放许可或授权背书。

### `org-megaspeed-mark.png`

- 对象：mega
- 来源：https://megaspeed.ai/
- 原文件：https://megaspeed.ai/static/image/favicon.png
- 署名：Megaspeed
- 身份依据：Megaspeed 官方站 HTML 的 shortcut icon；蓝色圆形 M 图形，适合作为节点图像。站内列出新加坡公司地址与 Official Statement。
- 权利：官方站品牌标识；未发现明确开放许可。仅用于识别所述公司，不代表其背书。

### `org-mha.png`

- 对象：mha
- 来源：https://www.mha.gov.sg/
- 原文件：https://isomer-user-content.by.gov.sg/341/7d1afbd6-ffc7-4362-a9ed-f7bf7e205ca0/mha-logo-2x.png
- 署名：Singapore Ministry of Home Affairs
- 身份依据：新加坡 MHA 官方站 HTML 的 favicon，双塔及盾徽；与页首 Ministry of Home Affairs 标识相符。
- 权利：新加坡内政部保留版权及其他权利；其网站条款要求再使用图形取得书面许可，未发现开放许可。本记录仅确认来源与标识身份，不声明取得额外许可。

### `org-bis.png`

- 对象：bis
- 来源：https://www.bis.gov/
- 原文件：https://www.bis.gov/_next/static/media/BISlogo.ec218e79.png
- 署名：U.S. Department of Commerce / Bureau of Industry and Security
- 身份依据：美国 BIS 官方网站页首和页脚的 BIS Logo。外圈同时明确标注 U.S. Department of Commerce 和 Bureau of Industry and Security，准确对应“商务部 / BIS”节点。
- 权利：美国联邦政府徽章，版权层面属公有领域；官方徽章与商标使用限制独立于版权，不表示官方背书。

### `org-doj.png`

- 对象：doj
- 来源：https://www.justice.gov/
- 原文件：https://www.justice.gov/sites/default/files/2025-03/doj-seal-257x257.png
- 署名：U.S. Department of Justice
- 身份依据：美国 DOJ 官方首页图像，alt 为 Department of Justice Seal。
- 权利：美国联邦政府徽章，版权层面属公有领域；Commons 说明另有官方标识再使用限制，不代表已取得额外书面许可。

### `org-congress.jpg`

- 对象：congress
- 来源：https://commons.wikimedia.org/wiki/File:United_States_Capitol_dome_daylight.jpg
- 原文件：https://upload.wikimedia.org/wikipedia/commons/1/1e/United_States_Capitol_dome_daylight.jpg
- 署名：U.S. federal government, via Wikimedia Commons
- 身份依据：真实美国国会大厦穹顶照片，跨两院的建筑识别，不冒充某一个委员会或议院的专属徽章。
- 权利：Commons 标记 PD-USGov；美国联邦政府雇员履职作品，版权层面属公有领域。原网页未列明摄影师。

### `org-china-flag.svg`

- 对象：intelligence
- 来源：https://commons.wikimedia.org/wiki/File:Flag_of_the_People%27s_Republic_of_China.svg
- 原文件：https://upload.wikimedia.org/wikipedia/commons/f/fa/Flag_of_the_People%27s_Republic_of_China.svg
- 署名：Zeng Liansong / Wikimedia Commons
- 身份依据：仅表示报道所称对象的国家范围；不是具体情报机关徽章。当前数据未证实具体机构，不能贴 MSS 等机关徽章。
- 权利：Commons 标记 PD-PRC-exempt、公有领域；国旗另有不依版权产生的使用规范。

未具名的中方情报机构仅显示国旗作为报道所称国家范围标识，节点与关系仍明确标为未证实；未添加国家安全部等具体机关徽章。

## 原帖互动控件

`social.js` 控制4个指标视图的切换与展开，支持左右方向键及Home/End切换标签。阅读量保留历史T4状态，缺失指标不填零。各视图在生成时按自身指标降序排列；无脚本与打印模式可阅读所有记录。
