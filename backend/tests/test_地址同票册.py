"""地址同票册（正例面）：同址第二入册必红，入册与冲突证据同笔。

断言重点：同键同摘要第二入册回包固定「地址冲突」、外设册无幽灵行、
冲突账可查、入册与开会话同窗失败闭、摘要只认十六进制且规整为小写。
"""
import pytest

from conftest import 入册, 外设号集, 错码, 错码地址冲突


def test_同址第二入册红(客户端):
    r = 入册(客户端, 外设号="外设副闪", 地址摘要="0x00")  
    assert r.status_code == 409
    assert 错码(r) == 错码地址冲突
    assert "外设副闪" not in 外设号集(客户端)
    assert "外设闪存" in 外设号集(客户端)


def test_同址第二入册无幽灵行(客户端):
    前 = len(客户端.get("/外设册").json())
    assert 入册(客户端, 外设号="外设幽灵", 地址摘要="0x00").status_code == 409
    assert len(客户端.get("/外设册").json()) == 前


def test_不同总线同摘要放行(客户端):
    """冲突只盯同键同摘要；异键同摘要不误伤（与掩码继承无关）。"""
    
    r = 入册(客户端, 外设号="外设异键", 板号="板甲", 总线键="板甲:I2C1", 地址摘要="0x00")
    assert r.status_code == 200
    assert r.json()["地址摘要"] == "0x00"


def test_摘要规整为小写十六进制(客户端):
    r = 入册(客户端, 外设号="外设大写", 地址摘要="0x4A")
    assert r.status_code == 200
    assert r.json()["地址摘要"] == "0x4a"


@pytest.mark.parametrize("坏", ["tty", "0xZZ", "十六", "0x", "0x12345", ""])
def test_手改摘要拒(客户端, 坏):
    """地址摘要只认十六进制；手改字符串顶替一律拒且不落行。"""
    前 = len(客户端.get("/外设册").json())
    r = 入册(客户端, 外设号=f"坏摘要{坏 or '空'}", 地址摘要=坏)
    assert r.status_code == 409
    assert 错码(r) == "地址摘要非法"
    assert len(客户端.get("/外设册").json()) == 前


def test_首尾空格规整后查重(客户端):
    """' 0x00 ' 规整后与既有同址冲突，仍按地址冲突拒。"""
    r = 入册(客户端, 外设号="外设带空格", 地址摘要=" 0x00 ")
    assert r.status_code == 409
    assert 错码(r) == 错码地址冲突


def test_冲突账可查地址冲突(客户端):
    """地址冲突证据与判定同笔落冲突账，来源=入册，可回翻对方外设。"""
    入册(客户端, 外设号="外设副闪", 地址摘要="0x00")
    rows = 客户端.get("/冲突账", params={"错码": 错码地址冲突}).json()
    assert len(rows) == 1
    assert rows[0]["错码"] == 错码地址冲突
    assert rows[0]["来源"] == "入册"
    assert rows[0]["外设号"] == "外设副闪"
    assert rows[0]["对方外设"] == "外设闪存"
    assert rows[0]["地址摘要"] == "0x00"


def test_入册与开会话同窗失败闭(客户端):
    """同址第二入册被拒后，借该幽灵外设开会话失败闭；别家闲总线不受影响。"""
    assert 入册(客户端, 外设号="外设副闪", 地址摘要="0x00").status_code == 409
    r = 客户端.post("/会话廊/开", json={"外设号": "外设副闪"})
    assert r.status_code == 409
    assert 错码(r) == "外设缺口"
    assert 客户端.get("/会话廊").json() == []
    ok = 客户端.post("/会话廊/开", json={"外设号": "外设传感"})
    assert ok.status_code == 200


def test_外设册只读出参(客户端):
    """外设册接口无写面：POST /外设册 不可用，摘要不能被顶替。"""
    r = 客户端.post("/外设册", json={"外设号": "外设闪存", "地址摘要": "0x99"})
    assert r.status_code in (404, 405)
    
    assert any(r["地址摘要"] == "0x00" for r in 客户端.get("/外设册").json())
