"""Read the local Civ VI capital and optionally enqueue one legal unit (Python 3)."""
import argparse
import socket
import struct
import sys
import time
import uuid


def send(stream, tag, message):
    data = message.encode("utf-8") + b"\0"
    stream.write(struct.pack("<Ii", len(data), tag) + data)
    stream.flush()


def receive(stream):
    header = stream.read(8)
    if len(header) != 8:
        raise ConnectionError("游戏连接已断开")
    size, _ = struct.unpack("<Ii", header)
    if size > 8_000_000:
        raise ValueError("FireTuner 返回了异常的数据长度")
    data = stream.read(size)
    if len(data) != size:
        raise ConnectionError("游戏回复不完整")
    return data.rstrip(b"\0").decode("utf-8", errors="replace")


def discover(stream):
    send(stream, 4, "LSQ:")
    deadline = time.monotonic() + 6
    while time.monotonic() < deadline:
        tokens = receive(stream).replace("\n", "\0").split("\0")
        states = {name.strip(): int(index) for index, name in zip(tokens, tokens[1:])
                  if index.strip().isdigit()}
        if "InGame" in states and "GameCore_Tuner" in states:
            return states
        if states:
            break
    raise RuntimeError("请载入一个已经建立首都的单人游戏，并停在自己的回合")


def query(stream, state, body):
    marker = "CIV6RL_" + uuid.uuid4().hex + "|"
    code = ('local function run() ' + body + ' end; local ok,r=pcall(run); '
            + 'print("' + marker + '" .. (ok and tostring(r) or ("ERROR|" .. tostring(r))))')
    send(stream, 3, f"CMD:{state}:{code}")
    deadline = time.monotonic() + 6
    while time.monotonic() < deadline:
        frame = receive(stream)
        if frame.startswith("ERR:"):
            raise RuntimeError(frame)
        if frame.startswith("O") and marker in frame:
            value = frame.split(marker, 1)[1]
            if value.startswith("ERROR|"):
                raise RuntimeError(value)
            return value
    raise TimeoutError("等待游戏回复超时")


CAPITAL = """
local me = Game.GetLocalPlayer()
if me < 0 or not Players[me] then error("no local player") end
local city = Players[me]:GetCities():GetCapitalCity()
if not city then error("no capital") end
local queue = city:GetBuildQueue()
"""
SNAPSHOT = """
return table.concat({me, Game.GetCurrentGameTurn(), city:GetID(), city:GetPopulation(),
    city:GetX(), city:GetY(), queue:GetSize(),
    queue:GetSize() > 0 and queue:GetCurrentProductionTypeHash() or 0,
    Locale.Lookup(city:GetName())}, "|")
"""
SUBMIT = """
if me ~= %d or Game.GetCurrentGameTurn() ~= %d or city:GetID() ~= %d then
    error("player, turn or capital changed")
end
if queue:GetSize() ~= 0 then error("queue is occupied") end
for _, name in ipairs({"UNIT_SCOUT", "UNIT_SLINGER", "UNIT_WARRIOR", "UNIT_BUILDER"}) do
    local item = GameInfo.Units[name]
    if item and queue:CanProduce(item.Hash, true) then
        local params = {}
        params[CityOperationTypes.PARAM_UNIT_TYPE] = item.Hash
        if CityManager.CanStartOperation(city, CityOperationTypes.BUILD, params, true) then
            params[CityOperationTypes.PARAM_INSERT_MODE] = CityOperationTypes.VALUE_EXCLUSIVE
            CityManager.RequestOperation(city, CityOperationTypes.BUILD, params)
            return name
        end
    end
end
error("no eligible scout, slinger, warrior or builder")
"""
VERIFY = """
if me ~= %d or city:GetID() ~= %d or Game.GetCurrentGameTurn() ~= %d then
    error("player, capital or turn changed during verification")
end
return tostring(queue:CurrentlyBuilding())
"""


def check(stream, enqueue):
    states = discover(stream)
    speed = query(stream, states["InGame"], """
local row = GameInfo.GameSpeeds[GameConfiguration.GetGameSpeedType()]
return row and row.GameSpeedType or "UNKNOWN"
""")
    print(f"游戏速度 {speed}")
    if speed != "GAMESPEED_ONLINE":
        raise RuntimeError("请载入联机速度（Online）的单人训练存档")
    values = query(stream, states["InGame"], CAPITAL + SNAPSHOT).split("|", 8)
    player, turn, city, population, x, y, size, current = map(int, values[:8])
    print(f"回合 {turn} | 首都 {values[8]} | 城市 ID {city} | 人口 {population} | 坐标 ({x}, {y})")
    print(f"提交前队列长度 {size} | 当前项目哈希 {current}")
    if not enqueue:
        return
    if size:
        raise RuntimeError("首都已有生产项目，请使用队列为空的测试存档")
    print("即将提交一次请求；如果连接中断，请先检查游戏中的队列。", flush=True)
    chosen = query(stream, states["InGame"], CAPITAL + SUBMIT % (player, turn, city))
    print(f"已提交 {chosen}，等待读回。", flush=True)
    for _ in range(12):
        time.sleep(0.25)
        current = query(stream, states["GameCore_Tuner"], CAPITAL + VERIFY % (player, city, turn))
        if current == chosen:
            print(f"验证成功 | 首都 {values[8]} | 队首 {current}")
            return
    raise RuntimeError(f"已提交但未确认。期望 {chosen}，最后读到 {current}，请检查游戏队列。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--enqueue", action="store_true", help="选择一个合法单位并读回队首")
    args = parser.parse_args()
    try:
        with socket.create_connection(("127.0.0.1", 4318), timeout=6) as sock:
            with sock.makefile("rwb") as stream:
                check(stream, args.enqueue)
    except ConnectionRefusedError:
        sys.exit("连接失败：请在游戏中启用 Tuner，重启游戏并载入单人测试存档。")
    except (OSError, RuntimeError, ValueError, IndexError) as exc:
        sys.exit(f"验证未完成：{exc}")


if __name__ == "__main__":
    main()
