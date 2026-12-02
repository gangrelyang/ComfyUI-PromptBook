import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

/* ============================================================
   ComfyUI-PromptBook  前端图鉴面板
   pick  模式：选一条提示词写回 text
   filter模式：选一组标签，生成条件字符串写回 filters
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

/* ---------------- 面板 ---------------- */
function openPanel({ mode = "pick", node = null, onApply = null }) {
  ensureStyle();

  const state = {
    q: "",
    tags: {},          // dim -> Set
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
        <span style="color:#767c86;font-size:12px">${mode === "pick" ? "点击条目预览，双击直接应用" : "选择标签组合成筛选条件"}</span>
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

  /* --- 标签侧栏 --- */
  function renderChips() {
    if (!state.stats) return;
    sideEl.innerHTML = "";
    state.stats.dims.forEach((d) => {
      if (mode === "filter" && d.name === "分级") { /* 分级也放开 */ }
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

  /* --- 列表 --- */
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

  function esc(s) {
    return s.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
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

  /* --- 应用 --- */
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

  /* --- 事件 --- */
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

  /* --- 启动 --- */
  (async () => {
    try {
      state.stats = await getJSON("/promptbook/stats");
      $("pb-num").textContent = state.stats.total;
      renderChips();
      doSearch(true);
    } catch (e) {
      listEl.innerHTML = `<div class="pb-empty">加载失败：${e}</div>`;
    }
  })();

  // 点击节点外时可滚动锁定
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
        const btn = this.addWidget("button", "🎯 选择筛选条件", null, () => {
          const w = this.widgets.find((x) => x.name === "filters");
          openPanel({
            mode: "filter", node: this,
            onApply: (s) => {
              if (!w) return;
              w.value = s;
              w.callback?.(s);
              this.setDirtyCanvas(true, true);
            },
          });
        });
        btn.serialize = false;
        return r;
      };
    }
  },
});
