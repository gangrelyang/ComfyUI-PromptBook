import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

/* ============================================================
   ComfyUI-PromptBook  前端

   随机节点：筛选标签直接内嵌在节点面板（第一页），点一下就算选中，
             不选 = 全库随机组合。无需打开弹窗。
   图鉴节点：全屏面板挑选单条提示词。
   ============================================================ */

const CSS = `
.pb-mask{position:fixed;inset:0;background:rgba(0,0,0,.55);z-index:100000;
  display:flex;align-items:center;justify-content:center;backdrop-filter:blur(2px)}
.pb-win{width:min(1180px,94vw);height:min(800px,90vh);background:#1b1d22;color:#e6e4df;
  border:1px solid #33373f;border-radius:12px;display:flex;flex-direction:column;
  box-shadow:0 24px 70px rgba(0,0,0,.6);font:13px/1.6 "Segoe UI","Microsoft YaHei",sans-serif;overflow:hidden}
.pb-hd{display:flex;align-items:center;gap:12px;padding:12px 16px;border-bottom:1px solid #2c3038}
.pb-hd b{font-size:15px;letter-spacing:.4px}
.pb-hd .pb-n{color:#e0865a;font-weight:700}
.pb-hd .pb-x{margin-left:auto;cursor:pointer;font-size:20px;color:#8b9099;padding:0 6px}
.pb-hd .pb-x:hover{color:#fff}
.pb-bar{display:flex;gap:8px;padding:10px 16px;border-bottom:1px solid #2c3038;align-items:center}
.pb-bar input{flex:1;padding:8px 12px;background:#14161a;border:1px solid #343841;border-radius:8px;
  color:#e6e4df;outline:none;font:inherit}
.pb-bar input:focus{border-color:#e0865a}
.pb-btn{padding:7px 13px;border:1px solid #3a3f48;border-radius:8px;background:#23262c;color:#d8d5cf;
  cursor:pointer;font:inherit;white-space:nowrap}
.pb-btn:hover{background:#2c3038;border-color:#4b515c}
.pb-btn.pri{background:#b4552d;border-color:#c46236;color:#fff}
.pb-btn.pri:hover{background:#c46236}
.pb-body{flex:1;display:flex;min-height:0}
.pb-side{width:270px;flex:0 0 270px;overflow-y:auto;border-right:1px solid #2c3038;padding:10px 12px}
.pb-dim{margin-bottom:14px}
.pb-dim h4{margin:0 0 6px;font-size:12px;color:#8b9099;font-weight:600;letter-spacing:.5px}
.pb-chip{display:inline-block;padding:3px 9px;margin:2px 3px 2px 0;border-radius:20px;
  background:#23262c;border:1px solid #343841;color:#b9b4ac;cursor:pointer;font-size:12px;user-select:none}
.pb-chip:hover{border-color:#5b626d;color:#e6e4df}
.pb-chip.on{background:#3a2418;border-color:#b4552d;color:#f2b48c}
.pb-main{flex:1;display:flex;flex-direction:column;min-width:0}
.pb-list{flex:1;overflow-y:auto;padding:8px 12px}
.pb-row{padding:9px 11px;border:1px solid transparent;border-radius:8px;cursor:pointer;margin-bottom:5px;
  background:#1e2126}
.pb-row:hover{background:#252932;border-color:#3a3f48}
.pb-row.on{background:#2a2018;border-color:#b4552d}
.pb-row .t{color:#cfcbc4;font-size:12.5px;line-height:1.55;display:-webkit-box;
  -webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.pb-row .m{margin-top:5px;font-size:11px;color:#767c86}
.pb-row .m .g{color:#7f8794}
.pb-detail{height:190px;flex:0 0 190px;border-top:1px solid #2c3038;padding:10px 14px;overflow-y:auto;
  background:#16181c}
.pb-detail .d{font-size:12px;line-height:1.65;color:#b9b4ac;white-space:pre-wrap;word-break:break-word}
.pb-ft{display:flex;align-items:center;gap:10px;padding:10px 16px;border-top:1px solid #2c3038}
.pb-ft .st{color:#8b9099;font-size:12px}
.pb-ft .sp{margin-left:auto;display:flex;gap:8px}
.pb-empty{color:#767c86;text-align:center;padding:40px 0}

/* ---- 节点内嵌筛选面板 ---- */
.pb-inline{height:100%;min-height:120px;box-sizing:border-box;overflow-y:auto;background:#14161a;
  border:1px solid #2f333b;border-radius:6px;padding:6px 8px;
  font:11.5px/1.5 "Segoe UI","Microsoft YaHei",sans-serif;color:#cfcbc4;
  scrollbar-width:thin}
.pb-inline::-webkit-scrollbar{width:8px}
.pb-inline::-webkit-scrollbar-thumb{background:#3a3f48;border-radius:4px}
.pbx-hd{display:flex;align-items:center;gap:6px;margin-bottom:6px;color:#8b9099;font-size:11px;
  position:sticky;top:-6px;background:#14161a;padding:2px 0 4px;z-index:2}
.pbx-hd .pbx-n{color:#e0865a;font-weight:600}
.pbx-hd .pbx-sp{margin-left:auto}
.pbx-row{display:flex;gap:5px;align-items:flex-start;margin-bottom:3px}
.pbx-dim{flex:0 0 46px;color:#767c86;font-size:11px;padding-top:2px;white-space:nowrap}
.pbx-vals{flex:1;display:flex;flex-wrap:wrap;gap:3px}
.pbx-chip{padding:1px 7px;border-radius:9px;background:#23262c;border:1px solid #343841;
  color:#b9b4ac;cursor:pointer;font-size:11px;user-select:none;white-space:nowrap;line-height:1.5}
.pbx-chip:hover{border-color:#5b626d;color:#e6e4df}
.pbx-chip.on{background:#3a2418;border-color:#b4552d;color:#f2b48c}
.pbx-chip.locked{opacity:.32;border-style:dashed;cursor:not-allowed;text-decoration:line-through}
.pbx-chip.locked:hover{border-color:#343841;color:#b9b4ac}
.pbx-mini{padding:2px 8px;border-radius:6px;border:1px solid #3a3f48;background:#23262c;
  color:#d8d5cf;cursor:pointer;font-size:11px;line-height:1.5;white-space:nowrap}
.pbx-mini:hover{background:#2c3038;border-color:#4b515c}
.pbx-mini.pri{background:#b4552d;border-color:#c46236;color:#fff}
.pbx-cur{margin-top:5px;padding:4px 6px;border-radius:5px;background:#1b1d22;color:#8b9099;
  font-size:10.5px;word-break:break-all;line-height:1.45}
.pbx-cur b{color:#c9c4bc;font-weight:500}
`;

let styled = false;
function ensureStyle() {
  if (styled) return;
  const s = document.createElement("style");
  s.textContent = CSS;
  document.head.appendChild(s);
  styled = true;
}

async function post(url, body) {
  const r = await api.fetchApi(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return r.json();
}

async function getJSON(url) {
  const r = await api.fetchApi(url);
  return r.json();
}

/* 维度表全局缓存，多个节点共用 */
let _statsPromise = null;
function statsP() {
  if (!_statsPromise) {
    _statsPromise = getJSON("/promptbook/stats").catch((e) => {
      _statsPromise = null;
      throw e;
    });
  }
  return _statsPromise;
}

/* 条件串 <-> {dim:[vals]} */
function parseFilters(s) {
  const o = {};
  if (!s) return o;
  String(s).replace(/；/g, ";").replace(/\n/g, ";").split(";").forEach((seg) => {
    seg = seg.trim();
    if (!seg) return;
    const p = seg.indexOf(":");
    if (p < 0) return;
    const k = seg.slice(0, p).trim();
    const vals = seg.slice(p + 1).split(/[|｜]/).map((x) => x.trim()).filter(Boolean);
    if (!k || !vals.length) return;
    (o[k] = o[k] || []).push(...vals);
  });
  return o;
}

function stringifyFilters(o) {
  return Object.keys(o)
    .filter((k) => o[k] && o[k].length)
    .map((k) => `${k}:${o[k].join("|")}`)
    .join("; ");
}

/* ---------------- 节点内嵌筛选面板 ---------------- */
async function mountInlineFilters(node) {
  ensureStyle();

  const wF = node.widgets?.find((x) => x.name === "filters");
  const wE = node.widgets?.find((x) => x.name === "exclude");
  if (!wF) return;

  // 原始条件串输入框彻底隐藏（值仍在，序列化不受影响），由芯片接管
  wF.computeSize = () => [0, -4];
  wF.draw = () => {};

  const box = document.createElement("div");
  box.className = "pb-inline";
  box.innerHTML = `
    <div class="pbx-hd">
      <span>筛选条件</span>
      <span class="pbx-n">全库随机</span>
      <span class="pbx-sp"></span>
      <button class="pbx-mini" data-act="clear">清空</button>
      <button class="pbx-mini pri" data-act="panel">全屏</button>
    </div>
    <div class="pbx-dims"><div class="pbx-row"><div class="pbx-vals" style="color:#767c86">加载中…</div></div></div>
    <div class="pbx-cur"></div>`;

  const hdN = box.querySelector(".pbx-n");
  const dimsEl = box.querySelector(".pbx-dims");
  const curEl = box.querySelector(".pbx-cur");

  let tags = parseFilters(wF.value);
  let stats = null;

  const drawDims = () => {
    if (!stats) return;
    const excluded = parseFilters(wE?.value || "");   // exclude 里已排除的取值
    dimsEl.innerHTML = "";
    stats.dims.forEach((d) => {
      const row = document.createElement("div");
      row.className = "pbx-row";
      const lb = document.createElement("div");
      lb.className = "pbx-dim";
      lb.textContent = d.name;
      const vals = document.createElement("div");
      vals.className = "pbx-vals";
      d.values.forEach((v) => {
        const locked = (excluded[d.name] || []).includes(v);
        const c = document.createElement("span");
        c.className = "pbx-chip" + ((tags[d.name] || []).includes(v) ? " on" : "") + (locked ? " locked" : "");
        c.textContent = v;
        if (locked) {
          c.title = `已被 exclude 排除（${d.name}:${v}），清空 exclude 后才可选`;
          c.onclick = () => {
            c.animate?.(
              [{ transform: "translateX(0)" }, { transform: "translateX(-2px)" },
               { transform: "translateX(2px)" }, { transform: "translateX(0)" }],
              { duration: 180 }
            );
          };
        } else {
          c.onclick = () => {
            const arr = tags[d.name] || (tags[d.name] = []);
            const k = arr.indexOf(v);
            if (k >= 0) arr.splice(k, 1); else arr.push(v);
            if (!arr.length) delete tags[d.name];
            c.classList.toggle("on");
            sync();
          };
        }
        vals.appendChild(c);
      });
      row.appendChild(lb);
      row.appendChild(vals);
      dimsEl.appendChild(row);
    });
  };

  let countTimer = null;
  const refreshCount = () => {
    clearTimeout(countTimer);
    countTimer = setTimeout(async () => {
      try {
        const res = await post("/promptbook/search", {
          tags, exclude: wE?.value || "", offset: 0, limit: 1,
        });
        hdN.textContent = `命中 ${res.total}`;
        hdN.style.color = res.total ? "#e0865a" : "#d05c5c";
      } catch (e) {
        hdN.textContent = "查询失败";
      }
    }, 260);
  };

  const sync = () => {
    const s = stringifyFilters(tags);
    wF.value = s;
    try { wF.callback?.(s); } catch (e) { /* ignore */ }
    node.setDirtyCanvas?.(true, true);
    const keys = Object.keys(tags).filter((k) => tags[k]?.length);
    curEl.innerHTML = keys.length
      ? `<b>已选</b> ${keys.map((k) => `${k}:${tags[k].join("|")}`).join("　")}`
      : `<b>未选条件</b> → 每次执行按 seed 从全库随机组合一条`;
    refreshCount();
  };

  // exclude 变化时重新渲染锁定态
  if (wE) {
    const oldCb = wE.callback;
    wE.callback = function (...a) {
      const r = oldCb?.apply(this, a);
      drawDims();
      refreshCount();
      return r;
    };
  }

  box.querySelector('[data-act="clear"]').onclick = () => { tags = {}; drawDims(); sync(); };
  box.querySelector('[data-act="panel"]').onclick = () => {
    openPanel({ mode: "filter", node, onApply: (s) => { tags = parseFilters(s); drawDims(); sync(); } });
  };

  // 让 DOM widget 布局在节点内，高度跟着节点走
  let widget = null;
  if (typeof node.addDOMWidget === "function") {
    box.style.width = "100%";
    box.style.height = "100%";
    widget = node.addDOMWidget("pb_filters_panel", "pb_inline", box, {
      serialize: false,
      hideOnZoom: false,
      getValue: () => wF.value,
      setValue: (v) => { wF.value = v ?? ""; tags = parseFilters(wF.value); drawDims(); sync(); },
    });
    // top = 面板上方控件占用的高度（由布局回填的 last_y 得到），高度取剩余空间
    widget.computeSize = (width) => {
      const nodeH = node.size?.[1] || 520;
      const top = widget.last_y > 20 ? widget.last_y : 200;
      return [width, Math.max(120, nodeH - top - 12)];
    };
    // 关键：断开"面板高度 ← 节点高度 ← 面板高度"的死循环。
    // 节点最小高度用固定值，不再把自适应面板算进去，否则只能放大不能缩小。
    node.computeSize = function () {
      return [this.size?.[0] || 340, 380];
    };
    // 拖动节点边框时立即重排，避免尺寸滞后
    const prevResize = node.onResize;
    node.onResize = function (...a) {
      const r = prevResize?.apply(this, a);
      this.setDirtyCanvas?.(true, true);
      return r;
    };
    node.setDirtyCanvas?.(true, true);
  } else {
    // 老版本前端：退回到按钮
    const btn = node.addWidget("button", "📖 打开图鉴", null, () => {
      openPanel({ mode: "filter", node, onApply: (s) => { wF.value = s; wF.callback?.(s); } });
    });
    btn.serialize = false;
  }

  try {
    stats = await statsP();
    drawDims();
    sync();
  } catch (e) {
    dimsEl.innerHTML = `<div class="pbx-row"><div class="pbx-vals" style="color:#d05c5c">标签加载失败：${e}</div></div>`;
  }

  const minH = 560;
  if (node.size[1] < minH) node.setSize([Math.max(node.size[0], 340), minH]);
  return widget;
}

/* ---------------- 全屏面板（图鉴 / 预览） ---------------- */
function openPanel({ mode = "pick", node = null, onApply = null }) {
  ensureStyle();

  const state = {
    q: "",
    tags: {},
    offset: 0,
    items: [],
    total: 0,
    current: null,
    stats: null,
  };

  const mask = document.createElement("div");
  mask.className = "pb-mask";
  mask.innerHTML = `
    <div class="pb-win">
      <div class="pb-hd">
        <b>📖 提示词图鉴</b>
        <span class="pb-n" id="pb-num">…</span>
        <span style="color:#767c86;font-size:12px">${mode === "pick" ? "点击条目预览，双击直接应用" : "点选标签组合条件，应用后写回节点"}</span>
        <span class="pb-x" id="pb-close">×</span>
      </div>
      <div class="pb-bar">
        <input id="pb-q" placeholder="搜索英文关键词，空格分隔表示同时包含">
        <button class="pb-btn" id="pb-clear">清空条件</button>
        <button class="pb-btn" id="pb-rand">🎲 随机</button>
      </div>
      <div class="pb-body">
        <div class="pb-side" id="pb-side"></div>
        <div class="pb-main">
          <div class="pb-list" id="pb-list"></div>
          <div class="pb-detail"><div class="d" id="pb-detail">选中一条查看完整提示词…</div></div>
        </div>
      </div>
      <div class="pb-ft">
        <span class="st" id="pb-stat"></span>
        <div class="sp">
          <button class="pb-btn" id="pb-cancel">取消</button>
          <button class="pb-btn pri" id="pb-apply">${mode === "pick" ? "应用这条" : "应用这组条件"}</button>
        </div>
      </div>
    </div>`;
  document.body.appendChild(mask);

  const $ = (id) => mask.querySelector("#" + id);
  const listEl = $("pb-list");
  const sideEl = $("pb-side");

  const close = () => mask.remove();
  $("pb-close").onclick = close;
  $("pb-cancel").onclick = close;
  const onKey = (e) => { if (e.key === "Escape") { close(); document.removeEventListener("keydown", onKey); } };
  document.addEventListener("keydown", onKey);
  mask.addEventListener("click", (e) => { if (e.target === mask) close(); });

  function renderChips() {
    if (!state.stats) return;
    sideEl.innerHTML = "";
    state.stats.dims.forEach((d) => {
      const box = document.createElement("div");
      box.className = "pb-dim";
      box.innerHTML = `<h4>${d.name}</h4>`;
      d.values.forEach((v) => {
        const c = document.createElement("span");
        c.className = "pb-chip" + (state.tags[d.name]?.has(v) ? " on" : "");
        c.textContent = v;
        c.onclick = () => {
          const s = state.tags[d.name] || (state.tags[d.name] = new Set());
          s.has(v) ? s.delete(v) : s.add(v);
          if (!s.size) delete state.tags[d.name];
          c.classList.toggle("on");
          doSearch(true);
        };
        box.appendChild(c);
      });
      sideEl.appendChild(box);
    });
  }

  function esc(s) {
    return s.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
  }

  function rowEl(it) {
    const el = document.createElement("div");
    el.className = "pb-row" + (state.current === it.i ? " on" : "");
    const gs = Object.keys(it.g).map((k) => `<span class="g">${k}:${it.g[k].join(",")}</span>`).join(" · ");
    el.innerHTML = `<div class="t">${esc(it.p)}</div>
      <div class="m">#${it.i} · ${it.n} 字符 · ${gs}</div>`;
    el.onclick = () => select(it.i, el);
    el.ondblclick = () => { select(it.i, el); apply(); };
    return el;
  }

  async function select(i, el) {
    state.current = i;
    listEl.querySelectorAll(".pb-row").forEach((r) => r.classList.remove("on"));
    el?.classList.add("on");
    const it = await getJSON(`/promptbook/item/${i}`);
    $("pb-detail").textContent = it.t || "";
  }

  function renderList(reset, res) {
    if (reset) { listEl.innerHTML = ""; state.items = []; state.offset = 0; }
    state.items = state.items.concat(res.items);
    state.offset = state.items.length;
    if (!state.items.length) {
      listEl.innerHTML = `<div class="pb-empty">没有匹配的条目</div>`;
    } else {
      res.items.forEach((it) => listEl.appendChild(rowEl(it)));
    }
    $("pb-stat").textContent = `命中 ${state.total} 条 / 已载入 ${state.items.length} 条`;
    $("pb-num").textContent = `${state.total}`;
  }

  listEl.onscroll = async () => {
    if (state.items.length >= state.total) return;
    if (state.items.length === 0) return;
    if (listEl.scrollTop + listEl.clientHeight > listEl.scrollHeight - 120) {
      const res = await post("/promptbook/search", {
        q: state.q, tags: tagsObject(), offset: state.offset, limit: 60,
      });
      renderList(false, res);
    }
  };

  function tagsObject() {
    const o = {};
    for (const k in state.tags) o[k] = [...state.tags[k]];
    return o;
  }

  async function doSearch(reset = true) {
    state.q = $("pb-q").value.trim();
    const res = await post("/promptbook/search", {
      q: state.q, tags: tagsObject(), offset: 0, limit: 60,
    });
    state.total = res.total;
    renderList(true, res);
  }

  async function apply() {
    if (mode === "pick") {
      if (state.current == null) return;
      const it = await getJSON(`/promptbook/item/${state.current}`);
      onApply(it.t, it.g);
    } else {
      const s = Object.keys(state.tags)
        .map((k) => `${k}:${[...state.tags[k]].join("|")}`)
        .join("; ");
      onApply(s);
    }
    close();
  }

  let deb;
  $("pb-q").oninput = () => { clearTimeout(deb); deb = setTimeout(() => doSearch(true), 220); };
  $("pb-q").onkeydown = (e) => { if (e.key === "Enter") doSearch(true); };
  $("pb-clear").onclick = () => {
    state.tags = {}; $("pb-q").value = ""; state.current = null;
    $("pb-detail").textContent = "选中一条查看完整提示词…";
    renderChips(); doSearch(true);
  };
  $("pb-apply").onclick = apply;
  $("pb-rand").onclick = async () => {
    const res = await post("/promptbook/random", { tags: tagsObject(), count: 1 });
    const it = res.items?.[0];
    if (!it) return;
    $("pb-detail").textContent = it.t;
    state.current = it.i;
  };

  (async () => {
    try {
      state.stats = await statsP();
      $("pb-num").textContent = state.stats.total;
      renderChips();
      doSearch(true);
    } catch (e) {
      listEl.innerHTML = `<div class="pb-empty">加载失败：${e}</div>`;
    }
  })();

  listEl.focus?.();
}

/* ---------------- 节点挂载 ---------------- */
app.registerExtension({
  name: "PromptBook.UI",
  async beforeRegisterNodeDef(nodeType, nodeData) {
    if (nodeData.name === "PromptBook") {
      const onCreated = nodeType.prototype.onNodeCreated;
      nodeType.prototype.onNodeCreated = function () {
        const r = onCreated?.apply(this, arguments);
        const btn = this.addWidget("button", "📖 打开图鉴", null, () => {
          const w = this.widgets.find((x) => x.name === "text");
          const am = this.widgets.find((x) => x.name === "append_mode");
          openPanel({
            mode: "pick", node: this,
            onApply: (text) => {
              if (!w) return;
              const m = am?.value || "覆盖";
              if (m === "覆盖" || !w.value) w.value = text;
              else if (m === "追加") w.value = w.value + "\n" + text;
              else w.value = w.value.replace(/[,\s]+$/, "") + ", " + text;
              w.callback?.(w.value);
              this.setDirtyCanvas(true, true);
            },
          });
        });
        btn.serialize = false;
        return r;
      };
    }

    if (nodeData.name === "PromptBookRandom") {
      const onCreated = nodeType.prototype.onNodeCreated;
      nodeType.prototype.onNodeCreated = function () {
        const r = onCreated?.apply(this, arguments);
        const node = this;
        // 延迟一点等控件都建好，再挂内嵌面板
        setTimeout(() => { mountInlineFilters(node); }, 0);
        return r;
      };
    }
  },
});
