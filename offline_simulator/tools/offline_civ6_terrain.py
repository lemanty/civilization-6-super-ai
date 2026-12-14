"""Read static terrain from the pinned Civ VI Small-map saves without launching Civ.

Record layout references:
https://github.com/rcannood/civ6save_analysis
https://github.com/NilAndNone/codex-hl-civ6/blob/main/docs/save-file-format.md

Terrain, feature and resource hashes are resolved with the installed Types catalog.
Fog, units and ownership are intentionally not inferred. Optional river geometry
is decoded and cross-checked against independently stored plot masks.
Engine truth is not a policy observation.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import struct
import zlib

from headless_unit_env import adjacent

MARK = struct.pack("<III",14,15,6)
GAPS = (55,72,79,96,99,116)
MAX_BODY = 30_000_000

def decompress(data):
    if not data.startswith(b"CIV6"):
        raise ValueError("not a Civ VI save")
    marker=data.rfind(b"MOD_TITLE")
    if marker<0:
        raise ValueError("missing save header")
    start=data.index(b"\x78\x9c",marker)
    end=data.rfind(b"\x00\x00\xff\xff")+4
    if end<=start:
        raise ValueError("missing compressed map payload")
    packed=data[start:end]
    stream=zlib.decompressobj()
    raw=stream.decompress(b"".join(packed[i:i+65536] for i in range(0,len(packed),65540)),MAX_BODY)
    if len(raw)>=MAX_BODY or stream.unconsumed_tail:
        raise ValueError("save payload exceeded bounds")
    return raw

def type_index(db):
    uri=db.resolve().as_uri()+"?mode=ro&immutable=1"
    with sqlite3.connect(uri,uri=True) as conn:
        return {(h&0xffffffff): (t,k) for t,h,k in conn.execute(
            "SELECT Type,Hash,Kind FROM Types WHERE Kind IN ('KIND_TERRAIN','KIND_FEATURE','KIND_RESOURCE')")}

def tiles(raw,index, *, river_records=None):
    marker=MARK+struct.pack("<I",3404)
    at=raw.find(marker)
    if at<0 or raw.find(marker,at+1)>=0:
        raise ValueError("expected unique 74x46 map marker")
    at+=28 # first terrain hash follows the row header
    get=lambda offset: index.get(struct.unpack_from("<I",raw,offset)[0],(None,None))
    result=[]
    for i in range(3404):
        terrain,kind=get(at)
        if kind!="KIND_TERRAIN":
            raise ValueError(f"unknown terrain at tile {i}")
        feature,fkind=get(at+4)
        no_feature=raw[at+4:at+8]==b"\xff"*4
        if not no_feature and fkind!="KIND_FEATURE":
            raise ValueError(f"unknown feature at tile {i}")
        resource,rkind=get(at+15)
        if raw[at+15:at+19]!=b"\xff"*4 and rkind!="KIND_RESOURCE":
            raise ValueError(f"unknown resource at tile {i}")
        result.append(dict(id=i,x=i%74,y=i//74,terrain=terrain,feature=feature,resource=resource))
        if river_records is not None:
            if at+35 > len(raw):
                raise ValueError("truncated river geometry fields")
            river_records.append((raw[at+30:at+33], raw[at+33], raw[at+34]))
        if i+1==3404:
            break
        options=[at+g for g in GAPS if get(at+g)[1]=="KIND_TERRAIN"
                 and (get(at+g+4)[1]=="KIND_FEATURE" or raw[at+g+4:at+g+8]==b"\xff"*4)]
        if len(options)!=1:
            raise ValueError(f"ambiguous or unsupported terrain record after tile {i}: {options}")
        at=options[0]
    return result

def decode_river_edges(records, width, height, *, wrap_x):
    """Undirected plot-ID pairs, never a movement price or an observed tile."""
    if width < 3 or height < 2 or len(records) != width*height or type(wrap_x) is not bool:
        raise ValueError("invalid river geometry dimensions")
    masks = [0] * len(records)
    edges = set()
    for src, (owned, count, bitmap) in enumerate(records):
        if len(owned) != 3 or not 0 <= bitmap < 64 or bitmap.bit_count() != count:
            raise ValueError(f"malformed crossing bitmap at plot {src}")
        x, y = src%width, src//width
        for direction, river in enumerate(owned):
            if river == 255:
                continue
            nx, ny = adjacent((x,y), "odd-r", direction)
            if wrap_x:
                nx %= width
            if not (0 <= nx < width and 0 <= ny < height):
                raise ValueError("owned river edge leaves the declared map")
            dst = nx + ny*width
            edge = tuple(sorted((src,dst)))
            if edge in edges:
                raise ValueError("duplicate owned river edge")
            edges.add(edge)
            # Six stored bits are in native direction order. The local
            # coordinate system is rotated by one; the far side reverses it.
            masks[src] |= 1 << ((direction+1)%6)
            masks[dst] |= 1 << ((direction+4)%6)
    for i, ((_,_,recorded), actual) in enumerate(zip(records,masks,strict=True)):
        if recorded != actual:
            raise ValueError(f"river ownership disagrees with crossing bitmap at plot {i}")
    return sorted(edges)


def export(save, db, pinned, *, include_rivers=False, wrap_x=None):
    raw=save.read_bytes()
    digest=sha256(raw).hexdigest()
    if digest!=pinned.lower():
        raise ValueError("input does not match the pinned original")
    records=[] if include_rivers else None
    result=tiles(decompress(raw),type_index(db),river_records=records)
    geo=dict(width=74,height=46,coordinate_layout="odd-r")
    edges=None
    if records is not None:
        edges=decode_river_edges(records,74,46,wrap_x=wrap_x)
        geo["wrap_x"]=wrap_x
    return dict(schema="civ6-offline-static-terrain-v1",parent_sha256=digest,
                geometry=geo,tile_truth=result,
                fog=None,units=None,ownership=None,river_edges=edges)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("save",type=Path)
    p.add_argument("--db",type=Path,required=True)
    p.add_argument("--sha256",required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--river-geometry", choices=("wrap-x","no-wrap"),
                   help="decode river edge pairs for an explicitly known wrap mode")
    a=p.parse_args()
    result=export(a.save,a.db,a.sha256,include_rivers=a.river_geometry is not None,
                  wrap_x=a.river_geometry=="wrap-x")
    with a.output.open("x",encoding="utf-8") as out:
        json.dump(result,out,allow_nan=False,separators=(",",":"))
    print(json.dumps({"tile_count":len(result["tile_truth"]),"parent_sha256":result["parent_sha256"]}))

if __name__=="__main__":
    main()
