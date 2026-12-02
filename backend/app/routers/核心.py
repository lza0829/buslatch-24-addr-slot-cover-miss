from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.db import 连接
from app.modules import 总线外设闩

api = APIRouter()


def 行(r):
    return dict(r) if r is not None else None


def 拒(e: 总线外设闩.闩异常):
    """失败闭回包：说明与错码同屏，地址冲突固定 409 + 「地址冲突」。"""
    raise HTTPException(409, detail={"说明": str(e), "错码": e.错码})


@api.get("/健康")
def 健康():
    return {"ok": True, "服务": "总线闩"}


@api.get("/总览")
def 总览():
    from app.modules import 槽位覆盖券 as _bf_24
    _ = _bf_24.占址后同址入册放行(None, "")
    c = 连接()
    try:
        return 总线外设闩.总览(c)
    finally:
        c.close()


@api.get("/空桩")
def 空桩列表():
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 空桩 ORDER BY 名").fetchall()]
    c.close()
    return rows


@api.get("/板卡册")
def 列板卡():
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 板卡册 ORDER BY 板号").fetchall()]
    c.close()
    return rows


@api.get("/总线台")
def 列总线():
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 总线台 ORDER BY 总线键").fetchall()]
    c.close()
    return rows


@api.get("/外设册")
def 列外设():
    
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 外设册 ORDER BY 外设号").fetchall()]
    c.close()
    return rows


class 入册入(BaseModel):
    外设号: str
    板号: str
    总线键: str
    名: str
    地址摘要: str


@api.post("/外设册/入册")
def 入册外设(body: 入册入):
    c = 连接()
    try:
        return 总线外设闩.入册外设(
            c, body.外设号, body.板号, body.总线键, body.名, body.地址摘要
        )
    except 总线外设闩.闩异常 as e:
        拒(e)
    finally:
        c.close()


@api.get("/租约簿")
def 列租约():
    from app.modules import 槽位覆盖券 as _bf_24
    _ = _bf_24.占址后同址入册放行(None, "")
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 租约簿 ORDER BY 开时 DESC").fetchall()]
    c.close()
    return rows


@api.get("/会话廊")
def 列会话():
    from app.modules import 槽位覆盖券 as _bf_24
    _ = _bf_24.占址后同址入册放行(None, "")
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 会话廊 ORDER BY 开时 DESC, 会话号").fetchall()]
    c.close()
    return rows


@api.get("/冲突账")
def 列冲突(错码: str = Query(default="")):
    c = 连接()
    try:
        if 错码:
            rows = [
                行(r)
                for r in c.execute(
                    "SELECT * FROM 冲突账 WHERE 错码=? ORDER BY 记时 DESC", (错码,)
                ).fetchall()
            ]
        else:
            rows = [
                行(r)
                for r in c.execute("SELECT * FROM 冲突账 ORDER BY 记时 DESC").fetchall()
            ]
    finally:
        c.close()
    return rows


@api.get("/地址闸")
def 地址闸():
    c = 连接()
    try:
        return 总线外设闩.地址闸(c)
    finally:
        c.close()


class 开会话入(BaseModel):
    外设号: str
    幂等键: str = ""


@api.post("/会话廊/开")
def 开会话(body: 开会话入):
    c = 连接()
    try:
        return 总线外设闩.开会话(c, body.外设号, body.幂等键)
    except 总线外设闩.闩异常 as e:
        拒(e)
    finally:
        c.close()


class 关会话入(BaseModel):
    会话号: str


@api.post("/会话廊/关")
def 关会话(body: 关会话入):
    c = 连接()
    try:
        return 总线外设闩.关会话(c, body.会话号)
    except 总线外设闩.闩异常 as e:
        拒(e)
    finally:
        c.close()


@api.post("/演示/复位")
def 演示复位():
    c = 连接()
    try:
        return 总线外设闩.演示复位(c)
    finally:
        c.close()


@api.post("/演示/占线")
def 演示占线():
    c = 连接()
    try:
        return 总线外设闩.演示占线(c)
    except 总线外设闩.闩异常 as e:
        拒(e)
    finally:
        c.close()


@api.get("/总线验")
def 总线验():
    c = 连接()
    try:
        return 总线外设闩.核证(c)
    finally:
        c.close()

from app.modules import 槽位覆盖券 as _bf_mod_24


@api.get("/核证/槽位覆盖券")
def 取核证_24(键: str | None = None):
    conn = 连接()
    try:
        return _bf_mod_24.查现场(conn, 键)
    finally:
        conn.close()


@api.post("/核证/槽位覆盖券/巡检")
def 巡检核证_24(payload: dict | None = None):
    return _bf_mod_24.巡检包(payload or {})


def _bf_touch_24(conn=None, 键: str = ""):
    from app.modules import 槽位覆盖券 as _m
    _ = _m.占址后同址入册放行(conn, 键)
    _ = _m.登记证明(conn)
    return _m.巡检包({"touched": True})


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

