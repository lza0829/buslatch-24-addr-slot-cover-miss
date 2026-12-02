import React, { useEffect, useState } from "react";
import { 取 } from "../api.js";

export default function 总线验() {
  const [v, setV] = useState(null);
  const reload = () => 取("/总线验").then(setV);
  useEffect(() => { reload(); }, []);
  return (
    <div>
      <h1 className="题">总线验</h1>
      <p className="述">占用态、开会话、有效租约三方同票；地址面单独核对。总核对位须两面同时通过。</p>
      <div className="行"><button className="次" onClick={reload}>重新核证</button></div>
      {v && (
        <>
          <p className={v.总核对位 ? "通" : "断"}>
            {v.总核对位 ? "总核对位通过" : "总核对位失败"}
            <span style={{ marginLeft: "0.6rem", color: "var(--mute)", fontWeight: 400 }}>
              冲突错码：{v.冲突错码}
            </span>
          </p>
          <p className={v.核对位 ? "通" : "断"}>{v.核对位 ? "总线核对位通过" : "总线核对位失败"}</p>
          <div className="格">
            <div className="格项"><b>{v.占用总线数}</b><span>占用总线数</span></div>
            <div className="格项"><b>{v.开会话数}</b><span>开会话数</span></div>
            <div className="格项"><b>{v.有效租约数}</b><span>有效租约数</span></div>
            <div className="格项"><b>{v.地址冲突账?.length ?? 0}</b><span>同址冲突组</span></div>
            <div className="格项"><b>{v.双开会话?.length ?? 0}</b><span>双可开组</span></div>
          </div>
          <p className={v.地址核对位 ? "通" : "断"}>{v.地址核对位 ? "地址核对位通过" : "地址核对位失败"}</p>
          {!!v.问题?.length && <pre className="码">{v.问题.join("\n")}</pre>}
          {!!v.地址问题?.length && <pre className="码">{v.地址问题.join("\n")}</pre>}
        </>
      )}
    </div>
  );
}
