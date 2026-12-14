"""Bind effective production costs/carry to individual captured city events."""
import re

import headless_opening as sim


class ProductionEvidence:
    """Each queue order locks its observed quote at entry; missing rows stop replay."""

    def __init__(self, initial, payload):
        source=payload.get("source")
        if source not in ("native_game","synthetic_test"):
            raise ValueError("explicit evidence kind required")
        if (payload.get("snapshot_fingerprint")!=initial.fingerprint or
                payload.get("map_id")!=initial.map_id or
                payload.get("ruleset")!=initial.ruleset or payload.get("game_speed")!=initial.game_speed):
            raise ValueError("production evidence belongs to another state")
        if source=="native_game":
            if initial.source!="captured" or initial.parent_sha256 is None or (
                    payload.get("save_sha256")!=initial.parent_sha256):
                raise ValueError("native quote cannot be replayed against a synthetic or different save")
            for name in ("profile_sha256","capture_sha256"):
                if not re.fullmatch(r"[0-9a-fA-F]{64}",str(payload.get(name,""))):
                    raise ValueError("missing native profile or capture fingerprint")
        elif initial.source!="synthetic":
            raise ValueError("synthetic production is not a native quote")
        if not isinstance(payload.get("quotes"),list) or not isinstance(payload.get("carry"),list):
            raise ValueError("missing quote or credit records")
        self.quotes=self._index(payload["quotes"])
        self.credits=self._index(payload["carry"])
        self.source=source

    @staticmethod
    def _index(records):
        result={}
        for row in records:
            index=row.get("order")
            if type(index) is not int or index<0 or index in result:
                raise ValueError("invalid or duplicate queue order")
            result[index]=dict(row)
        return result

    @staticmethod
    def _matching(records,state,job,index,kind):
        row=records.get(index)
        if row is None or (row.get("turn"),row.get("project"))!=(state.turn,job.id):
            raise ValueError(f"missing matching {kind} at T{state.turn} / {job.id} / order {index}")
        if row.get("population")!=state.population:
            raise ValueError(f"{kind} population differs")
        return row

    def quote(self,state,job,index):
        row=self._matching(self.quotes,state,job,index,"effective quote")
        cost=sim.amount(row["cost"],"effective production cost")
        if cost<=0 or (index==0 and state.production>=cost):
            raise ValueError("quote would imply unsupported instantaneous completion")
        return cost

    def carry(self,state,job,index,event):
        row=self._matching(self.credits,state,job,index,"credited overflow")
        observed=sim.amount(row["credit"],"credited overflow")
        gross=sim.amount(event["gross_production_above_cost"],"gross excess production")
        # Effective excess and credited carry are distinct; do not multiply
        # exported overshoot by a blanket policy or speed multiplier.
        if (observed<0 or observed>gross or
            sim.amount(row["gross_excess"],"captured gross excess")!=gross):
            raise ValueError("overflow arithmetic or capture mismatch")
        return observed
