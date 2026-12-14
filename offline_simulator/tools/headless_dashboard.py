"""Offline standalone Chinese dashboard. No browser, network or game required."""
import argparse
import html
import json
import math
from pathlib import Path
import sys

def esc(value):
    if value is None:
        return "—"
    if isinstance(value, float):
        return format(value, ".3f").rstrip("0").rstrip(".")
    if isinstance(value, (dict, list, tuple)):
        value = json.dumps(value, ensure_ascii=False)
    return html.escape(str(value), quote=True)

def table(headers, rows):
    return '<div class="scroll"><table><thead><tr>'+''.join(f'<th>{esc(x)}</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{esc(x)}</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'

def chart(simulations, keys, label):
    tracks = []
    for run in simulations:
        points=[]
        for event in run.get("trajectory",[]):
            x=event.get("turn")
            y=next((event[k] for k in keys if k in event),None)
            if type(x) in (int,float) and type(y) in (int,float) and math.isfinite(x) and math.isfinite(y):
                points.append((x,y))
        if points:
            tracks.append((run["policy"], points))
    if not tracks:
        return f"<p>没有记录逐回合{esc(label)}；不绘制推断曲线。</p>"
    values=[point for _,line in tracks for point in line]
    lo=min(y for _,y in values)
    hi=max(y for _,y in values)
    x0=min(x for x,_ in values)
    x1=max(x for x,_ in values)
    series=[]
    palette=("#1d4ed8","#be185d","#047857","#92400e","#6d28d9")
    for i,(name,points) in enumerate(tracks):
        coords=" ".join(f"{55+550*(x-x0)/max(1,x1-x0):.2f},{150-125*(y-lo)/max(1,hi-lo):.2f}" for x,y in points)
        color=palette[i%len(palette)]
        series.append(f'<g><title>{esc(name)}</title><polyline points="{coords}" fill="none" stroke="{color}" stroke-width="3"/></g>')
    legend=" · ".join(f'<span style="color:{palette[i%len(palette)]}">● {esc(name)}</span>' for i,(name,_) in enumerate(tracks))
    return f'<svg role="img" aria-label="{esc(label)}" viewBox="0 0 640 190"><path d="M55 20V150H605" fill="none" stroke="#64748b"/><text x="2" y="31">{esc(hi)}</text><text x="2" y="151">{esc(lo)}</text><text x="50" y="175">T{esc(x0)}</text><text x="570" y="175">T{esc(x1)}</text>{"".join(series)}</svg><p>{legend}</p>'

def render(sweep, campaign=None):
    if sweep.get("schema")!="civ6-headless-grouped-sweep-v1" or sweep.get("simulation_only") is not True:
        raise ValueError("Expected simulation-only grouped sweep")
    header='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'"><title>文明 6 · 离线策略实验台</title><style>
:root{color-scheme:light}*{box-sizing:border-box}body{margin:0;color:#17263d;background:#eef2f8;font:16px/1.55 system-ui,sans-serif}main{max-width:1100px;margin:auto;padding:clamp(16px,4vw,44px)}header{background:#17263d;color:#fff;padding:28px;border-radius:18px;margin-bottom:18px}h1{margin:0;font-size:clamp(25px,5vw,40px)}h2{font-size:23px}h3{font-size:18px}.badge{color:#111;background:#fcd34d;border-radius:20px;padding:3px 11px;display:inline-block;font-weight:700}section{background:#fff;padding:20px;border-radius:14px;margin:18px 0}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(168px,1fr));gap:12px}.card{background:#e8effe;padding:15px;border-radius:12px}.card b{display:block;font-size:26px;color:#1943a0}.scroll{overflow:auto}table{border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:left;padding:9px;border-bottom:1px solid #dbe4f0;min-width:74px}th{background:#edf2fa}summary{cursor:pointer;font-weight:700;padding:10px 0}svg{width:min(100%,720px);display:block}svg text{font:12px system-ui}p{margin:10px 0;color:inherit}
</style><main><header><span class="badge">合成模拟 · 不是实机成绩</span><h1>文明 6 · 离线策略实验台</h1><p>先比较取舍，再挑需要进游戏复验的策略。没有启动游戏，也没有生成真实训练标签。</p></header>'''
    headline="".join(f'<div class="card"><b>{esc(sweep[key])}</b>{name}</div>' for key,name in (
        ("ranked_combos","权重 × 开局评估次数"),("unique_weight_configurations","权重配置"),("unique_snapshots","合成开局快照")))
    out=[header,'<section><h2>短程权重筛选</h2><div class="cards">'+headline+'</div>']
    rows=[]
    for k,name in (("tune","调参组"),("check","留出检查组")):
        v=sweep["metrics_by_split"][k]
        rows.append([name,v["n"],v["mean_score_delta"],f'{v["wins"]} / {v["ties"]} / {v["losses"]}',
                     f'{v["baseline_completions"]} → {v["candidate_completions"]}',v["mean_finish_turn_delta"],
                     f'{esc(v["mean_gold_spent_baseline"])} → {esc(v["mean_gold_spent_candidate"])}',
                     f'{esc(v["mean_ending_gold_baseline"])} → {esc(v["mean_ending_gold_candidate"])}'])
    out.append('<p>分差与完成回合差均为候选减基线；完成回合差为正意味着候选更慢。留出组也使用合成快照。</p>'+table(
        ["分组","样本","均分差","胜 / 平 / 负","项目完成数","平均晚几回合","平均花费金币","平均期末金币"],rows))
    rows=[]
    for r in sweep["comparisons"]:
        b,c,d=r["baseline"],r["candidate"],r["first_different_action"]
        rows.append([r["case"],"调参" if r["split"]=="tune" else "留出",b["score"],c["score"],r["score_delta"],r["finish_turn_delta"],
                     b["gold_stock"],c["gold_stock"],None if d is None else f'T+{d["index"]}: {d["baseline"]} → {d["candidate"]}'])
    out.append('<details><summary>查看逐场景比较与首次行动分歧</summary>'+table(
        ["场景","分组","基线分","候选分","分差","完成回合差","基线期末金币","候选期末金币","首次分歧"],rows)+'</details></section>')
    if campaign:
        if campaign.get("schema")!="civ6-headless-campaign-report-v1" or campaign.get("simulation_only") is not True:
            raise ValueError("Expected simulation-only campaign")
        runs=campaign["simulations"]
        out.append(f'<section><h2>T{esc(campaign["end_turn"])} · 单首都队列推演</h2><p>没有战斗、外交、移动、科技或其他城市。完成移民不等于已建城。此模块无胜负结论。</p>')
        out.append(table(["策略","完成项目数","期末人口","期末金币","花费金币","最低金币"],(
            [r["policy"],r["projects_completed"],*(r["end_state"][k] for k in ("population","gold_stock","gold_spent","min_gold_stock"))] for r in runs)))
        out.append('<details open><summary>每回合金币</summary>'+chart(runs,("gold_stock","treasury","gold"),"金币")+'</details>')
        out.append('<details open><summary>每回合人口</summary>'+chart(runs,("campaign_population","population"),"人口")+'</details>')
        out.append('<details><summary>查看完成项目的回合</summary>'+table(["策略","序号","项目","完成回合"],(
            [r["policy"],m["queue_index"]+1,m["project"],m["completed_turn"]] for r in runs for m in r["milestones"]))+'</details>')
        for k,label in (("benchmark","相同快照吞吐"),("diverse_benchmark","多配置吞吐")):
            if campaign.get(k):
                out.append(f'<details><summary>{label}：本次离线实测</summary>'+table(["字段","实测值"],campaign[k].items())+'</details>')
        out.append("</section>")
    else:
        out.append('<section><h2>60 回合推演</h2><p>没有输入队列报告，本页不显示 60 回合数据。</p></section>')
    return "".join(out)+"</main></html>"

def main():
    from headless_robust_sweep import report
    p=argparse.ArgumentParser(description=__doc__)
    group=p.add_mutually_exclusive_group()
    group.add_argument("--campaign-json",type=Path)
    group.add_argument("--campaign-demo",action="store_true")
    args=p.parse_args()
    campaign=None
    if args.campaign_json:
        campaign=json.loads(args.campaign_json.read_text(encoding="utf-8-sig"))
    elif args.campaign_demo:
        import headless_campaign as c
        initial,projects,_=c.demo()
        policies=("fixed-baseline","economy-candidate")
        campaign=dict(schema="civ6-headless-campaign-report-v1",simulation_only=True,end_turn=60,
            simulations=[c.campaign(initial,projects,60,policy,trace=True) for policy in policies],
            benchmark=c.benchmark(initial,projects,60,policies[0],1000,3),
            diverse_benchmark=c.diverse_benchmark())
    result=render(report(),campaign)
    sys.stdout.buffer.write(result.encode("utf-8"))
    return 0

if __name__=="__main__":
    sys.exit(main())
