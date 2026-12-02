const 基 = "/api";

async function 解错(r) {
  const 文本 = await r.text();
  try {
    const 体 = JSON.parse(文本);
    const 细 = 体?.detail;
    if (细 && typeof 细 === "object") {
      return `${细.说明 || "失败"}（错码：${细.错码 || "未知"}）`;
    }
    if (typeof 细 === "string") return 细;
  } catch {
    
  }
  return 文本;
}

export async function 取(path) {
  const r = await fetch(基 + path);
  if (!r.ok) throw new Error(await 解错(r));
  return r.json();
}

export async function 递(path, body) {
  const r = await fetch(基 + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body ?? {}),
  });
  if (!r.ok) throw new Error(await 解错(r));
  return r.json();
}
