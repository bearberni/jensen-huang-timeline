#!/usr/bin/env python3
"""Read-only candidate triage. Never turns a lead into editorial approval."""
import argparse
from collections import Counter
import json
import html
import re
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from collect import canonical, write
from quality import ROOT, load, stamp

LABELS = {
    'blocked': '拦下：记录格式或对象有误',
    'primary_review': '优先核读：官方原文候选',
    'changed_review': '核对正文：来源页面有变化',
    'source_review': '核读：原文候选',
    'metric_hold': '暂缓：保留线上指标',
    'discovery_only': '仅作线索：须找到原始出处',
    'known_link': '已见链接：不重复增列信源',
    'resolved': '保留已有人工处置',
}
ID = re.compile(r'[0-9a-f]{64}')
NUMBER = re.compile(r'[0-9]+')

def public_key(url):
    if not isinstance(url, str) or re.search(r'[\s\x00-\x1f<>\\]', url):
        return None
    try:
        p = urlsplit(url)
        if p.scheme not in ('https', 'http') or not p.hostname or p.username is not None or p.password is not None:
            return None
        return canonical(url)
    except ValueError:
        return None

def policy(root):
    data = load(root, 'data/content.json')
    links = [s.get('url') for s in data['sources']]
    for row in data['timeline'] + data['documents']:
        links.extend(x.get('url') or x.get('href') for x in row.get('links', []))
    source_config = load(root, 'data/automation/sources.json')
    official = {s['url'] for s in source_config['feeds'] if s['kind'] == 'official'}
    if source_config.get('primary_discovery'):
        from primary_discovery import source_urls
        official.update(source_urls())
    return ({key for u in links if (key := public_key(u))},
            official,
            {p['key']: p for p in load(root,'data/social-engagement.json')['primary_records']},
            {p['id']: p for p in load(root,'data/social-hn.json')['verified_index']})

def decide(item, config):
    known, official_feeds, xposts, hnposts = config
    url = item.get('url')
    key = public_key(url)
    payload = item.get('payload')
    kind = item.get('kind')
    if not key or not isinstance(payload, dict) or not ID.fullmatch(str(item.get('id', ''))):
        return 'blocked', 'CAND001', '核对候选 ID、链接及数据结构。'
    if item.get('status') in ('reviewed', 'rejected'):
        return 'resolved', 'CAND002', '不覆盖人工意见。'
    if kind == 'new_source':
        if payload.get('source_kind') == 'discovery_only' or urlsplit(key).hostname == 'news.google.com':
            return 'discovery_only', 'SOURCE003', '搜索/RSS 中转不是正式证据；找到原文后再核对新增陈述。'
        if key in known:
            return 'known_link', 'CAND003', '已在正式数据中引用；仅去重链接，不判断已有陈述是否准确。'
        if payload.get('source_kind') == 'official' and payload.get('feed') in official_feeds:
            return 'primary_review', 'HUMAN001', '核读原文、核对日期和陈述支持范围；不自动定级。'
        return 'source_review', 'HUMAN001', '核对原始出处、日期、引用范围与等级。'
    if kind == 'source_changed':
        return 'changed_review', 'HUMAN001', '哈希变化不代表事实变化；核对正文及受影响陈述。'
    if kind in ('object_review', 'hn_object_review'):
        return 'metric_hold', 'METRIC002', '需核对平台对象、作者、发布时间及摘录，不覆盖现值。'
    if kind in ('metric_anomaly', 'hn_metric_anomaly'):
        obj = payload.get('response')
        if not isinstance(obj, dict):
            return 'blocked', 'CAND004', '候选缺少平台对象，不能复核。'
        query = urlsplit(key)
        if kind == 'metric_anomaly':
            m = re.search(r'/status/([0-9]+)(?:/|$)', query.path)
            rec = xposts.get(str(payload.get('record')))
            match = (query.hostname in ('x.com', 'twitter.com', 'www.x.com', 'www.twitter.com') and
                     m and rec and rec['id'] == m[1] == str(obj.get('id_str'))
                     and payload.get('source') == rec['source']['url'])
            posted = rec['posted_at'] if rec else None
        else:
            ids = parse_qs(query.query).get('id', [])
            rec = hnposts.get(int(ids[0])) if len(ids) == 1 and len(ids[0]) <= 20 and NUMBER.fullmatch(ids[0]) else None
            match = query.hostname == 'news.ycombinator.com' and rec and rec['id'] == obj.get('id')
            posted = rec['created_at_utc'] if rec else None
        if not match:
            return 'blocked', 'METRIC002', '平台、对象 ID 或原平台来源不匹配，保留线上指标。'
        try:
            if stamp(payload['captured_at']) < stamp(posted):
                raise ValueError
        except (KeyError, ValueError, TypeError, AttributeError):
            return 'blocked', 'TIME002', '候选采集时间无效或早于发布，保留线上指标。'
        return 'metric_hold', 'CAND005', '对象初检相符；异常值、原响应及真实采集时间仍须复核。'
    return 'blocked', 'CAND006', '未知候选类型，不进入发布。'

def audit(items, config):
    result = []
    seen = set()
    for index, value in enumerate(items, 1):
        item = value if isinstance(value, dict) else {}
        raw_id = str(item.get('id', ''))
        item_id = raw_id if ID.fullmatch(raw_id) else None
        if item_id and item_id in seen:
            decision, rule, action = 'blocked', 'ID001', '重复候选 ID；核对队列。'
        else:
            decision, rule, action = decide(item, config)
        if item_id: seen.add(item_id)
        payload = item.get('payload')
        title = payload.get('title') if isinstance(payload, dict) else None
        result.append(dict(index=index,id=item_id,decision=decision,rule=rule,action=action,
                           url=item.get('url') if public_key(item.get('url')) else None,
                           title=title[:180] if isinstance(title, str) else None, editorial_approval=False))
    return dict(schema_version=1, counts=dict(Counter(r['decision'] for r in result)), items=result)

def render(report):
    lines = ['# 候选自动审核', '', '只做规则初筛；不批准事实编辑、不升级证据、也不改写线上数据。',
             '合规的常规指标仍走原有自动发布流程。正式编辑仍按 QUALITY.md 人工确认。',
             '', f"共 {len(report['items'])} 条。", '']
    for key, label in LABELS.items():
        lines.append(f"- {label}：{report['counts'].get(key, 0)}")
    lines.extend(['', '## 优先看这些', '', '完整逐条结果见同目录的 audit.json；编号为 candidates.json 中从 1 开始的顺序。', ''])
    for key in ('primary_review','changed_review','blocked'):
        rows = [i for i in report['items'] if i['decision'] == key]
        if not rows: continue
        lines += [f"### {LABELS[key]}", '']
        for i in rows[-12:][::-1]:
            label = i['title'] or (urlsplit(i['url']).hostname if i['url'] else '') or ''
            # Keep only plain text in the Markdown preview; do not render links or mentions from the feed.
            label = re.sub(r'[^\w .\-：，。？！、（） ]+', ' ', label).strip().replace('_', ' ')
            preview = f' · {html.escape(label)}' if label else ''
            lines.append(f"- #{i['index']} · `{(i['id'] or 'invalid')[:12]}`{preview} · {i['action']}")
        if len(rows)>12: lines.append(f'- 另有 {len(rows)-12} 条见 audit.json。')
        lines.append('')
    return '\n'.join(lines)+'\n'

def save(items, root, output):
    report = audit(items, policy(root))
    write(output/'audit.json', report)
    (output/'audit.md').write_text(render(report), encoding='utf-8')
    return report

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('candidates', type=Path)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--output', type=Path, default=Path('reports/candidate-audit'))
    args = parser.parse_args()
    items = json.loads(args.candidates.read_text(encoding='utf-8'))
    if not isinstance(items, list): parser.error('candidate queue must be a JSON array')
    print(json.dumps(save(items,args.root,args.output)['counts'],ensure_ascii=False,sort_keys=True))

if __name__ == '__main__':
    main()
