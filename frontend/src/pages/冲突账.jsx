import React, { useEffect, useState } from "react";
import { 取 } from "../api.js";
import Table from "../Table.jsx";

export default function 冲突账() {
  const [rows, setRows] = useState([]);
  const [仅地址, set仅地址] = useState(false);
  const reload = () => 取(`/冲突账${仅地址 ? `?错码=${encodeURIComponent("地址冲突")}` : ""}`).then(setRows);
  useEffect(() => { reload(); }, [仅地址]);
  return (
    <div>
      <h1 className="题">冲突账</h1>
      <p className="述">争线失败与被拒地址冲突均落账。来源、错码与被指向的对方外设可回翻。</p>
      <div className="行">
        <button className={仅地址 ? "主钮" : "次"} onClick={() => set仅地址((x) => !x)}>
          {仅地址 ? "仅看地址冲突" : "看全部冲突"}
        </button>
        <button className="次" onClick={reload}>刷新</button>
      </div>
      <Table rows={rows} />
    </div>
  );
}
