# 共享页面资源

完整版与 TLDR 共用 site.css、site.js、market.css、market.js、visuals.css、visuals.js 和 social.css。

site.js 提供事件和来源筛选、历史锚点兼容与章节导航；market.js 提供收盘价格比较。所有页面内容及静态数据表在禁用 JavaScript 时仍可阅读。

visuals.js 控制2026-11-29更新的真实 SVG 节点连线图，提供人物与连线高亮、原始出处详情、缩放、拖动、双指缩放、全屏、定位、键盘操作及深链接恢复。图谱由 `data/relationships.json` 构建，保留14个节点、14条关系及其证据边界；此前按人物筛选的卡片浏览器已被该图替代。全屏时出处详情进入图框，打印时恢复全图。

social.css 为原帖内容、互动快照、HN 讨论与评论，以及折叠旧档提供响应式样式。当前主内容来自 `data/social-primary.json` 的21条精选 X 原帖（含2条 `quoted_tweet` 视频对象）和 `data/social-hn.json` 的3楼6评论；原帖内容与数据以平台官方接口为依据。`data/social.json` 保留旧档追溯。

## 照片授权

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
