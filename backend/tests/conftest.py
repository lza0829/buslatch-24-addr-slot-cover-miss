"""地址冲突闸测试共用夹具与工具。"""
import pytest
from fastapi.testclient import TestClient

from app.db import 连接
from app.main import app

错码地址冲突 = "地址冲突"


@pytest.fixture()
def 客户端(tmp_path, monkeypatch):
    """每个夹具独立库目录，避免演示库互相污染。"""
    monkeypatch.setenv("数据目录", str(tmp_path))
    with TestClient(app) as client:
        assert client.post("/演示/复位").status_code == 200
        yield client


def 入册(client, **kw):
    载荷 = {
        "外设号": "外设副闪",
        "板号": "板甲",
        "总线键": "板甲:SPI0",
        "名": "副片外闪存",
        "地址摘要": "0x10",
    }
    载荷.update(kw)
    return client.post("/外设册/入册", json=载荷)


def 外设号集(client) -> set[str]:
    return {r["外设号"] for r in client.get("/外设册").json()}


def 错码(r) -> str:
    return r.json()["detail"]["错码"]


def 直接改库(sql: str, 参数=()) -> None:
    """绕过入册口直接改库，模拟撕证/手改。"""
    c = 连接()
    try:
        c.execute(sql, 参数)
        c.commit()
    finally:
        c.close()
