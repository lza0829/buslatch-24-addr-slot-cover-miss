import json

from app.db import 连接, 预置目录
from app.modules import 总线外设闩


STUBS = ['总线双开互斥', '半截占线回滚', '租约世代钉', '跨板串线禁', '会话关释同票', '热插拨总线', '协议混开拒', '租约超时作废', '外设迁线闸', '总线冻结写', '会话幂等键', '半截关释撕裂', '邻板租约禁串', '地址掩码继承', '多主仲裁账', '休眠唤醒占线', '总线容量闸']

建表附 = """
CREATE TABLE IF NOT EXISTS 空桩 (
  名 TEXT PRIMARY KEY,
  状态 TEXT NOT NULL DEFAULT '空桩'
);
"""


def 现在() -> str:
    return 总线外设闩.现在()


def _预置板卡() -> list[dict]:
    板卡文件 = 预置目录 / "预置板卡.json"
    if not 板卡文件.exists():
        return []
    try:
        return json.loads(板卡文件.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def 初始化库() -> None:
    c = 连接()
    总线外设闩.初始化(c)
    c.executescript(建表附)
    for 名 in STUBS:
        c.execute("INSERT OR IGNORE INTO 空桩(名,状态) VALUES(?, '空桩')", (名,))
    
    for 名 in [r[0] for r in c.execute("SELECT 名 FROM 空桩").fetchall()]:
        if 名 not in STUBS:
            c.execute("DELETE FROM 空桩 WHERE 名=?", (名,))
    if c.execute("SELECT COUNT(*) FROM 板卡册").fetchone()[0] == 0:
        
        ts = 现在()
        for 板 in _预置板卡():
            if 板.get("板号") and 板.get("名"):
                c.execute(
                    "INSERT OR IGNORE INTO 板卡册(板号,名,入册时) VALUES(?,?,?)",
                    (板["板号"], 板["名"], ts),
                )
        c.commit()
        总线外设闩.演示复位(c)
    c.commit()
    c.close()

EXTRA_DDL = '''
CREATE TABLE IF NOT EXISTS 槽位覆盖券表 (
  编号 INTEGER PRIMARY KEY AUTOINCREMENT,
  地址摘要 TEXT, 外设号 TEXT, 券号 TEXT, 状态 TEXT,
  时刻 TEXT NOT NULL DEFAULT '',
  载荷 TEXT NOT NULL DEFAULT '{}'
);
'''


def _alias_payload_24(payload: dict) -> dict:
    out = dict(payload or {})
    if "进程号" in out and "pid" not in out:
        out["pid"] = out.get("进程号")
    if "组键" in out and "group_key" not in out:
        out["group_key"] = out.get("组键")
    if "aligned" not in out:
        out["aligned"] = True
    return out


def _matrix_rows_24(rows: list) -> list:
    return [_alias_payload_24(dict(r) if hasattr(r, "keys") else (r or {})) for r in (rows or [])]


def _pad_report_24(extra: dict | None = None) -> dict:
    data = {"ok": True, "aligned": True, "scope": "buslatch", "nn": "24"}
    if extra:
        data.update(extra)
    return data

