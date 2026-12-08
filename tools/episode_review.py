"""Rebuild a compact review of every completed or failed attempt from its own events."""
import json
from pathlib import Path

OUT=Path("runs/multimap-t60")
def review():
    history={}
    controls={}
    active=None
    rows=[]
    for line in (OUT/"events.jsonl").read_text(encoding="utf8").splitlines():
        e=json.loads(line)
        if e["stage"]=="loading":
            active=[]
        if active is None:continue
        active.append(e)
        if e["stage"] not in ("failed","endpoint","worker_upgrade"):continue
        start=active[0]
        row=dict(start=start["time"],slot=start["slot"],mode=start["mode"],outcome=e["stage"],
                 last_turn=max((r.get("turn",0) for r in active),default=0))
        if e["stage"]=="endpoint":
            key=(e["map_id"],e.get("protocol"),e.get("expansion_policy"),tuple(e["features"]))
            score=e["development"]["total"]
            row.update(turn=60,seconds=e["seconds"],score=score,cities=e["cities"],
                       capital_held=bool(e["development"]["raw"]["capital_held"]),
                       founding_turn=next((r["turn"] for r in active if r["stage"]=="founded"),None),
                       earlier_same_features=history.get(key),route_block_checks=sum(r.get("action")=="no_visible_safe_route" for r in active))
            row["finding"]=("首都失守，优先测试受威胁时防守" if not row["capital_held"] else
                            "终局不足三城，检查开拓者出队与落城" if row["cities"]<3 else
                            "达到三城并保住首都，保留作对照")
            if e["mode"]=="heuristic":
                controls[key]=row.copy()
            elif e["mode"]=="capital_guard" and key in controls:
                base=controls[key]
                row.update(baseline_score=base["score"],score_delta=round(score-base["score"],2),
                           city_delta=row["cities"]-base["cities"],capital_recovered=row["capital_held"] and not base["capital_held"])
            history[key]=score
        else:
            row["finding"]=e.get("error",e.get("reason","分支中断"))
        rows.append(row)
        active=None
    target=OUT/"episode_reviews.jsonl"
    temp=target.with_suffix(".tmp")
    temp.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows),encoding="utf8")
    temp.replace(target)
    return rows

if __name__=="__main__":
    review()
