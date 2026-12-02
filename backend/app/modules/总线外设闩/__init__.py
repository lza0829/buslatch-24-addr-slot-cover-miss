"""板级总线占用租约与驱动会话主链。

地址面走「同票地址臂」：外设入册与同键同摘要冲突检测同笔提交，
冲突则整笔拒绝且不留幽灵外设；撕证后再开整拒，双地址不得并存可开。
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from app.modules import 地址冲突闸


class 闩异常(Exception):
    def __init__(self, 说明: str, 错码: str = ""):
        super().__init__(说明)
        self.错码 = 错码


def 现在() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def 新号(前缀: str) -> str:
    return f"{前缀}-{uuid.uuid4().hex[:10]}"


def _补列(c, 表: str, 列: str, 定义: str) -> None:
    """旧库无新列时补列，保证同批面（外设册/冲突账/会话廊/总线验）可并存。"""
    if 列 in {r[1] for r in c.execute(f"PRAGMA table_info({表})")}:
        return
    c.execute(f"ALTER TABLE {表} ADD COLUMN {列} {定义}")


def 初始化(c) -> None:
    c.executescript(
        """
CREATE TABLE IF NOT EXISTS 板卡册 (
  板号 TEXT PRIMARY KEY,
  名 TEXT NOT NULL,
  入册时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 总线台 (
  总线键 TEXT PRIMARY KEY,
  板号 TEXT NOT NULL,
  总线名 TEXT NOT NULL,
  协议 TEXT NOT NULL,
  占用态 TEXT NOT NULL DEFAULT '空闲',
  持有租约 TEXT NOT NULL DEFAULT '',
  冻结 TEXT NOT NULL DEFAULT '否',
  更新时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 外设册 (
  外设号 TEXT PRIMARY KEY,
  板号 TEXT NOT NULL,
  总线键 TEXT NOT NULL,
  名 TEXT NOT NULL,
  地址摘要 TEXT NOT NULL,
  入册时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 租约簿 (
  租约号 TEXT PRIMARY KEY,
  总线键 TEXT NOT NULL,
  持有会话 TEXT NOT NULL,
  世代 INTEGER NOT NULL DEFAULT 1,
  态 TEXT NOT NULL DEFAULT '有效',
  开时 TEXT NOT NULL,
  释时 TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS 会话廊 (
  会话号 TEXT PRIMARY KEY,
  外设号 TEXT NOT NULL,
  总线键 TEXT NOT NULL,
  租约号 TEXT NOT NULL DEFAULT '',
  态 TEXT NOT NULL DEFAULT '关',
  幂等键 TEXT NOT NULL DEFAULT '',
  开时 TEXT NOT NULL DEFAULT '',
  关时 TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS 冲突账 (
  冲突号 TEXT PRIMARY KEY,
  总线键 TEXT NOT NULL,
  败方会话 TEXT NOT NULL,
  胜出租约 TEXT NOT NULL DEFAULT '',
  错码 TEXT NOT NULL,
  记时 TEXT NOT NULL
);
"""
    )
    
    _补列(c, "冲突账", "来源", "TEXT NOT NULL DEFAULT ''")
    _补列(c, "冲突账", "外设号", "TEXT NOT NULL DEFAULT ''")
    _补列(c, "冲突账", "对方外设", "TEXT NOT NULL DEFAULT ''")
    _补列(c, "冲突账", "地址摘要", "TEXT NOT NULL DEFAULT ''")
    c.commit()


def 演示复位(c) -> dict:
    初始化(c)
    for t in ("冲突账", "会话廊", "租约簿", "外设册", "总线台", "板卡册"):
        c.execute(f"DELETE FROM {t}")
    ts = 现在()
    c.execute("INSERT INTO 板卡册(板号,名,入册时) VALUES(?,?,?)", ("板甲", "主控板甲", ts))
    c.execute("INSERT INTO 板卡册(板号,名,入册时) VALUES(?,?,?)", ("板乙", "扩展板乙", ts))
    buses = [
        ("板甲:SPI0", "板甲", "SPI0", "SPI"),
        ("板甲:I2C1", "板甲", "I2C1", "I2C"),
        ("板甲:UART0", "板甲", "UART0", "UART"),
        ("板乙:SPI0", "板乙", "SPI0", "SPI"),
    ]
    for 键, 板, 名, 协议 in buses:
        c.execute(
            "INSERT INTO 总线台(总线键,板号,总线名,协议,占用态,持有租约,冻结,更新时) VALUES(?,?,?,?,?,?,?,?)",
            (键, 板, 名, 协议, "空闲", "", "否", ts),
        )
    peri = [
        ("外设闪存", "板甲", "板甲:SPI0", "片外闪存", "0x00"),
        ("外设传感", "板甲", "板甲:I2C1", "温湿度", "0x40"),
        ("外设串口屏", "板甲", "板甲:UART0", "串口屏", "0x3f8"),
        ("外设乙闪", "板乙", "板乙:SPI0", "乙板闪存", "0x00"),
    ]
    for 号, 板, 键, 名, 址 in peri:
        c.execute(
            "INSERT INTO 外设册(外设号,板号,总线键,名,地址摘要,入册时) VALUES(?,?,?,?,?,?)",
            (号, 板, 键, 名, 址, ts),
        )
    c.commit()
    return 总览(c)


def 总览(c) -> dict:
    return {
        "板卡数": c.execute("SELECT COUNT(*) FROM 板卡册").fetchone()[0],
        "总线数": c.execute("SELECT COUNT(*) FROM 总线台").fetchone()[0],
        "外设数": c.execute("SELECT COUNT(*) FROM 外设册").fetchone()[0],
        "占用总线": c.execute("SELECT COUNT(*) FROM 总线台 WHERE 占用态='占用'").fetchone()[0],
        "开会话": c.execute("SELECT COUNT(*) FROM 会话廊 WHERE 态='开'").fetchone()[0],
        "有效租约": c.execute("SELECT COUNT(*) FROM 租约簿 WHERE 态='有效'").fetchone()[0],
        "冲突行": c.execute("SELECT COUNT(*) FROM 冲突账").fetchone()[0],
        "地址冲突行": c.execute(
            "SELECT COUNT(*) FROM 冲突账 WHERE 错码=?", (地址冲突闸.错码冲突,)
        ).fetchone()[0],
    }


def _记地址冲突(
    c,
    总线键: str,
    摘要: str,
    请求外设号: str,
    对方外设号: str,
    来源: str,
    败方会话: str = "",
) -> None:
    """地址冲突证据与判定同笔：错码固定为「地址冲突」，可回查。"""
    c.execute(
        "INSERT INTO 冲突账"
        "(冲突号,总线键,败方会话,胜出租约,错码,记时,来源,外设号,对方外设,地址摘要)"
        " VALUES(?,?,?,?,?,?,?,?,?,?)",
        (
            新号("冲突"),
            总线键,
            败方会话,
            "",
            地址冲突闸.错码冲突,
            现在(),
            来源,
            请求外设号,
            对方外设号,
            摘要,
        ),
    )


def 入册外设(
    c,
    外设号: str,
    板号: str,
    总线键: str,
    名: str,
    地址摘要: str,
) -> dict:
    """外设入册：摘要规整 → 同键同摘要查重 → 落行，同笔事务。

    同址第二入册回包固定「地址冲突」；失败整笔回滚，不留半截幽灵外设。
    """
    初始化(c)
    if not c.execute("SELECT 1 FROM 板卡册 WHERE 板号=?", (板号,)).fetchone():
        raise 闩异常("板卡不存在", 错码="板卡缺口")
    if not c.execute("SELECT 1 FROM 总线台 WHERE 总线键=?", (总线键,)).fetchone():
        raise 闩异常("总线不存在", 错码="总线缺口")
    if c.execute("SELECT 1 FROM 外设册 WHERE 外设号=?", (外设号,)).fetchone():
        raise 闩异常("外设已入册", 错码="外设重复")
    try:
        摘要 = 地址冲突闸.规整摘要(地址摘要)
    except 地址冲突闸.摘要违例 as e:
        
        raise 闩异常(str(e), 错码=地址冲突闸.错码摘要) from e

    ts = 现在()
    try:
        
        c.execute("BEGIN IMMEDIATE")
        既有 = 地址冲突闸.同键同址(c, 总线键, 摘要)
        if 既有 is not None:
            _记地址冲突(c, 总线键, 摘要, 外设号, 既有["外设号"], "入册")
            c.commit()  
            raise 闩异常("地址冲突", 错码=地址冲突闸.错码冲突)
        c.execute(
            "INSERT INTO 外设册(外设号,板号,总线键,名,地址摘要,入册时) VALUES(?,?,?,?,?,?)",
            (外设号, 板号, 总线键, 名, 摘要, ts),
        )
        c.commit()
    except 闩异常:
        c.rollback()
        raise
    except Exception:
        c.rollback()
        raise
    return {
        "外设号": 外设号,
        "板号": 板号,
        "总线键": 总线键,
        "名": 名,
        "地址摘要": 摘要,
        "冲突有无": "无",
        "入册时": ts,
    }


def _同址已开会话(c, 总线键: str, 摘要: str, 排除外设号: str):
    """同键同摘要已有别家会话开着：即使外设册被撕证，也不得再放第二开。"""
    return c.execute(
        "SELECT s.会话号, s.外设号 FROM 会话廊 s"
        " JOIN 外设册 p ON p.外设号=s.外设号"
        " WHERE s.态='开' AND s.总线键=? AND lower(trim(p.地址摘要))=?"
        " AND s.外设号<>? LIMIT 1",
        (总线键, 摘要, 排除外设号),
    ).fetchone()


def 开会话(c, 外设号: str, 幂等键: str = "") -> dict:
    try:
        c.execute("BEGIN IMMEDIATE")
        p = c.execute("SELECT * FROM 外设册 WHERE 外设号=?", (外设号,)).fetchone()
        if not p:
            raise 闩异常("外设不存在", 错码="外设缺口")
        try:
            摘要 = 地址冲突闸.规整摘要(p["地址摘要"])
        except 地址冲突闸.摘要违例 as e:
            raise 闩异常(str(e), 错码=地址冲突闸.错码摘要) from e

        
        既有 = 地址冲突闸.同键同址(c, p["总线键"], 摘要, 排除外设号=外设号)
        同址开 = _同址已开会话(c, p["总线键"], 摘要, 外设号)
        if 既有 is not None or 同址开 is not None:
            对方 = 既有["外设号"] if 既有 is not None else 同址开["外设号"]
            _记地址冲突(c, p["总线键"], 摘要, 外设号, 对方, "开会话")
            c.commit()
            raise 闩异常("地址冲突", 错码=地址冲突闸.错码冲突)

        if 幂等键:
            old = c.execute(
                "SELECT * FROM 会话廊 WHERE 幂等键=? AND 态='开'", (幂等键,)
            ).fetchone()
            if old:
                结果 = dict(old)
                c.rollback()
                return 结果

        bus = c.execute("SELECT * FROM 总线台 WHERE 总线键=?", (p["总线键"],)).fetchone()
        if not bus:
            raise 闩异常("总线不存在", 错码="总线缺口")
        if bus["冻结"] == "是":
            raise 闩异常("总线已冻结", 错码="总线冻结")
        if bus["占用态"] == "占用" and bus["持有租约"]:
            会话号 = 新号("会话")
            冲突号 = 新号("冲突")
            ts = 现在()
            c.execute(
                "INSERT INTO 会话廊(会话号,外设号,总线键,租约号,态,幂等键,开时,关时) VALUES(?,?,?,?,?,?,?,?)",
                (会话号, 外设号, p["总线键"], "", "关", 幂等键 or "", "", ts),
            )
            c.execute(
                "INSERT INTO 冲突账(冲突号,总线键,败方会话,胜出租约,错码,记时,来源,外设号,对方外设,地址摘要)"
                " VALUES(?,?,?,?,?,?,?,?,?,?)",
                (冲突号, p["总线键"], 会话号, bus["持有租约"], "总线已占用", ts, "开会话", 外设号, "", 摘要),
            )
            c.commit()
            raise 闩异常("总线已占用", 错码="总线已占用")
        ts = 现在()
        会话号 = 新号("会话")
        租约号 = 新号("租约")
        c.execute(
            "INSERT INTO 租约簿(租约号,总线键,持有会话,世代,态,开时,释时) VALUES(?,?,?,?,?,?,?)",
            (租约号, p["总线键"], 会话号, 1, "有效", ts, ""),
        )
        c.execute(
            "INSERT INTO 会话廊(会话号,外设号,总线键,租约号,态,幂等键,开时,关时) VALUES(?,?,?,?,?,?,?,?)",
            (会话号, 外设号, p["总线键"], 租约号, "开", 幂等键 or "", ts, ""),
        )
        c.execute(
            "UPDATE 总线台 SET 占用态=?, 持有租约=?, 更新时=? WHERE 总线键=?",
            ("占用", 租约号, ts, p["总线键"]),
        )
        c.commit()
    except 闩异常:
        
        c.rollback()
        raise
    except Exception:
        c.rollback()
        raise
    return {
        "会话号": 会话号,
        "租约号": 租约号,
        "总线键": p["总线键"],
        "态": "开",
    }


def 关会话(c, 会话号: str) -> dict:
    s = c.execute("SELECT * FROM 会话廊 WHERE 会话号=?", (会话号,)).fetchone()
    if not s:
        raise 闩异常("会话不存在", 错码="会话缺口")
    if s["态"] != "开":
        raise 闩异常("会话未开", 错码="会话未开")
    ts = 现在()
    租约号 = s["租约号"]
    c.execute(
        "UPDATE 会话廊 SET 态=?, 关时=? WHERE 会话号=?",
        ("关", ts, 会话号),
    )
    if 租约号:
        c.execute(
            "UPDATE 租约簿 SET 态=?, 释时=? WHERE 租约号=?",
            ("已释", ts, 租约号),
        )
        bus = c.execute("SELECT * FROM 总线台 WHERE 总线键=?", (s["总线键"],)).fetchone()
        if bus and bus["持有租约"] == 租约号:
            c.execute(
                "UPDATE 总线台 SET 占用态=?, 持有租约=?, 更新时=? WHERE 总线键=?",
                ("空闲", "", ts, s["总线键"]),
            )
    c.commit()
    return {"会话号": 会话号, "态": "关", "释租约": 租约号}


def 演示占线(c) -> dict:
    演示复位(c)
    return 开会话(c, "外设闪存")


def 核证(c) -> dict:
    占用 = [
        dict(r)
        for r in c.execute("SELECT * FROM 总线台 WHERE 占用态='占用'").fetchall()
    ]
    开 = [
        dict(r)
        for r in c.execute("SELECT * FROM 会话廊 WHERE 态='开'").fetchall()
    ]
    租 = [
        dict(r)
        for r in c.execute("SELECT * FROM 租约簿 WHERE 态='有效'").fetchall()
    ]
    问题 = []
    租映射 = {r["租约号"]: r for r in 租}
    开会话映射 = {r["会话号"]: r for r in 开}
    for b in 占用:
        租约号 = b["持有租约"]
        if not 租约号 or 租约号 not in 租映射:
            问题.append(f"总线{b['总线键']}占用但无有效租约")
            continue
        t = 租映射[租约号]
        if t["总线键"] != b["总线键"]:
            问题.append(f"租约{租约号}总线键漂移")
        if t["持有会话"] not in 开会话映射:
            问题.append(f"租约{租约号}持有会话未开")
        else:
            s = 开会话映射[t["持有会话"]]
            if s["租约号"] != 租约号:
                问题.append(f"会话{s['会话号']}租约号不一致")
            if s["总线键"] != b["总线键"]:
                问题.append(f"会话{s['会话号']}总线键不一致")
    for s in 开:
        if not s["租约号"] or s["租约号"] not in 租映射:
            问题.append(f"开会话{s['会话号']}无有效租约")
    for t in 租:
        bus = c.execute("SELECT * FROM 总线台 WHERE 总线键=?", (t["总线键"],)).fetchone()
        if not bus or bus["占用态"] != "占用" or bus["持有租约"] != t["租约号"]:
            问题.append(f"有效租约{t['租约号']}未反映在总线占用")

    
    地址冲突账 = 地址冲突闸.地址账(c)
    双开会话 = 地址冲突闸.双开会话(c)
    地址问题 = []
    for r in 地址冲突账:
        地址问题.append(f"地址冲突：{r['总线键']} {r['地址摘要']} → {r['外设们']}")
    for r in 双开会话:
        地址问题.append(f"双可开：{r['总线键']} {r['地址摘要']} → {r['会话们']}")
    坏摘要 = [
        r["外设号"]
        for r in c.execute("SELECT 外设号, 地址摘要 FROM 外设册").fetchall()
        if not 地址冲突闸.是否合法摘要(r["地址摘要"])
    ]
    for 号 in 坏摘要:
        地址问题.append(f"地址摘要非十六进制：{号}")
    地址核对位 = not 地址问题

    return {
        "核对位": len(问题) == 0,
        "问题": 问题,
        "占用总线数": len(占用),
        "开会话数": len(开),
        "有效租约数": len(租),
        "地址核对位": 地址核对位,
        "地址问题": 地址问题,
        "地址冲突账": 地址冲突账,
        "双开会话": 双开会话,
        "冲突错码": 地址冲突闸.错码冲突,
        "总核对位": (len(问题) == 0) and 地址核对位,
    }


def 地址闸(c) -> dict:
    """外设册页专用的地址面快照。

    逐外设交回「总线键 / 地址摘要 / 冲突有无 / 核对位」四项，
    核对位与冲突错码同屏，供撕证再开与同址拒册分册断言。
    """
    地址冲突账 = 地址冲突闸.地址账(c)
    双开会话 = 地址冲突闸.双开会话(c)
    核证行 = []
    for p in c.execute("SELECT 外设号, 总线键, 地址摘要 FROM 外设册 ORDER BY 外设号").fetchall():
        r = 地址冲突闸.核(c, p["总线键"], p["地址摘要"], 排除外设号=p["外设号"])
        r["外设号"] = p["外设号"]
        核证行.append(r)
    坏摘要 = [r["外设号"] for r in 核证行 if r["冲突有无"] == "缺口"]
    return {
        "冲突错码": 地址冲突闸.错码冲突,
        "地址核对位": not 地址冲突账 and not 双开会话 and not 坏摘要,
        "地址冲突账": 地址冲突账,
        "双开会话": 双开会话,
        "坏摘要": 坏摘要,
        "核证行": 核证行,
        "地址摘要规则": "0x 十六进制（2-4 位），入册口规整为小写",
    }
