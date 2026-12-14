"""GS Online growth threshold candidate matched to archived pop 1,2,3,6."""
from math import isqrt
from pathlib import Path
import sqlite3

NAMES = ("CITY_GROWTH_THRESHOLD", "CITY_GROWTH_MULTIPLIER", "CITY_GROWTH_EXPONENT")


def food_quote(pop, *, base, multiplier, exponent, cost_percent):
    if type(pop) is not int or pop < 1:
        raise ValueError("positive integer population required")
    if exponent != "1.5" or (base,multiplier,cost_percent) != (15,8,50):
        raise ValueError("only archived GS Online growth settings are supported")
    n = pop - 1
    return ((base + multiplier*n)*cost_percent + isqrt(n**3 * cost_percent**2))//100


def read_growth_quotes(db, cap=25):
    if type(cap) is not int or not 6 <= cap <= 100:
        raise ValueError("must cover the archived population range")
    uri = Path(db).resolve().as_uri() + "?mode=ro&immutable=1"
    with sqlite3.connect(uri, uri=True) as conn:
        params = dict(conn.execute("SELECT Name, Value FROM GlobalParameters WHERE Name IN (?,?,?)",NAMES))
        rate, = conn.execute("SELECT CostMultiplier FROM GameSpeeds WHERE GameSpeedType='GAMESPEED_ONLINE'").fetchone()
    return {str(p):food_quote(p,base=int(params[NAMES[0]]),multiplier=int(params[NAMES[1]]),
                              exponent=params[NAMES[2]],cost_percent=rate) for p in range(1,cap+1)}
