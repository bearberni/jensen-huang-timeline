"""Accessible, source-bound visual components shared by both static editions."""
from html import escape
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
E = lambda x: escape(str(x), quote=True)

def ext(label, url):
    return f'<a href="{E(url)}" target="_blank" rel="noopener noreferrer">{E(label)}</a>'

def render_portrait():
    return '''<div class="hero-visual"><figure class="archive-portrait"><img src="assets/jensen-portrait.jpg" width="1311" height="1748" alt="黄仁勋于2026年4月30日在斯坦福大学参加交流活动的资料照片" fetchpriority="high"><figcaption>资料照片 · 2026-04-30，斯坦福大学<br><a href="https://commons.wikimedia.org/wiki/File:Jensen_huang_stanford_2026-04-30_009_(cropped).jpg" target="_blank" rel="noopener noreferrer">Anders Eidesvik / Commons 裁剪版</a> · <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener noreferrer">CC BY 4.0</a></figcaption></figure><aside class="hero-aside"><h2>当前状态</h2><p><strong>已复职，调查仍继续。</strong><br>行政列单已有官方文件；匿名情报判断仍需公开证据。</p></aside></div>'''

def render_doc_previews():
    docs=[
      ('document-cotton.png','Cotton 的调查请求','2025-10-13 发信 · 10-14 公开','两页信函的第一页。直接确认要求调查，信中引用的指控仍须另行举证。','https://www.cotton.senate.gov/wp-content/uploads/media/doc/101325lutnickletter.pdf'),
      ('document-doj.png','商务部／司法部联合声明','2026-11-16 署日 · 网页11-17发布','两页声明的第一页。明确调查分工；开展调查不等于罪名成立。','https://www.justice.gov/opa/media/1472536/dl?inline'),
      ('document-entity-list.png','实体清单最终规则','2026-11-23 生效 · 11-25 刊登','原PDF公报76148页；BIS标题在中栏下部，同页保留前项FAA规则。共三页。','https://www.govinfo.gov/content/pkg/FR-2026-11-25/pdf/2026-23999.pdf')]
    out='<div class="document-previews">'
    for file,title,date,body,url in docs:
        out+=f'<figure class="document-preview"><a class="document-image" href="{E(url)}" target="_blank" rel="noopener noreferrer" aria-label="打开{E(title)}原始PDF"><img src="assets/{E(file)}" width="600" height="777" alt="{E(title)}的真实PDF首页预览" loading="lazy"></a><figcaption><p class="doc-type">{E(date)}</p><h3>{E(title)}</h3><p>{E(body)}</p>{ext("打开官方 PDF ↗",url)}</figcaption></figure>'
    return out+'</div><p class="visual-caption">点击文件预览阅读完整原文。调查请求、调查启动和责任认定分别以文件中的具体表述为准。</p>'

def render_progress():
    v = json.loads((ROOT/'data/visuals.json').read_text())
    out = '<section class="section" id="overview"><div class="section-head"><div><p class="eyebrow">THREE PARALLEL RECORDS</p><h2>三条线，看清进展</h2><p class="section-intro">公司治理、出口监管与情报说法并行发展。沿每一行阅读，点击节点查看日期、来源和证据边界。</p></div><p class="section-note">日期按区段排列，间距不代表时长；三条线不表示因果关系。</p></div><div class="track-scroll" tabindex="0" aria-label="三轨事件图；小屏可横向滚动"><div class="track-chart"><div class="track-axis"><span>记录类型</span>'
    out += ''.join(f'<span>{E(p)}</span>' for p in v['periods'])+'</div>'
    for lane in v['lanes']:
        out += f'<div class="track-lane {E(lane["id"])}"><div class="track-label"><span aria-hidden="true">{E(lane["number"])}</span><h3>{E(lane["label"])}</h3><p>{E(lane["scope"])}</p></div>'
        for cell in lane['cells']:
            out += '<div class="track-cell">'
            if not cell:
                out += '<span class="track-empty" aria-label="本图未列重点事件">—</span>'
            for point in cell:
                out += f'<details class="track-point"><summary><time>{E(point["date"])}</time><span class="track-point-title">{E(point["title"])}</span><span class="track-grade {E(point["grade"].lower())}">{E(point["grade"])}</span><span class="track-expand" aria-hidden="true">+</span></summary><div class="track-detail"><p>{E(point["body"])}</p>{ext(point["source_label"],point["url"])}</div></details>'
            out += '</div>'
        out += '</div>'
    return out+'</div></div><p class="visual-caption">实线边框表示文件或公开动作；虚线边框涉及媒体转述的未公开判断。展开后可直接查看原始出处。</p></section>'

def render_grade_bar(counts, total):
    labels={'T1':'原始材料','T2':'可归属报道','T3':'未独立核实','T4':'待核实'}
    out='<div class="grade-distribution" role="img" aria-label="'+E('，'.join(f'{g} {counts[g]}条' for g in labels))+'">'
    for g,label in labels.items():
        out+=f'<div class="grade-segment {g.lower()}" style="flex:{counts[g]}" title="{g} {label}：{counts[g]}条"><span>{g}</span></div>'
    out+='</div><p class="visual-caption">色带面积按记录条数计算，反映资料构成，不代表某项指控成立的概率。</p>'
    return out

def render_network(short=False):
    """Render a complete, zoomable node-link map with source-backed edges."""
    import unicodedata
    v = json.loads((ROOT/'data/relationships.json').read_text())
    nodes = {n['id']: n for n in v['nodes']}
    relations = v['relations']
    layout = v['presentation']
    width, height = layout['width'], layout['height']
    out = '<section class="section relationship-section" id="network"><div class="section-head"><div><p class="eyebrow">PEOPLE &amp; RELATIONSHIPS</p><h2>人物关系图</h2><p class="section-intro">从黄仁勋出发，连起董事会、公开表态、Megaspeed 与调查机构。点人物看关联，点连线看原始出处。</p></div><p class="section-note">实线表示公开动作或文件记载；虚线保留报道与未证实指控的区别。</p></div><div class="network-frame" id="networkFrame"><div class="network-toolbar"><div class="network-legend"><span><i class="network-line t1"></i>T1 原始材料</span><span><i class="network-line t2"></i>T2 报道</span><span><i class="network-line t3"></i>T3 未独立核实</span></div><div class="network-controls js-only" role="group" aria-label="关系图显示控制"><button type="button" data-map-zoom="out" aria-label="缩小关系图">−</button><output id="networkZoom" aria-label="关系图缩放比例">100%</output><button type="button" data-map-zoom="in" aria-label="放大关系图">+</button><button type="button" id="networkReset">全图</button><button type="button" id="networkFullscreen" aria-pressed="false">全屏</button></div></div>'
    out = out.replace('<button type="button" id="networkReset">全图</button>', '<button type="button" id="networkReset">全图</button><button type="button" id="networkCenter" aria-label="放大黄仁勋周围的主要关系">中心</button>')
    out += f'<div class="network-stage" id="networkStage" tabindex="0" aria-label="人物关系图画布；拖动或用方向键移动，双指或加减号缩放"><svg class="relationship-map" id="relationshipMap" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="group" aria-label="14个人物与机构，14段直接关系" data-width="{width}" data-height="{height}"><title>黄仁勋事件人物关系总览</title><desc>黄仁勋居中，董事会和过渡管理者在左侧；Alice Huang与Megaspeed在右侧，监管与调查机构在下方。每段关系可打开来源。匿名情报指控使用虚线，不表示已确认隶属关系。</desc><defs><pattern id="networkDots" x="0" y="0" width="28" height="28" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" class="network-dot"/></pattern>'
    for grade in ['t1','t2','t3']:
        out += f'<marker id="networkArrow-{grade}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M 1 1 L 9 5 L 1 9" class="network-arrow {grade}"/></marker>'
    huang = layout['nodes']['huang']
    for ident, pos in layout['nodes'].items():
        if pos.get('image'):
            x, y, r = pos['x'], pos['y'], pos['radius'] - 3
            shape = f'<rect x="{x-r}" y="{y-r}" width="{2*r}" height="{2*r}" rx="15"/>' if nodes[ident]['kind'] == 'institution' else f'<circle cx="{x}" cy="{y}" r="{r}"/>'
            out += f'<clipPath id="networkPortraitClip-{E(ident)}">{shape}</clipPath>'
    out += f'</defs><rect class="network-paper" x="-2000" y="-2000" width="5300" height="4800"/><rect class="network-dot-field" x="0" y="0" width="{width}" height="{height}" fill="url(#networkDots)"/><circle class="network-center-halo" cx="{huang["x"]}" cy="{huang["y"]}" r="83"/>'
    for r in relations:
        edge = layout['edges'][r['id']]
        x, y = edge['label']
        label = edge['text']
        units = sum(1 if unicodedata.east_asian_width(c) in 'WF' else .55 for c in label)
        label_width = round(units*17 + 54)
        marker = '' if r['kind'] == 'reported' else f' marker-end="url(#networkArrow-{r["grade"].lower()})"'
        out += f'<a href="#relation-{E(r["id"])}" class="network-edge {E(r["grade"].lower())}" data-map-relation="{E(r["id"])}" data-subject="{E(r["subject"])}" data-object="{E(r["object"])}" data-label="{E(label)}" aria-label="{E(r["title"])}，{E(r["grade"])}，查看原始出处"><title>{E(r["title"])} · {E(r["date"])} · {E(r["grade"])}</title><path class="network-edge-hit" d="{E(edge["path"])}"/><path class="network-edge-line" d="{E(edge["path"])}"{marker}/><g class="network-edge-caption" transform="translate({x},{y})"><rect x="{-label_width/2}" y="-17" width="{label_width}" height="34" rx="6"/><text class="network-edge-label" x="-16" y="6" text-anchor="middle">{E(label)}</text><text class="network-edge-grade" x="{label_width/2-20}" y="5" text-anchor="middle">{E(r["grade"])}</text></g></a>'
    for ident in layout['node_order']:
        n, pos = nodes[ident], layout['nodes'][ident]
        x, y, radius = pos['x'], pos['y'], pos['radius']
        image_class = 'has-logo' if pos.get('image_fit') == 'contain' else 'has-photo'
        out += f'<a href="#actor-{E(ident)}" id="actor-{E(ident)}" class="network-node {E(n["kind"])} {image_class} {"central" if ident == "huang" else ""}" data-map-node="{E(ident)}" data-label="{E(n["label"])}" data-role="{E(n["role"])}" data-x="{x}" data-y="{y}" aria-label="{E(n["label"])}，{E(pos["subtitle"])}，高亮直接关系"><title>{E(n["label"])} · {E(pos["subtitle"])}</title><circle class="network-node-ring" cx="{x}" cy="{y}" r="{radius+5}"/>'
        if n['kind'] == 'institution':
            out += f'<rect class="network-node-body" x="{x-radius}" y="{y-radius}" width="{radius*2}" height="{radius*2}" rx="18"/>'
        else:
            out += f'<circle class="network-node-body" cx="{x}" cy="{y}" r="{radius}"/>'
        if pos.get('image'):
            contain = pos.get('image_fit') == 'contain'
            ix, iy, iw, ih = pos.get('image_box', [-.88, -.88, 1.76, 1.76] if contain else [-1, -1, 2, 2])
            aspect = pos.get('image_position', 'xMidYMid') + (' meet' if contain else ' slice')
            out += f'<image href="{E(pos["image"])}" x="{x+radius*ix:.2f}" y="{y+radius*iy:.2f}" width="{radius*iw:.2f}" height="{radius*ih:.2f}" preserveAspectRatio="{E(aspect)}" clip-path="url(#networkPortraitClip-{E(ident)})"/>'
        elif n['kind'] == 'person':
            out += f'<g class="network-person-symbol" transform="translate({x},{y})" aria-hidden="true"><circle cx="0" cy="-10" r="11"/><path d="M -22 20 C -23 -4 23 -4 22 20 Z"/></g>'
        else:
            out += f'<text class="network-symbol" x="{x}" y="{y+7}" text-anchor="middle">{E(pos["symbol"])}</text>'
        first_label_y = y + radius + (27 if ident == 'huang' else 25)
        for index, label in enumerate(pos['labels']):
            out += f'<text class="network-node-label" x="{x}" y="{first_label_y+index*23}" text-anchor="middle">{E(label)}</text>'
        out += f'<text class="network-node-role" x="{x}" y="{first_label_y+len(pos["labels"])*23}" text-anchor="middle">{E(pos["subtitle"])}</text></a>'
    out += '</svg></div><div class="network-bottom"><p class="network-gesture js-only">拖动看关系 · 双指或 + / − 缩放 · 全图看总览</p><div class="network-locate js-only"><label for="networkLocate">定位人物／机构</label><select id="networkLocate"><option value="all">全部关系</option>'
    for n in v['nodes']:
        out += f'<option value="{E(n["id"])}">{E(n["label"])}</option>'
    out += '</select></div></div></div><div class="network-selection js-only"><p id="networkSelection" role="status" aria-live="polite">14 个人物与机构 · 14 段关系</p><button type="button" id="networkClear" hidden>清除高亮</button></div><div id="networkRelated" class="network-related js-only" aria-label="高亮对象的直接关系"></div><div class="network-evidence" id="networkEvidence"><p class="network-evidence-empty js-only" id="networkEvidenceEmpty">点击图中连线，查看这段关系的日期、原始出处与关键限定。</p>'
    for r in relations:
        out += f'<details class="network-record relationship-evidence" id="relation-{E(r["id"])}" data-relation-record="{E(r["id"])}"><summary><span class="badge {E(r["grade"].lower())}">{E(r["grade"])}</span><span>{E(r["title"])}</span></summary><div class="network-record-content"><div><p class="network-record-date">{E(r["date"])}</p><p>{E(r["body"])}</p><p class="network-record-boundary"><strong>证据边界：</strong>{E(r["boundary"])}</p></div><div class="network-record-sources"><h3>原始出处</h3>' + ''.join(ext(s['label'], s['url']) for s in r['sources']) + f'<a class="network-permalink" href="#relation-{E(r["id"])}">此关系永久链接</a></div></div></details>'
    out += '</div><p class="visual-caption">图中关系分开举证；复职、私人关系、调查和法律责任不能相互替代。人物使用资料照片，组织使用官方标识或机构照片；国旗仅标明报道所称国家，不指认具体情报机关。<a href="data/relationships.json" download>下载关系与出处数据</a></p>'
    out += '<details class="network-credits"><summary>照片与机构图片来源</summary><ul>' + ''.join('<li>'+ext(c["label"],c["url"])+'</li>' for c in v.get("image_credits",[])) + '</ul><p>资料图片用于识别人和机构，不表示图中关系已获图片权利人确认。</p></details>'
    if short:
        out += '<p class="short-cta"><a href="index.html#evidence-questions">查看四项核心问题的证据边界</a></p>'
    return out + '</section>'


def render_t4_followup(data, short=False):
    audited=[e for e in data['timeline'] if e['stable_id'] in ['F-002-b','F-081','F-088','F-099','F-136']]
    if not any(e.get('followup_audit') for e in audited):return ''
    out='<details class="archive-details audit-followup" id="t4-followup"><summary>此前 5 条待核记录的补核：1 条升为 T1，4 条保留 T4</summary><p class="archive-intro">此表跟踪此前指定的五条记录，不是当前全部T4目录。官方信函补齐了调查请求的证据。四条历史报价取得了分钟级对照，但分钟收盘值不能还原当时精确到秒的实时响应，成交量也有未解决的异常。</p><div class="table-scroll"><table><thead><tr><th>原记录 / UTC 时点</th><th>旧报价</th><th>同分钟 Close</th><th>结论</th></tr></thead><tbody>'
    comparisons=[('F-081','11-16 14:54','160.64','160.3100','旧价落在该分钟范围内；实时价与累计量仍待核'),('F-088','11-16 19:31','156.12','156.0350','旧价落在该分钟范围内；实时价与累计量仍待核'),('F-099','11-18 13:42','160.40','160.2423','160.40 对应前一分钟 13:41 的 Close，不能移动时间后视作原快照已证实'),('F-136','11-25 12:41','147.21','147.2395','旧价落在该分钟范围内；精确实时响应尚未恢复')]
    prefix='index.html' if short else ''
    out+=f'<tr><td><a href="{prefix}#F-002-b">2025-10-13 发信 / 10-14 公开</a></td><td colspan="2">Cotton 官方信函 + Reuters 原稿</td><td><span class="badge t1">T4 → T1</span> 仅确认发信要求调查</td></tr>'
    for ident,time,old,close,conclusion in comparisons:
        out+=f'<tr><td><a href="{prefix}#{ident}">{time}</a></td><td>${old}</td><td>${close}</td><td><span class="badge t4">保留 T4</span> {conclusion}</td></tr>'
    out+='</tbody></table></div><p class="visual-caption">另可复算：11-24 19:59 EST 盘后分钟 Close 为 $151.9531，相对常规收盘 $155.38 为 −2.21%（T2 历史分钟字段）；这不验证次日盘前快照。<a href="data/nvda-minute-audit-comparison.csv" download>分钟对照 CSV</a> · <a href="data/nvda-minute-audit-provenance.json">来源与口径</a></p></details>'
    return out
