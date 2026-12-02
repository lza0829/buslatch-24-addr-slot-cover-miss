import React, { useEffect, useState } from "react";
import { 取, 递 } from "../api.js";
import Table from "../Table.jsx";

const 空表单 = {
  外设号: "",
  板号: "板甲",
  总线键: "板甲:SPI0",
  名: "",
  地址摘要: "0x",
};

export default function 外设册() {
  const [rows, setRows] = useState([]);
  const [闸, set闸] = useState(null);
  const [表单, set表单] = useState(空表单);
  const [err, setErr] = useState("");
  const [好, set好] = useState("");

  const reload = () => {
    取("/外设册").then(setRows);
    取("/地址闸").then(set闸);
  };
  useEffect(() => { reload(); }, []);

  const 改 = (k) => (e) => set表单({ ...表单, [k]: e.target.value });

  const 入册 = () => {
    setErr("");
    set好("");
    递("/外设册/入册", 表单)
      .then((r) => {
        set好(`已入册 ${r.外设号} · ${r.地址摘要}`);
        set表单({ ...空表单, 板号: 表单.板号, 总线键: 表单.总线键 });
        reload();
      })
      .catch(async (e) => {
        setErr(String(e.message || e));
        reload();
      });
  };

  return (
    <div>
      <h1 className="题">外设册</h1>
      <p className="述">
        外设挂接总线键与地址摘要。地址摘要只认十六进制，由入册口规整并同笔做同键同址查重；
        同址第二入册固定回「地址冲突」，不留幽灵行。
      </p>

      {闸 && (
        <>
          <p className={闸.地址核对位 ? "通" : "断"}>
            {闸.地址核对位 ? "地址核对位通过" : "地址核对位失败"}
            <span style={{ marginLeft: "0.6rem", color: "var(--mute)", fontWeight: 400 }}>
              冲突错码：{闸.冲突错码}
            </span>
          </p>
          {!!闸.地址冲突账?.length && (
            <pre className="码">
              {闸.地址冲突账.map((r) => `${r.总线键} ${r.地址摘要} → ${r.外设们}`).join("\n")}
            </pre>
          )}
          {!!闸.双开会话?.length && (
            <pre className="码">
              {闸.双开会话.map((r) => `双可开 ${r.总线键} ${r.地址摘要} → ${r.会话们}`).join("\n")}
            </pre>
          )}
          {!!闸.核证行?.length && (
            <Table
              rows={闸.核证行}
              cols={["外设号", "总线键", "地址摘要", "冲突有无", "核对位"]}
            />
          )}
        </>
      )}

      <h2 className="题">入册口</h2>
      <p className="述">{闸?.地址摘要规则}</p>
      {err && <pre className="码">{err}</pre>}
      {好 && <p className="通">{好}</p>}
      <div className="行">
        <input value={表单.外设号} onChange={改("外设号")} placeholder="外设号" />
        <input value={表单.板号} onChange={改("板号")} placeholder="板号" />
        <input value={表单.总线键} onChange={改("总线键")} placeholder="总线键" style={{ minWidth: "12rem" }} />
        <input value={表单.名} onChange={改("名")} placeholder="名" />
        <input value={表单.地址摘要} onChange={改("地址摘要")} placeholder="0x00" />
        <button className="主钮" onClick={入册}>入册</button>
      </div>

      <Table rows={rows} />
    </div>
  );
}
