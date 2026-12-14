"""Compare captured ordinary native purchase targets with a simulator menu.

No Lua execution, price generation, ownership mutation or verification of the
truth of capture labels. Use only independently pinned same-action contexts.
"""
import re
import headless_opening as sim

IDENTITY = ("map_sha256", "profile_sha256", "start_sha256", "action_prefix_sha256",
            "turn", "player", "city_id", "city_center")
SHA = re.compile(r"[0-9a-f]{64}")


def _plot(xy):
    if (not isinstance(xy,(tuple,list)) or len(xy)!=2
            or any(type(v) is not int or v < 0 for v in xy)):
        raise ValueError("invalid plot coordinates")
    return tuple(xy)


def _context(context):
    try:
        values = tuple(context[k] for k in IDENTITY)
    except (TypeError, KeyError) as exc:
        raise ValueError("incomplete capture identity") from exc
    if (not all(isinstance(v,str) and SHA.fullmatch(v) for v in values[:4])
            or type(values[4]) is not int or values[4] < 1
            or type(values[5]) is not int or values[5] < 0
            or type(values[6]) is not str or not values[6].strip()):
        raise ValueError("invalid capture identity")
    return values[:-1]+(_plot(values[-1]),)


def compare(native, model, expected):
    frozen = _context(expected)
    if (_context(native) != frozen or _context(model) != frozen
            or native.get("phase") != "local_player_pre_action"
            or model.get("phase") != "local_player_pre_action"
            or native.get("mode") != "ordinary_plot_purchase"):
        raise ValueError("not the same ordinary pre-action purchase frame")
    listed, model_menu = native.get("targets"),model.get("menu")
    if type(listed) is not list or type(model_menu) is not list:
        raise ValueError("missing target or menu list, not a verified empty list")
    native_gold = sim.amount(native.get("treasury"),"native treasury")
    model_gold = sim.amount(model.get("treasury"),"simulator treasury")
    def prices(rows, side):
        out={}
        for row in rows:
            if not isinstance(row,dict):
                raise ValueError("invalid "+side+" purchase entry")
            xy=_plot(row.get("xy"))
            if xy in out:
                raise ValueError("duplicate "+side+" plot target")
            q=sim.amount(row.get("cost"),side+" quote")
            if q==0:
                raise ValueError("nonpositive "+side+" purchase quote")
            out[xy]=q
        return out
    shown, offered = prices(listed,"native"), prices(model_menu,"simulator")
    affordable = {xy:q for xy,q in shown.items() if q<=native_gold}
    if any(q>model_gold for q in offered.values()):
        raise ValueError("simulator executable menu includes an unaffordable purchase")
    common = affordable.keys() & offered.keys()
    return dict(treasury_delta_milli=model_gold-native_gold,
                listed_native=tuple(sorted(shown)),
                affordable_native=tuple(sorted(affordable)),
                executable_model=tuple(sorted(offered)),
                affordable_native_not_modeled=tuple(sorted(affordable.keys()-offered.keys())),
                model_not_native_listed=tuple(sorted(offered.keys()-shown.keys())),
                model_listed_but_native_unaffordable=tuple(sorted(
                    (offered.keys() & shown.keys())-affordable.keys())),
                quote_delta_milli={xy:offered[xy]-shown[xy] for xy in sorted(common)
                                   if offered[xy]!=shown[xy]})
