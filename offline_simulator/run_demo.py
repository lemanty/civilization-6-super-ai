"""End-to-end T60 exercise against project-authored synthetic data only."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
from headless_campaign_city_seed import seed_city
from headless_campaign_economy import SETTLER
from headless_campaign_world import CampaignWorld, Unit
from headless_offline_full_campaign import run_campaign


def demo():
    catalog = json.loads((ROOT / "data/synthetic_catalog.json").read_text(encoding="utf-8"))
    points = [(x,0) for x in range(7)]
    sites = {(0,0), (4,0)}
    tiles = {xy: dict(terrain="land", resource=None, safe=True, occupied=False,
                      owner=-1, site_allowed=xy in sites) for xy in points}
    world = CampaignWorld(tiles=tiles, edges={(a,b):1 for a,b in zip(points,points[1:])},
                          sight={a:[b for b in points if abs(a[0]-b[0])<=4] for a in points},
                          settlers=[Unit("founder",(0,0),2,2)], visible=points[:5], layout="axial")
    def rates(food, production, science=0):
        return dict(food=food, production=production, gold=0, science=science, culture=0, faith=0)
    def factory(event, *, capital):
        x,y = event["xy"]
        return seed_city(catalog=catalog, city_id=event["city_id"], center=(x,y),
                         center_yields=rates(4,4), owned_plots={(x+1,y):rates(2,2,1)}, housing=6,
                         growth_thresholds={"1":8,"2":13,"3":19}, turn=event["turn"],
                         capital=capital, source="synthetic", map_id="public-synthetic-demo",
                         layout="axial", initial_project=None, initial_project_cost=None)
    def queue(_turn, cities, *_):
        city = cities[0]
        return {city["id"]:SETTLER} if len(cities)==1 and SETTLER in dict(city["production_options"]) else {}
    return run_campaign(world,catalog,city_factory=factory,queue_policy=queue,
                        terrain_scores={"land":1},settler_max_moves=2,initial_treasury=0,
                        use_production_menu=True)


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--trace", type=Path, help="write the full trace to a new JSON file")
    args=parser.parse_args()
    result=demo()
    if args.trace:
        with args.trace.open("x", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.write("\n")
    print(json.dumps(dict(source="synthetic", turn=result["turn"], cities=result["final_city_count"],
                          training_ready=result["training_ready"]), indent=2))


if __name__=="__main__":
    main()
