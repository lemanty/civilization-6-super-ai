"""Conservative offline plot-yield calculator for native table exports.

Only the six direct additive yield columns are evaluated. Totals are known
contributions, not authoritative UI yields; None means no valid terrain basis.
Absent optional plot fields are unknown (use explicit None for verified absence).
Known zero-row components require a matching identity row. Context supplies IDs
in governor/promotions/era/policies/dedications and optionally a stable plot_id.
An observed effect is an already measured additive delta, not an inferred game
rule: {kind, id, plot_id, evidence, requires:{...}, yield_deltas:{YIELD_*:n}}.
Requirements for collection-valued context are exact sets, not subsets. Unknown
types, conditional/replacement semantics, and unmodeled context stay visible.
"""
from collections.abc import Mapping
import math

YIELDS = ("YIELD_FOOD", "YIELD_PRODUCTION", "YIELD_GOLD", "YIELD_SCIENCE",
          "YIELD_CULTURE", "YIELD_FAITH")
COMPONENTS = (
    ("terrain", "Terrains", "TerrainType", "Terrain_YieldChanges"),
    ("feature", "Features", "FeatureType", "Feature_YieldChanges"),
    ("resource", "Resources", "ResourceType", "Resource_YieldChanges"),
    ("improvement", "Improvements", "ImprovementType", "Improvement_YieldChanges"),
)
KINDS = {"governor":"governor","promotion":"promotions","era":"era",
         "policy":"policies","dedication":"dedications"}
COLLECTIONS = {"promotions","policies","dedications"}


def _same(key, actual, expected):
    if key in COLLECTIONS:
        if not isinstance(actual,(list,tuple,set,frozenset)) or not isinstance(expected,(list,tuple,set,frozenset)):
            return False
        return all(isinstance(x,str) and x for x in (*actual,*expected)) and set(actual)==set(expected)
    return isinstance(actual,str) and isinstance(expected,str) and actual==expected and bool(actual)


def _rows(tables, name):
    rows=tables.get(name)
    return rows if isinstance(rows,(list,tuple)) and all(isinstance(r,Mapping) for r in rows) else None


def evaluate_plot(catalog, plot, *, context=None, observed_effects=()):
    if not isinstance(catalog,Mapping) or not isinstance(catalog.get("tables"),Mapping):
        raise ValueError("catalog.tables is required")
    if not isinstance(plot,Mapping) or context is not None and not isinstance(context,Mapping):
        raise ValueError("plot and context must be mappings")
    tables=catalog["tables"]
    context=dict(context or {})
    total=dict.fromkeys(YIELDS,0)
    unresolved=[{"kind":"native_engine","reason":"direct_rows_and_observed_deltas_only"}]
    sources=[]
    terrain_ok=False

    def flag(kind,reason,identity=None):
        unresolved.append(dict(kind=kind,reason=reason,id=identity))

    yrows=_rows(tables,"Yields")
    yield_ids={r.get("YieldType") for r in (yrows or ()) if isinstance(r.get("YieldType"),str)}
    if not set(YIELDS)<=yield_ids:
        flag("catalog","yield_identity_table_missing_or_incomplete")

    for part,identities,key,name in COMPONENTS:
        identity=plot.get(part)
        if part not in plot or part=="terrain" and identity is None:
            flag(part,"missing_observation")
            continue
        if identity is None:
            continue
        if not isinstance(identity,str) or not identity:
            flag(part,"invalid_identity")
            continue
        rows=_rows(tables,name)
        if rows is None:
            flag(part,"yield_table_missing_or_malformed",identity)
            continue
        indexed=[r for r in rows if r.get(key)==identity]
        declared=_rows(tables,identities)
        if (declared is not None and not any(r.get(key)==identity for r in declared)) or (declared is None and not indexed):
            flag(part,"unverified_identity",identity)
            continue
        if part!="terrain":
            flag(part,"replacement_or_conditional_effects_unverified",identity)
        if part=="improvement" and plot.get("improvement_pillaged") is not False:
            flag(part,"improvement_not_verified_intact",identity)
            continue
        seen={}
        invalid=False
        for row in indexed:
            yield_id,amount=row.get("YieldType"),row.get("YieldChange")
            if not isinstance(yield_id,str) or yield_id not in YIELDS or yield_id not in yield_ids or type(amount) is not int or yield_id in seen:
                invalid=True
                break
            seen[yield_id]=amount
        if invalid:
            flag(part,"unsupported_or_duplicate_yield_row",identity)
            continue
        if part=="terrain":
            terrain_ok=True
        for yield_id,amount in seen.items():
            total[yield_id]+=amount
        sources.append(dict(kind=part,id=identity,table=name,deltas=seen))

    counted=set()
    facts=list(observed_effects)
    fact_keys=[]
    for fact in facts:
        k=(fact.get("kind"),fact.get("id")) if isinstance(fact,Mapping) else ()
        fact_keys.append(k if len(k)==2 and all(isinstance(s,str) and s for s in k) else ())
    for fact,pair in zip(facts,fact_keys,strict=True):
        if not pair or pair[0] not in KINDS:
            flag("effect","unsupported_effect_kind_or_id")
            continue
        kind,identity=pair
        if fact_keys.count(pair)!=1:
            flag(kind,"duplicate_or_conflicting_observation",identity)
            continue
        key=KINDS[kind]
        active=context.get(key)
        active_match=(isinstance(active,(list,tuple,set,frozenset)) and identity in active
                      if key in COLLECTIONS else active==identity)
        requires=fact.get("requires")
        evidence=fact.get("evidence")
        plot_id=plot.get("plot_id")
        if (not isinstance(plot_id,str) or not plot_id or fact.get("plot_id")!=plot_id
            or not isinstance(evidence,str) or not evidence.strip() or not active_match
            or not isinstance(requires,Mapping) or key not in requires
            or any(k not in KINDS.values() or not _same(k,context.get(k),v) for k,v in requires.items())):
            flag(kind,"missing_provenance_or_context_mismatch",identity)
            continue
        delta=fact.get("yield_deltas")
        if (not isinstance(delta,Mapping) or not delta or any(k not in YIELDS or k not in yield_ids
                or type(v) not in (int,float) or not math.isfinite(v) for k,v in delta.items())):
            flag(kind,"not_a_supported_additive_delta",identity)
            continue
        counted.add(pair)
        for k,v in delta.items():
            total[k]+=v
        sources.append(dict(kind=kind,id=identity,evidence=evidence,deltas=dict(delta),plot_id=plot_id))
    for kind,key in KINDS.items():
        if key not in context:
            flag(kind,"context_not_observed")
            continue
        values=context[key]
        if key not in COLLECTIONS:
            values=[] if values is None else [values]
        if not isinstance(values,(list,tuple,set,frozenset)) or any(not isinstance(v,str) or not v for v in values):
            flag(kind,"invalid_context")
            continue
        for identity in sorted(set(values)):
            if (kind,identity) not in counted:
                flag(kind,"active_effect_not_modeled",identity)

    return dict(yields=total if terrain_ok else None,status="approximation" if terrain_ok else "unavailable",
                native_evidence_validated=False,unresolved=unresolved,provenance=sources)
