"""地址缺口册（负例面）：撕证后再开按已拍地址架构收口。

断言重点：同键同摘要并存（撕证）后任一侧开会话整拒、双可开不成立、
地址面核红并可点名、半截入册拉起后无幽灵外设。
"""
import pytest
from fastapi.testclient import TestClient

from app import seed
from conftest import 外设号集, 错码, 错码地址冲突, 直接改库


def _制造同键同址(客户端):
    """把外设乙闪移入板甲:SPI0，与外设闪存形成同键同址撕证现场。"""
    直接改库("UPDATE 外设册 SET 总线键='板甲:SPI0' WHERE 外设号='外设乙闪'")


def test_撕证后再开整拒(客户端):
    _制造同键同址(客户端)
    a = 客户端.post("/会话廊/开", json={"外设号": "外设闪存"})
    assert a.status_code == 409
    assert 错码(a) == 错码地址冲突
    b = 客户端.post("/会话廊/开", json={"外设号": "外设乙闪"})
    assert b.status_code == 409
    assert 错码(b) == 错码地址冲突
    
    assert all(r["态"] != "开" for r in 客户端.get("/会话廊").json())


def test_撕证后再开冲突账可查(客户端):
    _制造同键同址(客户端)
    客户端.post("/会话廊/开", json={"外设号": "外设闪存"})
    rows = 客户端.get("/冲突账", params={"错码": 错码地址冲突}).json()
    assert any(r["来源"] == "开会话" and r["对方外设"] for r in rows)


def test_撕证后地址核红(客户端):
    _制造同键同址(客户端)
    v = 客户端.get("/总线验").json()
    assert v["地址核对位"] is False
    assert v["总核对位"] is False
    assert any("0x00" in p for p in v["地址问题"])


def test_撕证后再查地址闸(客户端):
    _制造同键同址(客户端)
    d = 客户端.get("/地址闸").json()
    assert d["地址核对位"] is False
    assert d["冲突错码"] == 错码地址冲突
    assert any(r["地址摘要"] == "0x00" for r in d["地址冲突账"])


def test_半截入册_拉起无幽灵(客户端):
    """半截入册（进程中断留下未提交半笔）拉起后，外设册不得冒幽灵行。"""
    from app.db import 连接

    c = 连接()
    try:
        
        c.execute(
            "INSERT INTO 外设册(外设号,板号,总线键,名,地址摘要,入册时) VALUES(?,?,?,?,?,?)",
            ("外设半截", "板甲", "板甲:SPI0", "半截", "0x33", seed.现在()),
        )
        c.rollback()
    finally:
        c.close()
    seed.初始化库()  
    assert "外设半截" not in 外设号集(客户端)


def test_地址闸快照干净(客户端):
    d = 客户端.get("/地址闸").json()
    assert d["冲突错码"] == 错码地址冲突
    assert d["地址核对位"] is True
    assert d["地址冲突账"] == []
    assert d["双开会话"] == []


def test_地址核证交回四字段(客户端):
    """地址核证逐外设交回总线键、地址摘要、冲突有无、核对位。"""
    d = 客户端.get("/地址闸").json()
    行 = {r["外设号"]: r for r in d["核证行"]}
    闪存 = 行["外设闪存"]
    assert 闪存["总线键"] == "板甲:SPI0"
    assert 闪存["地址摘要"] == "0x00"
    assert 闪存["冲突有无"] == "无"
    assert 闪存["核对位"] is True


def test_撕证后核证行冲突有无为有(客户端):
    _制造同键同址(客户端)
    d = 客户端.get("/地址闸").json()
    行 = {r["外设号"]: r for r in d["核证行"]}
    
    assert 行["外设闪存"]["冲突有无"] == "有"
    assert 行["外设闪存"]["核对位"] is False
    assert 行["外设乙闪"]["冲突有无"] == "有"
