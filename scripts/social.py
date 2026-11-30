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
        ('x_posts', 'X 原帖', 'social-x', '历史讨论入口'),
        ('hacker_news', 'HN 讨论楼', 'social-hn', '原讨论链接'),
        ('youtube', 'YouTube 视频', 'social-videos', '原视频链接'),
    ]
    out = '<div class="social-inventory" aria-label="社交资料收录数量">'
    for key, label, anchor, caption in records:
        out += f'<a class="social-count" href="{prefix}#{anchor}"><strong>{data["inventory"][key]}</strong><span>{label}</span><small>{caption}</small></a>'
    return out + '</div><p class="social-caption">以上为资料条目数；历史互动量另有时间与核实程度的限制。</p>'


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
    out = '<div class="social-block" id="social-platforms"><div class="social-block-head"><div><p class="social-kicker">HISTORICAL COUNTS</p><h3>平台历史统计</h3></div><span class="badge t4">T4 · 历史数据待核</span></div>'
    out += f'<p class="social-block-intro">六个平台合计 <strong>{_number(total)}</strong> 条。缺少可复算的采样与去重明细，不能据此比较平台舆论份额。</p><div class="social-platform-grid">'
    for item in data['platforms']:
        out += f'<div class="social-platform"><span>{_e(item["name"])}</span><strong>{_number(item["count"])}</strong><small>统计时点待核</small></div>'
    out += '</div><div class="social-snapshot-warning"><strong>时间标签不一致，互动数据仍待核。</strong><p>平台统计标注 2026 年 11 月 26 日 12:54 UTC；X 讨论表标注 11 月 16 日 19:31 UTC，却包含 11 月 23 日的复职帖。缺少对应的采集明细，无法将这些数值归入同一时点；它们不是当前热度。</p></div>'
    if short:
        out += '<p class="social-full-link"><a href="index.html#social-archive">查看回应、原帖和数据说明</a></p>'
    else:
        out += '<details class="social-method"><summary>统计口径与证据限制</summary><div class="social-method-content"><p>历史统计另列“原有 15,182 条、新增 268 条”，但未提供可核实的采样区间及去重明细，不能确认两组记录的覆盖范围。</p><p>账号汇总记 Musk 为 1 帖、152,826 赞；讨论表却有两帖，分别为 200,970 和 152,621 赞。这些数值不能合并为同一时点的总量。</p><p>收录数量受采样范围影响。个人公开表态不代表全体员工或股东；表达支持也不能代替本人签署联名信的证据。帖文与视频标题中涉及的指控，需要另行核实。</p></div></details>'
    return out + '</div>'


def _table(caption, headings, rows, klass=''):
    out = f'<div class="social-table-wrap {_e(klass)}" tabindex="0" role="region" aria-label="{_e(caption)}；小屏可横向滚动"><table class="social-table"><caption>{_e(caption)}</caption><thead><tr>'
    out += ''.join(f'<th scope="col">{_e(label)}</th>' for label in headings)
    out += '</tr></thead><tbody>'
    for row in rows:
        out += '<tr>' + ''.join(f'<td>{cell}</td>' for cell in row) + '</tr>'
    return out + '</tbody></table></div>'


def _voices(data):
    out = '<div class="social-block" id="social-voices"><div class="social-block-head"><div><p class="social-kicker">PUBLIC RESPONSES</p><h3>15 条公开回应与历史表态</h3></div><span class="social-context-label">摘录与译述</span></div>'

    def cards(items):
        result = '<div class="social-voice-grid">'
        for item in items:
            result += f'<article class="social-voice"><h4>{_e(item["label"])}</h4><blockquote>{_e(item["text"])}</blockquote>{_links(item["links"])}</article>'
        return result + '</div>'

    out += cards(data['public_responses'][:6])
    out += '<details class="social-more"><summary>查看其余 9 条公开回应</summary>' + cards(data['public_responses'][6:]) + '</details>'
    return out + '</div>'


def _post_tables(data):
    out = '<div class="social-block" id="social-x"><div class="social-block-head"><div><p class="social-kicker">X · ORIGINAL POSTS</p><h3>更多 X 讨论</h3></div><span class="badge t4">历史互动量 · T4</span></div><p class="social-block-intro">以下为历史收录的讨论入口。帖文摘录可能包含评论、玩笑或未经证实的指控；互动数字缺少可核实的采集时点，不代表当前热度。</p>'
    out += _table('X 讨论历史统计：互动量尚未核实', ['原排名', '账号', '帖文摘录', '历史点赞', '历史浏览'], [
        [str(item['rank']), _e(item['account_label']), _external(item['excerpt'], item['url']), _number(item['likes']), _number(item['views'])]
        for item in data['posts']
    ], 'social-post-table') + '</div>'
    out += '<div class="social-block" id="social-accounts"><div class="social-block-head"><div><p class="social-kicker">ACCOUNT INDEX</p><h3>公众账号历史汇总</h3></div><span class="badge t4">汇总口径 · T4</span></div><p class="social-block-intro">历史统计声称覆盖 136 个账号，但仅有 12 行明细；覆盖范围、分类与累计点赞未独立复算。Musk 账号汇总与上方讨论表的统计口径不一致，不能合并比较。</p><details class="social-more"><summary>展开 12 行账号汇总</summary>'
    out += _table('公众账号历史汇总：与讨论表的统计范围不同', ['人物／账号名', '账号', '历史类别', '历史帖数', '历史累计点赞'], [
        [_e(item['name']), _e(item['handle']), _e(item['category']), _number(item['posts']), _number(item['likes'])]
        for item in data['accounts']
    ]) + '</details></div>'
    out += '<div class="social-block" id="social-hn"><div class="social-block-head"><div><p class="social-kicker">HACKER NEWS</p><h3>8 个讨论楼</h3></div><span class="badge t4">历史分数 · T4</span></div><p class="social-block-intro">讨论链接及提交日期如下；分数来自未核实采集时点的历史记录，不代表当前数值。</p>'
    out += _table('Hacker News 讨论索引', ['讨论楼', '历史分数', '记录提交日期'], [
        [_external(item['title'], item['url']), _number(item['score']), _e(item['submission_date'])]
        for item in data['hacker_news']
    ]) + '</div>'
    out += '<div class="social-block" id="social-videos"><div class="social-block-head"><div><p class="social-kicker">YOUTUBE</p><h3>更多视频资料</h3></div><span class="badge t4">历史播放量 · T4</span></div><p class="social-block-intro">视频标题为检索时摘录，标题观点不代表本页结论；播放量来自未核实采集时点的历史记录，不代表当前数值。</p>'
    out += _table('YouTube 视频资料索引', ['标题摘录', '频道', '历史播放量'], [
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
    out = '<div class="post-metrics" aria-label="标注时刻的互动数据">'
    if m.get('likes') is not None:
        out += f'<span><b>{_number(m["likes"])}</b> 赞</span>'
    if not compact and m.get('conversation_count') is not None:
        out += f'<span><b>{_number(m["conversation_count"])}</b> {discussion}</span>'
    if m.get('reposts') is not None and not compact:
        out += f'<span><b>{_number(m["reposts"])}</b> 转帖</span>'
    return out + '</div>'


def _post(p, compact=False, anchor=True):
    pid = f' id="post-{_e(p["key"])}"' if anchor else ''
    portrait = '<img src="assets/jensen-portrait.jpg" alt="" loading="lazy">' if p['key'] == 'jensen-letter' else _e(p['initials'])
    out = f'<article{pid} class="primary-post tone-{p["tone"]}{" compact-post" if compact else ""}"><div class="post-top"><span class="post-avatar" aria-hidden="true">{portrait}</span><div class="post-author"><strong>{_e(p["author"])}</strong><span>{_e(p["handle"])} · X</span></div><span class="post-topic">{_e(p["topic"])}</span></div>'
    out += f'<time class="post-date" datetime="{p["posted_at"]}" title="{_e(p["posted_at"])} UTC">{_date(p["posted_at"])} 北京时间</time><h3>{_e(p["title"])}</h3><blockquote lang="en">“{_e(p["quote"])}”</blockquote><p class="post-summary">{_e(p["summary"])}</p>'
    if not compact and p.get('context'):
        out += f'<p class="post-context">{_e(p["context"])}</p>'
    out += _metrics(p)
    out += f'<div class="post-bottom">{_external("查看 X 原帖",p["url"])}<small title="{_e(p["captured_at"])}">数据截至 {_date(p["captured_at"])}</small></div></article>'
    if p['key'].startswith('nvidia-') and p.get('links'):
        out = out.replace('</article>', '<p class="post-official-document">'+_external('公司公告全文',p['links'][0])+'</p></article>')
    return out


def _axis_number(value):
    if value >= 10000:
        return f'{value / 10000:g}万'
    return f'{value:,}'


def _metric_axis(value):
    from math import log10
    magnitude = 10 ** int(log10(max(value, 1)))
    return int(next(n for n in [1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 7, 8, 9, 10] if n * magnitude >= value) * magnitude)


def _primary_chart(data, posts, short):
    comparison = json.loads((ROOT / 'data/social-engagement.json').read_text())
    labels = {'views': '阅读量', 'likes': '点赞', 'discussions': '讨论', 'reposts': '转帖'}
    units = {'views': '次阅读', 'likes': '赞', 'discussions': '次讨论', 'reposts': '次转帖'}
    subsets = {
        metric: sorted(
            [p for p in (comparison['historical_records'] if metric == 'views' else comparison['primary_records'])
             if p['metrics'][metric]['value'] is not None],
            key=lambda p: (-p['metrics'][metric]['value'], p['id'])
        ) for metric in labels
    }
    out = '<figure class="social-chart engagement-chart" id="social-engagement"><figcaption><p class="social-kicker">ENGAGEMENT</p><h3>原帖互动</h3></figcaption>'
    out += '<div class="engagement-tabs js-only" role="tablist" aria-label="原帖排序指标">'
    for metric, label in labels.items():
        selected = metric == 'likes'
        out += f'<button type="button" role="tab" id="engagement-tab-{metric}" data-engagement-tab="{metric}" aria-controls="engagement-{metric}" aria-selected="{str(selected).lower()}" tabindex="{0 if selected else -1}">{label}<span>{len(subsets[metric])}</span></button>'
    out += '</div><p id="engagementStatus" class="sr-only" role="status" aria-live="polite"></p>'
    short_keys = set(data['featured'] + data['positions'] + data['employee_sequence'] + ['musk-return', 'gavin-video'])
    for metric, label in labels.items():
        records = subsets[metric]
        total = len(records)
        limit = 6 if short else 8
        historical = metric == 'views'
        axis = _metric_axis(records[0]['metrics'][metric]['value']) if records else 1
        timing = '采集时点待核' if historical else comparison['primary_window']['label']
        status = f'{label}，{total} 条原帖，' + ('历史数据，T4，采集时点待核' if historical else timing)
        active = ' is-active' if metric == 'likes' else ''
        out += f'<div id="engagement-{metric}" class="engagement-panel{active}" data-engagement-panel="{metric}" data-count="{total}" data-status="{_e(status)}" role="tabpanel" aria-labelledby="engagement-tab-{metric}" tabindex="0"><div class="engagement-meta"><h4>{label}<span>{total} 条原帖</span></h4><div>'
        if historical:
            out += '<span class="badge t4">历史数据 · T4</span>'
        out += f'<span class="engagement-time">{_e(timing)}</span></div></div>'
        out += f'<div class="engagement-scale" aria-hidden="true"><span>0</span><span>{_axis_number(axis // 2)}</span><span>{_axis_number(axis)}</span></div><ol id="engagement-list-{metric}" class="engagement-list">'
        for i, p in enumerate(records, 1):
            value = p['metrics'][metric]['value']
            key = p.get('key')
            primary = posts.get(key)
            overflow = ' engagement-overflow' if i > limit else ''
            tone = primary['tone'] if primary else 'support'
            destination = ('index.html' if short and key not in short_keys else '') + '#post-' + key if primary else p['url']
            target = '' if primary else ' target="_blank" rel="noopener noreferrer"'
            title = p.get('short_title', p['title'])
            if '：' in title:
                title = title.split('：', 1)[1]
            author = '黄仁勋' if p['author'] == 'Jensen Huang' else p['author']
            out += f'<li class="engagement-row tone-{_e(tone)}{overflow}" data-post-id="{_e(p["id"])}" data-metric-value="{value}"><span class="engagement-rank" aria-hidden="true">{i:02d}</span><div class="engagement-copy"><strong>{_e(author)}</strong><a class="engagement-title" href="{_e(destination)}"{target}>{_e(title)}</a><div class="engagement-post-links">{_external("原帖", p["url"])}'
            if not primary and not historical:
                context_key = p.get('context_primary_key')
                if context_key:
                    prefix = 'index.html' if short and context_key not in short_keys else ''
                    context_label = 'Musk 回复的原帖' if context_key == 'musk-petition' else 'Garry Tan 引用的原帖'
                    out += f'<a href="{prefix}#post-{_e(context_key)}">{context_label}</a>'
            out += f'</div></div><div class="engagement-quant"><strong aria-label="{_number(value)}{units[metric]}">{_number(value)}</strong><span class="engagement-track" aria-hidden="true"><span style="width:{value/axis*100:.4f}%"></span></span><div class="engagement-other">'
            for other, other_label in [('likes', '赞'), ('discussions', '讨论'), ('replies', '回复'), ('reposts', '转帖')]:
                other_value = p['metrics'].get(other, {}).get('value')
                if other != metric and other_value is not None:
                    out += f'<span>{_number(other_value)} {other_label}</span>'
            out += '</div></div></li>'
        out += '</ol>'
        if total > limit:
            out += f'<button class="engagement-expand js-only" type="button" data-engagement-expand aria-expanded="false" aria-controls="engagement-list-{metric}">展开全部 {total} 条</button>'
        out += '</div>'
    return out + '<p class="engagement-source-link"><a href="#social-source-method">数据与来源</a></p></figure>'


def _positions(data, posts, short=False):
    out = '<div class="social-block" id="social-positions"><div class="social-block-head"><div><p class="social-kicker">WHAT PEOPLE DISAGREED ABOUT</p><h3>争论焦点</h3></div></div><div class="social-position-grid">'
    for key in data['positions']:
        p=posts[key]
        if short:
            out+=f'<article id="post-{key}" class="social-brief tone-{p["tone"]}"><p class="post-topic">{_e(p["topic"])}</p><h4>{_e(p["author"])}</h4><p>{_e(p["summary"])}</p><div class="post-bottom">{_external("查看 X 原帖",p["url"])}<span>{_number(p["metrics"]["likes"])} 赞</span></div></article>'
        else:
            out += _post(p)
    return out+'</div></div>'


def _employee(data, posts, short):
    out = '<div class="social-block employee-story" id="social-employee"><div class="social-block-head"><div><p class="social-kicker">ONE PERSON · THREE STATEMENTS</p><h3>Darrell Dai：一次离职决定的后续</h3></div></div><p class="social-block-intro">从宣布离开，到自述办理离职，再到欢迎黄仁勋回归并反思自己的决定。</p><div class="employee-sequence">'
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
    out = '<div class="social-block" id="social-propagation"><div class="social-block-head"><div><p class="social-kicker">FOLLOW THE QUOTE</p><h3>视频的引用传播</h3></div></div>'
    chains=data['quote_chains'][:1] if short else data['quote_chains']
    for chain in chains:
        first,last=posts[chain['original']],posts[chain['quoted_by']]
        delay=chain['delay_seconds'];hours,remain=divmod(delay,3600);minutes,seconds=divmod(remain,60)
        delay_label=(f'{hours} 小时 ' if hours else '')+f'{minutes} 分 {seconds} 秒后'
        out += f'<div class="quote-chain"><article id="post-{_e(first["key"])}" class="quote-origin"><span class="video-mark" aria-hidden="true">▶</span><div><p class="post-topic">原视频帖 · {int(first["video_seconds"])} 秒</p><h4>{_e(first["author"])}</h4><time datetime="{first["posted_at"]}">{_date(first["posted_at"],True)} 北京时间</time><p>{_e(first["summary"])}</p>{_metrics(first)}{_external("在 X 查看原视频",first["url"])}</div></article><div class="quote-connector"><span>{delay_label}</span><b>引用此帖</b></div>'
        out += _post(last,compact=True)+'</div>'
    return out+'</div>'


def _hn_discussion(short):
    path=ROOT/'data/social-hn.json'
    if not path.exists():
        return ''
    data=json.loads(path.read_text())
    out='<div class="social-block" id="social-hn-primary"><div class="social-block-head"><div><p class="social-kicker">HACKER NEWS · DISCUSSION</p><h3>Hacker News 讨论</h3></div></div><p class="social-block-intro">各讨论楼保留独立采集时间</p><div class="hn-stories">'
    for thread in data['selected_threads']:
        out+=f'<article class="hn-story"><div class="hn-story-top"><span class="hn-mark" aria-hidden="true">Y</span><div><h4>{_external(thread["label"],thread["discussion_url"])}</h4><span>{_number(thread["score"])} 分 · {_number(thread["comment_count"])} 条评论 · {_date(thread["captured_at_utc"])} 北京时间</span></div></div>'
        for c in thread['comments'][:1 if short else 2]:
            out+=f'<div class="hn-comment"><p class="hn-angle">{_e(c["angle"])}</p><p>{_e(c["summary_zh"])}</p><div class="hn-comment-by">{_external("@"+c["author"]+" · 原评论",c["permalink"])}<time datetime="{c["created_at_utc"]}">{_date(c["created_at_utc"])}</time></div></div>'
        out+='</article>'
    return out+'</div></div>'


def _legacy_archive(data):
    out='<details class="social-legacy" id="social-archive"><summary>更多回应与讨论资料</summary><div class="social-legacy-content"><p class="social-caption">其他公开回应、讨论及视频入口。表内未核实采集时点的历史互动数据标为 T4，不代表当前热度。</p>'
    out+=_voices(data)+_post_tables(data)
    out+='<details class="social-more"><summary>平台历史统计与数据说明</summary>'+_platforms(data,False)+'</details>'
    return out+'</div></details>'


def render_social(short=False):
    data=json.loads((ROOT/'data/social-primary.json').read_text())
    posts={p['key']:p for p in data['posts']}
    out='<section class="section social-section'+(' social-short' if short else '')+'" id="reactions"><span id="gossip" class="social-anchor" aria-hidden="true"></span><div class="section-head"><div><p class="eyebrow">SOCIAL CONVERSATION · PRIMARY SOURCES</p><h2>社交现场：支持、澄清与回归</h2><p class="section-intro">行业表态、员工动向与社区讨论。</p></div></div>'
    out+='<nav class="social-story-nav" aria-label="社交内容导航"><a href="#social-featured"><span>关键原帖</span><b>表态与澄清</b></a><a href="#social-employee"><span>11/15–23</span><b>员工决定的后续</b></a><a href="#social-propagation"><span>引用路径</span><b>视频如何传播</b></a><a href="#social-hn-primary"><span>社区讨论</span><b>具体分歧与理由</b></a></nav>'
    out+='<div class="primary-post-grid" id="social-featured">'+''.join(_post(posts[key],compact=short) for key in data['featured'])+'</div>'
    out+=_primary_chart(data,posts,short)
    out+=_positions(data,posts,short)
    out+=_employee(data,posts,short)
    out+=_chains(data,posts,short)
    if not short:
        out+='<div class="social-block" id="social-more-posts"><div class="social-block-head"><div><p class="social-kicker">MORE PRIMARY VOICES</p><h3>更多行业表态与联署原帖</h3></div></div><div class="primary-post-grid more-posts">'+''.join(_post(posts[key],compact=True) for key in data['additional'])+'</div></div>'
    out+=_hn_discussion(short)
    out+='<details class="social-method" id="social-source-method"><summary>数据与来源</summary><div class="social-method-content"><p>X 原站可能要求登录；长帖摘录限于可读取部分。</p><p>点赞、讨论和转帖采用各原帖最近一次有效记录，逐帖采集时间见数据明细。未返回的数值不计为零；回复数另列，不与讨论数混排。</p><p>阅读量来自 16 条历史记录，记为 T4：采集标签同时出现 11/16 19:31 UTC 与 11/26 12:54 UTC，前者却包含 11/23 之后的帖子，因此无法确认统一采集时点。阅读量视图中的点赞也来自同一份历史记录，未拼入后续采集的数值。</p><p>原帖可确认账号的公开表态；帖内事实须另行举证。收录帖文和 HN 评论不代表全平台排名或整体立场。阅读量不是独立读者数；原帖、引用帖的互动分别统计，不合并计算人数或支持率。</p><p><a href="data/social-engagement.json" download>互动数据明细</a> · <a href="data/social-primary.json" download>原帖内容</a> · <a href="data/social-hn.json" download>HN 讨论与评论明细</a></p></div></details>'
    if short:
        out+='<p class="social-full-link"><a class="secondary-button" href="index.html#social-more-posts">继续读行业原帖与完整社交档案</a></p>'
    else:
        out+=_legacy_archive(json.loads((ROOT/'data/social.json').read_text()))
    return out+'</section>'
