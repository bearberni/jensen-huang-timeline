#!/usr/bin/env python3
"""Persist review-only candidates on an isolated branch and open/update its PR."""
import json, os, subprocess, sys
from pathlib import Path
from audit_candidates import save

def git(*args,check=True): return subprocess.run(['git',*args],check=check,text=True,capture_output=True).stdout.strip()
def gh(*args): return subprocess.run(['gh',*args],check=True,text=True,capture_output=True).stdout.strip()
def main():
    report=Path('reports/candidates.json')
    if not report.exists(): return
    incoming=json.loads(report.read_text())
    branch='automation/review'; base='gh-pages'
    git('fetch','origin',base)
    remote=git('ls-remote','origin','refs/heads/'+branch)
    existing=[]; oldsha=remote.split()[0] if remote else ''
    if oldsha:
        git('fetch','origin',branch)
        text=git('show',f'origin/{branch}:inbox/candidates.json',check=False)
        if text: existing=json.loads(text)
    known={x['id'] for x in existing}
    added=[]
    for candidate in incoming:
        if candidate['id'] not in known:
            added.append(candidate); known.add(candidate['id'])
    if not existing and not added: print('No candidates: no review commit.'); return
    # Preserve reviewer edits. Conflicts stop this job without changing the remote branch.
    if oldsha:
        git('switch','-C',branch,'origin/'+branch)
        git('merge','--no-edit','origin/'+base)
    else:
        git('switch','-C',branch,'origin/'+base)
    Path('inbox').mkdir(exist_ok=True)
    Path('inbox/candidates.json').write_text(json.dumps(existing+added,ensure_ascii=False,indent=2)+'\n')
    if added and Path('reports/state.json').exists(): Path('inbox/state.json').write_bytes(Path('reports/state.json').read_bytes())
    Path('inbox/README.md').write_text('# 待人工审核\n\n此目录不会进入页面构建。候选来源、正文差异和指标异常尚未作为事实采纳。\n\n先看 [自动初筛](audit.md)，再核读原始信源，记录陈述—证据对应关系、等级及限定。通过后编辑正式 data 文件，更新 data/automation/editorial-reviews.json，并运行全部检查；仅合并本队列不会更改页面结论。处理过的候选保留 ID 并修改 status，避免重复提示。\n')
    save(existing+added, Path.cwd(), Path('inbox'))
    if not git('status','--porcelain','--','inbox'):
        print('Queue audit unchanged; no push.'); return
    git('add','inbox')
    git('commit','-m',f'Audit review queue ({len(added)} new candidates)')
    git('push','origin',f'HEAD:refs/heads/{branch}')
    prs=json.loads(gh('pr','list','--head',branch,'--base',base,'--state','open','--json','number,url'))
    body=Path('reports/review-pr.md')
    body.write_text('每日采集发现需要人工核实的新来源、正文变化或指标异常。候选已隔离在 `inbox/candidates.json`，不会自动进入页面。\n\n请核对原始材料，按 `QUALITY.md` 记录审核结果；不要将页面可访问视为证据已核实。已批准的编辑内容须另行更新正式数据并通过发布检查。\n')
    if prs:
        print(prs[0]['url'])
    else: print(gh('pr','create','--base',base,'--head',branch,'--title','每日增量审计：待核来源与社交指标','--body-file',str(body)))
if __name__=='__main__': main()
