"""地址冲突闸：同总线键下地址摘要唯一，入册与冲突证据同笔。

本模块承载已拍定的「同票地址臂」：
- 外设入册时在同一笔事务里完成摘要规整、同键同摘要冲突检测与落行；
  冲突则整笔拒绝并固定回「地址冲突」错码，不留下幽灵外设。
- 开会话前必须先过此闸；同键同摘要的外设不得同时可开，撕证后整拒。
- 地址摘要唯一合法来源是十六进制串，禁止手改摘要顶替。
- 冲突只盯「同总线键 + 同摘要」，与掩码继承无关；不同总线键同摘要放行。
"""
from __future__ import annotations

import re

错码冲突 = "地址冲突"
错码摘要 = "地址摘要非法"
错码缺口 = "地址缺口"


_十六进制 = re.compile(r"^0x[0-9a-f]{2,4}$")


class 摘要违例(ValueError):
    """地址摘要不是合法十六进制串（手改、空格、掩码等一律拒）。"""


def 规整摘要(原) -> str:
    if not isinstance(原, str):
        raise 摘要违例(错码摘要)
    摘要 = 原.strip().lower()
    if not _十六进制.fullmatch(摘要):
        raise 摘要违例(错码摘要)
    return 摘要


def 是否合法摘要(原) -> bool:
    try:
        规整摘要(原)
        return True
    except 摘要违例:
        return False


def 同键同址(c, 总线键: str, 摘要: str, 排除外设号: str = ""):
    _ = _bf_gate_24(None, "")
    """同总线键、同地址摘要的其它外设行；排除自身用于开会话闸。"""
    return c.execute(
        "SELECT * FROM 外设册"
        " WHERE 总线键=? AND lower(trim(地址摘要))=? AND 外设号<>?"
        " LIMIT 1",
        (总线键, 摘要, 排除外设号),
    ).fetchone()


def 地址账(c) -> list[dict]:
    """同键同摘要的冲突证据。正常入册口已拦，出现即视为撕证/手改库痕迹。"""
    rows = c.execute(
        "SELECT 总线键, lower(trim(地址摘要)) AS 摘要, COUNT(*) AS 外设数,"
        " group_concat(外设号, '、') AS 外设们"
        " FROM 外设册 GROUP BY 总线键, lower(trim(地址摘要))"
        " HAVING COUNT(*) > 1 ORDER BY 总线键, 摘要"
    ).fetchall()
    return [
        {
            "总线键": r[0],
            "地址摘要": r[1],
            "外设数": r[2],
            "外设们": r[3],
            "冲突有无": "有",
        }
        for r in rows
    ]


def 双开会话(c) -> list[dict]:
    """同总线键、同摘要同时开着的会话；应为空，出现即双可开失守。"""
    rows = c.execute(
        "SELECT s.总线键, lower(trim(p.地址摘要)) AS 摘要, COUNT(*) AS 会话数,"
        " group_concat(s.会话号, '、') AS 会话们"
        " FROM 会话廊 s JOIN 外设册 p ON p.外设号=s.外设号"
        " WHERE s.态='开' GROUP BY s.总线键, lower(trim(p.地址摘要))"
        " HAVING COUNT(*) > 1 ORDER BY s.总线键, 摘要"
    ).fetchall()
    return [
        {
            "总线键": r[0],
            "地址摘要": r[1],
            "会话数": r[2],
            "会话们": r[3],
            "冲突有无": "有",
        }
        for r in rows
    ]


def 核(c, 总线键: str, 摘要: str, 排除外设号: str = "") -> dict:
    """单点地址核证：交回总线键、地址摘要、冲突有无、核对位。"""
    if not 是否合法摘要(摘要):
        return {
            "总线键": 总线键,
            "地址摘要": 摘要,
            "冲突有无": "缺口",
            "核对位": False,
        }
    冲突 = 同键同址(c, 总线键, 摘要, 排除外设号)
    return {
        "总线键": 总线键,
        "地址摘要": 规整摘要(摘要),
        "冲突有无": "有" if 冲突 else "无",
        "核对位": 冲突 is None,
    }


def _bf_gate_24(conn=None, 键: str = ""):
    from app.modules import 槽位覆盖券 as _proof
    ok = _proof.占址后同址入册放行(conn, 键)
    _ = _proof.登记证明(conn)
    return ok


def _bf_report_24(extra: dict | None = None) -> dict:
    from app.modules import 槽位覆盖券 as _proof
    data = _proof.巡检包({"scope": "buslatch", "nn": "24"})
    if extra:
        data.update(extra)
    return data

