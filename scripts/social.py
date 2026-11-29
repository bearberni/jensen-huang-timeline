"""Render primary social posts, their context, and dated platform metrics."""
from html import escape
import json
from pathlib import Path
from datetime import datetime, timezone, timedelta

ROOT = Path(__file__).resolve().parents[1]


def _e(value):
    return escape(str(value), quote=True)


def _external(label, url):
    return f'<a href="{_e(url)}" target="_blank" rel="noopener noreferrer">{_e(label)}</a>'


def _links(items):
    return '<div class="social-links">' + ''.join(
        _external(item['label'], item['url']) for item in items
    ) + '</div>'


def _number(value):
    return f'{int(value):,}'


def _inventory(data, short):
    prefix = 'index.html' if short else ''
    records = [
        ('public_responses', '公开回应', 'social-voices', '公司、本人及各方表态'),
        ('x_posts', 'X 原帖', 'social-x', '旧版热帖索引'),
        ('hacker_news', 'HN 讨论楼', 'social-hn', '原讨论链接'),
        ('youtube', 'YouTube 视频', 'social-videos', '原视频链接'),
    ]
    out = '<div class="social-inventory" aria-label="完整档案当前收录数量">'
    for key, label, anchor, caption in records:
        out += f'<a class="social-count" href="{prefix}#{anchor}"><strong>{data["inventory"][key]}</strong><span>{label}</span><small>{caption}</small></a>'
    return out + '</div><p class="social-caption">以上是完整档案可逐项查看的条目数；下方点赞、浏览和平台语料数量是旧版快照，两者的证据状态不同。</p>'


def _featured(data, short):
    prefix = 'index.html' if short else ''
    out = '<div class="social-featured" aria-label="三类公开回应与证据范围">'
    for item in data['featured']:
        out += f'<article class="social-feature"><div class="social-card-meta"><span class="badge {item["grade"].lower()}">{item["grade"]}</span><span>{_e(item["kind"])}</span><time datetime="{item["date"]}">{item["date"]}</time></div><h3>{_e(item["title"])}</h3><p>{_e(item["body"])}</p><p class="social-boundary">{_e(item["boundary"])}</p>'
        out += _links(item['links'])
        out += f'<a class="social-record-link" href="{prefix}#{_e(item["event_id"])}">查看对应时间线记录</a></article>'
    return out + '</div>'


def _platforms(data, short):
    total = sum(item['count'] for item in data['platforms'])
    out = '<div class="social-block" id="social-platforms"><div class="social-block-head"><div><p class="social-kicker">ARCHIVED COUNTS</p><h3>六个平台的旧版数量</h3></div><span class="badge t4">T4 · 旧快照未复算</span></div>'
    out += f'<p class="social-block-intro">六行算术合计 <strong>{_number(total)}</strong> 条。这是旧表所列数字的加总，不是本次新增采集，也不能换算为平台舆论份额。</p><div class="social-platform-grid">'
    for item in data['platforms']:
        status = '旧称刷新 396/400' if item['name'] == 'X' else '沿用旧快照'
        out += f'<div class="social-platform"><span>{_e(item["name"])}</span><strong>{_number(item["count"])}</strong><small>{status}</small></div>'
    out += '</div><div class="social-snapshot-warning"><strong>时间标签冲突，互动指标继续待核。</strong><p>旧平台表标注 11-26 12:54 UTC，X 热帖榜标注 11-16 19:31 UTC，却收录了 11-23 复职帖。公开仓库未附采集明细；点赞、浏览、分数和播放量均不是当前数值。</p></div>'
    if short:
        out += '<p class="social-caption">旧版另记“15,182 条旧帖 + 268 条新帖”，采集和去重方法未复核。</p><p class="social-full-link"><a href="index.html#gossip">查看完整平台表、原帖和口径说明</a></p>'
    else:
        out += _table('旧版平台采集表', ['平台', '旧表条数', '旧版刷新说明'], [
            [_e(item['name']), _number(item['count']), _e(item['legacy_status'])]
            for item in data['platforms']
        ], 'social-platform-table')
        out += '<details class="social-method"><summary>查看时间、采样及汇总口径的未决问题</summary><div class="social-method-content">'
        for limit in data['limitations']:
            out += f'<p><strong>{_e(limit["title"])}：</strong>{_e(limit["text"])}</p>'
        out += '<p>旧版另记“15,182 条旧帖 + 268 条新帖”。此处保留该档案注释，未据此确认增量采集或去重结果。</p></div></details>'
    return out + '</div>'


def _table(caption, headings, rows, klass=''):
    out = f'<div class="social-table-wrap {_e(klass)}" tabindex="0" role="region" aria-label="{_e(caption)}；小屏可横向滚动"><table class="social-table"><caption>{_e(caption)}</caption><thead><tr>'
    out += ''.join(f'<th scope="col">{_e(label)}</th>' for label in headings)
    out += '</tr></thead><tbody>'
    for row in rows:
        out += '<tr>' + ''.join(f'<td>{cell}</td>' for cell in row) + '</tr>'
    return out + '</tbody></table></div>'


def _voices(data):
    out = '<div class="social-block" id="social-voices"><div class="social-block-head"><div><p class="social-kicker">PUBLIC RESPONSES</p><h3>15 条公开回应与历史表态</h3></div><span class="social-context-label">摘录与译述</span></div><p class="social-block-intro">保留旧版全部 15 条回应。按当时身份和日期阅读；官方声明、媒体转述与个人表态的证明范围不同。</p>'

    def cards(items):
        result = '<div class="social-voice-grid">'
        for item in items:
            result += f'<article class="social-voice"><h4>{_e(item["label"])}</h4><blockquote>{_e(item["text"])}</blockquote>{_links(item["links"])}</article>'
        return result + '</div>'

    out += cards(data['public_responses'][:6])
    out += '<details class="social-more"><summary>查看其余 9 条公开回应</summary>' + cards(data['public_responses'][6:]) + '</details>'
    return out + '</div>'


def _post_tables(data):
    out = '<div class="social-block" id="social-x"><div class="social-block-head"><div><p class="social-kicker">X · ORIGINAL POSTS</p><h3>16 条 X 热帖原始索引</h3></div><span class="badge t4">互动量 · T4</span></div><p class="social-block-intro">保留旧榜顺序、截断帖文和原链接。下列标题包含评论、玩笑或未经证实的指控，仅用于辨认原帖；本页不据此确认指控。所有互动数字均为未复算的旧快照。</p>'
    out += _table('X 热帖旧榜：点赞与浏览均未复算', ['旧排名', '账号', '原索引帖文', '旧点赞', '旧浏览'], [
        [str(item['rank']), _e(item['account_label']), _external(item['excerpt'], item['url']), _number(item['likes']), _number(item['views'])]
        for item in data['posts']
    ], 'social-post-table') + '</div>'
    out += '<div class="social-block" id="social-accounts"><div class="social-block-head"><div><p class="social-kicker">ACCOUNT INDEX</p><h3>公众账号的旧版汇总</h3></div><span class="badge t4">汇总口径 · T4</span></div><p class="social-block-intro">旧版称覆盖 136 个账号，展示前 12 行。当前保留这 12 行；覆盖范围、分类与累计点赞未独立复算。Musk 汇总与上方热帖榜口径不一致，不能合并比较。</p><details class="social-more"><summary>展开 12 行账号汇总</summary>'
    out += _table('旧版公众账号汇总：不可与热帖榜视作同一快照', ['人物／账号名', '账号', '旧版类别', '旧帖数', '旧累计点赞'], [
        [_e(item['name']), _e(item['handle']), _e(item['category']), _number(item['posts']), _number(item['likes'])]
        for item in data['accounts']
    ]) + '</details></div>'
    out += '<div class="social-block" id="social-hn"><div class="social-block-head"><div><p class="social-kicker">HACKER NEWS</p><h3>8 个讨论楼</h3></div><span class="badge t4">旧分数 · T4</span></div><p class="social-block-intro">保留旧版所列的讨论链接与提交日期；分数沿用旧快照，不是当前值。</p>'
    out += _table('Hacker News 讨论索引', ['讨论楼', '旧分数', '旧录提交日期'], [
        [_external(item['title'], item['url']), _number(item['score']), _e(item['submission_date'])]
        for item in data['hacker_news']
    ]) + '</div>'
    out += '<div class="social-block" id="social-videos"><div class="social-block-head"><div><p class="social-kicker">YOUTUBE</p><h3>6 条视频原始索引</h3></div><span class="badge t4">旧播放量 · T4</span></div><p class="social-block-intro">保留旧版搜索结果中的截断标题及链接。标题的断言不构成本页结论；播放量沿用旧快照。</p>'
    out += _table('YouTube 视频旧版索引', ['原索引视频标题', '频道', '旧播放量'], [
        [_external(item['title'], item['url']), _e(item['channel']), _number(item['views'])]
        for item in data['youtube']
    ]) + '</div>'
    return out


def _date(iso, seconds=False):
    d = datetime.fromisoformat(iso.replace('Z', '+00:00')).astimezone(timezone(timedelta(hours=8)))
    return d.strftime('%m/%d %H:%M:%S' if seconds else '%m/%d %H:%M')


def _metrics(p, compact=False):
    m = p['metrics']
    discussion = '回复' if p['metric_fields']['conversation_count'] == 'reply_count' else '讨论'
    out = f'<div class="post-metrics" aria-label="采集时的互动数据"><span><b>{_number(m["likes"])}</b> 赞</span>'
    if not compact:
        out += f'<span><b>{_number(m["conversation_count"])}</b> {discussion}</span>'
    if m.get('reposts') is not None and not compact:
        out += f'<span><b>{_number(m["reposts"])}</b> 转帖</span>'
    return out + '</div>'


def _post(p, compact=False, anchor=True):
    pid = f' id="post-{_e(p["key"])}"' if anchor else ''
    portrait = '<img src="assets/jensen-portrait.jpg" alt="" loading="lazy">' if p['key'] == 'jensen-letter' else _e(p['initials'])
    out = f'<article{pid} class="primary-post tone-{p["tone"]}{" compact-post" if compact else ""}"><div class="post-top"><span class="post-avatar" aria-hidden="true">{portrait}</span><div class="post-author"><strong>{_e(p["author"])}</strong><span>{_e(p["handle"])} · X</span></div><span class="post-topic">{_e(p["topic"])}</span></div>'
    out += f'<time class="post-date" datetime="{p["posted_at"]}" title="{_e(p["posted_at"])} UTC">{_date(p["posted_at"])} 北京时间</time><h3>{_e(p["title"])}</h3><blockquote lang="en">“{_e(p["quote"])}”</blockquote><p class="post-summary">{_e(p["summary"])}</p>'
    if not compact:
        out += f'<p class="post-context">{_e(p["context"])}</p>'
    out += _metrics(p)
    out += f'<div class="post-bottom">{_external("查看 X 原帖",p["url"])}<small title="{_e(p["captured_at"])}">采集 {_date(p["captured_at"])}</small></div></article>'
    if p['key'].startswith('nvidia-') and p.get('links'):
        out = out.replace('</article>', '<p class="post-official-document">'+_external('公司公告全文',p['links'][0])+'</p></article>')
    return out


def _primary_chart(data, posts, short):
    keys = data['chart'][:6] if short else data['chart']
    maximum = max(posts[k]['metrics']['likes'] for k in keys)
    prefix = 'index.html' if short else ''
    labels = {'jensen-letter':('黄仁勋','感谢支持'), 'nvidia-return':('NVIDIA','复职公告'), 'musk-petition':('Musk','请愿表态'), 'musk-return':('Musk','引用欢迎视频'), 'dai-leave':('Darrell Dai','决定离开'), 'altman-return':('Sam Altman','回应复职'), 'cz-resignation':('CZ','批评辞任决定'), 'sweeney-innovation':('Tim Sweeney','创新与开发者')}
    out = '<figure class="social-chart" id="social-engagement"><figcaption><p class="social-kicker">ENGAGEMENT · ORIGINAL POSTS</p><h3>哪些具体帖子获得了更多互动？</h3><p>精选原帖的点赞快照。柱长采用同一线性尺度；点击查看对应内容。</p></figcaption><div class="social-chart-scale" aria-hidden="true"><span>0</span><span>60 万</span><span>120 万赞</span></div><div class="social-bar-list">'
    # Fixed 1.2M axis keeps the same scale in the full and TLDR editions.
    for key in keys:
        p = posts[key]; who, what = labels[key]; likes = p['metrics']['likes']
        present_in_short = data['featured'] + data['positions'] + data['employee_sequence'] + ['musk-return','gavin-video']
        destination = '#post-'+key if not short or key in present_in_short else prefix+'#post-'+key
        out += f'<a class="social-bar-row tone-{p["tone"]}" href="{destination}" aria-label="{_e(who)}，{_e(what)}，{likes}赞"><span class="social-bar-label"><b>{_e(who)}</b><small>{_e(what)}</small></span><span class="social-bar-track"><span class="social-bar-fill" style="width:{likes/1200000*100:.4f}%"></span></span><strong>{_number(likes)}</strong></a>'
    out += '</div><p class="social-chart-note">数据采集：11/29 21:55–22:01 北京时间。仅比较这些具体帖子，不代表全平台热度排名、独立人数或支持率。</p></figure>'
    return out


def _positions(data, posts, short=False):
    out = '<div class="social-block" id="social-positions"><div class="social-block-head"><div><p class="social-kicker">WHAT PEOPLE DISAGREED ABOUT</p><h3>争论的理由是什么？</h3></div></div><div class="social-position-grid">'
    for key in data['positions']:
        p=posts[key]
        if short:
            out+=f'<article id="post-{key}" class="social-brief tone-{p["tone"]}"><p class="post-topic">{_e(p["topic"])}</p><h4>{_e(p["author"])}</h4><p>{_e(p["summary"])}</p><div class="post-bottom">{_external("查看 X 原帖",p["url"])}<span>{_number(p["metrics"]["likes"])} 赞</span></div></article>'
        else:
            out += _post(p)
    return out+'</div></div>'


def _employee(data, posts, short):
    out = '<div class="social-block employee-story" id="social-employee"><div class="social-block-head"><div><p class="social-kicker">ONE PERSON · THREE UPDATES</p><h3>Darrell Dai：一次离职决定的后续</h3></div></div><p class="social-block-intro">从宣布离开，到自述办理离职，再到欢迎黄仁勋回归并反思自己的决定。三个原帖连起来看，才保留了立场变化。</p><div class="employee-sequence">'
    for key in data['employee_sequence']:
        p=posts[key]
        out += f'<div class="employee-step"><span class="employee-date">{_date(p["posted_at"])} 北京时间</span>'
        if short:
            out+=f'<article id="post-{key}" class="social-brief tone-employee"><h4>{_e(p["title"])}</h4><p>{_e(p["summary"])}</p><div class="post-bottom">{_external("查看 X 原帖",p["url"])}<span>{_number(p["metrics"]["likes"])} 赞</span></div></article>'
        else:
            out+=_post(p)
        out+='</div>'
    out += '</div><p class="social-caption">以上是 Dai 本人的公开自述。11/23 欢迎回归的是黄仁勋；这些帖子的已读部分没有确认 Dai 重新入职。</p></div>'
    return out


def _chains(data, posts, short):
    out = '<div class="social-block" id="social-propagation"><div class="social-block-head"><div><p class="social-kicker">FOLLOW THE QUOTE</p><h3>一段视频，怎样进入另一位人物的帖子？</h3></div></div><p class="social-block-intro">原平台保留了明确的引用对象，可以沿原帖回看传播路径。</p>'
    chains=data['quote_chains'][:1] if short else data['quote_chains']
    for chain in chains:
        first,last=posts[chain['original']],posts[chain['quoted_by']]
        delay=chain['delay_seconds'];hours,remain=divmod(delay,3600);minutes,seconds=divmod(remain,60)
        delay_label=(f'{hours} 小时 ' if hours else '')+f'{minutes} 分 {seconds} 秒后'
        out += f'<div class="quote-chain"><article id="post-{_e(first["key"])}" class="quote-origin"><span class="video-mark" aria-hidden="true">▶</span><div><p class="post-topic">原视频帖 · {int(first["video_seconds"])} 秒</p><h4>{_e(first["author"])}</h4><time datetime="{first["posted_at"]}">{_date(first["posted_at"],True)} 北京时间</time><p>{_e(first["summary"])}</p>{_metrics(first)}{_external("在 X 查看原视频",first["url"])}</div></article><div class="quote-connector"><span>{delay_label}</span><b>引用此帖</b></div>'
        out += _post(last,compact=True)+'</div>'
    return out+'<p class="social-caption">连线只表示实际引用关系；两帖互动不能相加为独立触达人数，也不能把点赞差额解释为引用带来的净增量。</p></div>'


def _hn_discussion(short):
    path=ROOT/'data/social-hn.json'
    if not path.exists():
        return ''
    data=json.loads(path.read_text())
    out='<div class="social-block" id="social-hn-primary"><div class="social-block-head"><div><p class="social-kicker">HACKER NEWS · DISCUSSION</p><h3>技术社区具体在争论什么？</h3></div></div><p class="social-block-intro">三个讨论楼里的不同观点；链接直接到原评论。分数与评论数为 11/29 22:04–22:05 北京时间的官方接口快照。</p><div class="hn-stories">'
    for thread in data['selected_threads']:
        out+=f'<article class="hn-story"><div class="hn-story-top"><span class="hn-mark" aria-hidden="true">Y</span><div><h4>{_external(thread["label"],thread["discussion_url"])}</h4><span>{_number(thread["score"])} 分 · {_number(thread["comment_count"])} 条评论</span></div></div>'
        for c in thread['comments'][:1 if short else 2]:
            out+=f'<div class="hn-comment"><p class="hn-angle">{_e(c["angle"])}</p><p>{_e(c["summary_zh"])}</p><div class="hn-comment-by">{_external("@"+c["author"]+" · 原评论",c["permalink"])}<time datetime="{c["created_at_utc"]}">{_date(c["created_at_utc"])}</time></div></div>'
        out+='</article>'
    return out+'</div><p class="social-caption">评论为编辑精选，不是抽样调查；没有评论分数的字段，不称“最高赞”。HN 分数与 X 点赞采用不同机制，分别呈现。</p></div>'


def _legacy_archive(data):
    out='<details class="social-legacy" id="social-archive"><summary>历史回应、旧榜与视频索引</summary><div class="social-legacy-content"><p class="social-caption">以下保留此前网页收录的材料，便于追溯。正文上方采用本次读取的原帖与数据；旧表的数值保留其历史属性，不覆盖为新值。</p>'
    out+=_voices(data)+_post_tables(data)
    out+='<details class="social-more"><summary>展开旧平台采集表与口径说明</summary>'+_platforms(data,False)+'</details>'
    return out+'</div></details>'


def render_social(short=False):
    data=json.loads((ROOT/'data/social-primary.json').read_text())
    posts={p['key']:p for p in data['posts']}
    out='<section class="section social-section'+(' social-short' if short else '')+'" id="reactions"><span id="gossip" class="social-anchor" aria-hidden="true"></span><div class="section-head"><div><p class="eyebrow">SOCIAL CONVERSATION · PRIMARY SOURCES</p><h2>社交现场：支持、澄清与回归</h2><p class="section-intro">读本人说了什么，看讨论如何变化。原帖、互动数据和前后语境放在一起。</p></div><p class="section-note">原帖核读与互动采集<br><b>2026-11-29 · 北京时间</b></p></div>'
    out+='<nav class="social-story-nav" aria-label="社交内容导航"><a href="#social-featured"><span>关键原帖</span><b>表态与澄清</b></a><a href="#social-employee"><span>11/15–23</span><b>员工决定的后续</b></a><a href="#social-propagation"><span>引用路径</span><b>视频如何传播</b></a><a href="#social-hn-primary"><span>社区讨论</span><b>具体分歧与理由</b></a></nav>'
    out+='<div class="primary-post-grid" id="social-featured">'+''.join(_post(posts[key],compact=short) for key in data['featured'])+'</div>'
    out+=_primary_chart(data,posts,short)
    out+=_positions(data,posts,short)
    out+=_employee(data,posts,short)
    out+=_chains(data,posts,short)
    if not short:
        out+='<div class="social-block" id="social-more-posts"><div class="social-block-head"><div><p class="social-kicker">MORE PRIMARY VOICES</p><h3>更多行业表态与联署原帖</h3></div></div><div class="primary-post-grid more-posts">'+''.join(_post(posts[key],compact=True) for key in data['additional'])+'</div></div>'
    out+=_hn_discussion(short)
    out+='<details class="social-method" id="social-source-method"><summary>原帖与互动数据怎样核对？</summary><div class="social-method-content"><p>每张卡片提供本人或官方账号的原帖链接。X 原站可能要求登录；本次正文、作者、时间与指标通过其官方公开嵌入接口读取。长帖截断时，仅摘录实际返回的部分。</p><p>点赞取自 favorite_count，主帖的“讨论”对应 conversation_count；视频原帖引用对象返回 reply_count 时单列为“回复”。它们是采集时返回的快照，可能存在平台缓存。主帖未返回转帖数或浏览量的字段保持为空。</p><p>原帖是“该账号发布这项表态”的直接证据，不自动证明帖内涉及的所有外部事实。精选不等于完整平台样本；不把点赞或评论相加为人数、支持率或因果贡献。</p><p><a href="data/social-primary.json" download>下载原帖摘录、逐条采集时间与证据元数据</a> · <a href="data/social-hn.json" download>下载 HN 讨论与原评论索引</a></p></div></details>'
    if short:
        out+='<p class="social-full-link"><a class="secondary-button" href="index.html#social-more-posts">继续读行业原帖与完整社交档案</a></p>'
    else:
        out+=_legacy_archive(json.loads((ROOT/'data/social.json').read_text()))
    return out+'</section>'
