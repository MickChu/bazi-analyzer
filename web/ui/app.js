(function () {
  "use strict";
  const Engine = globalThis.ZipingEngine;
  const Vault = globalThis.ZipingVault;
  const $ = id => document.getElementById(id);
  let session = null;
  let currentChart = null;
  let currentSavedId = null;
  let editingSavedId = null;
  let selectedDayun = 0;
  let selectedYear = null;
  let idleTimer = null;
  let toastTimer = null;
  let securityEpoch = 0;
  let modalSequence = 0;
  let activeModal = 0;
  let pendingFilePick = null;
  let savePendingEpoch = null;
  const pendingDownloads = new Map();

  function h(tag, attrs, ...children) {
    const node = document.createElement(tag);
    if (attrs) {
      for (const [key, value] of Object.entries(attrs)) {
        if (value == null || value === false) continue;
        if (key === "class") node.className = value;
        else if (key === "text") node.textContent = value;
        else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
        else if (value === true) node.setAttribute(key, "");
        else node.setAttribute(key, String(value));
      }
    }
    for (const child of children.flat()) {
      if (child == null) continue;
      node.append(child instanceof Node ? child : document.createTextNode(String(child)));
    }
    return node;
  }
  function clear(node) { node.replaceChildren(); }
  function showScreen(id) {
    document.querySelectorAll(".screen").forEach(node => node.classList.toggle("active", node.id === id));
    window.scrollTo({ top: 0, behavior: "auto" });
  }
  function clearToast() {
    clearTimeout(toastTimer);
    toastTimer = null;
    $("toast").hidden = true;
    $("toast").textContent = "";
  }
  function toast(message) {
    clearTimeout(toastTimer);
    const node = $("toast");
    node.textContent = message;
    node.hidden = false;
    toastTimer = setTimeout(() => {
      toastTimer = null;
      node.hidden = true;
    }, 2600);
  }
  function isCurrentOperation(epoch, vault = null) {
    return epoch === securityEpoch && (!vault || (session === vault && !vault.locked));
  }
  function closeModal() {
    modalSequence++;
    activeModal = 0;
    clear($("modalLayer"));
    $("modalLayer").hidden = true;
  }
  function openModal({ title, description, fields = [], confirmText = "确认", danger = false, onSubmit }) {
    closeModal();
    const modalToken = ++modalSequence;
    activeModal = modalToken;
    const layer = $("modalLayer");
    const error = h("p", { class: "form-error", role: "alert" });
    const form = h("form", { novalidate: true });
    const inputs = {};
    fields.forEach((field, index) => {
      const input = h("input", {
        type: field.type || "password", name: field.name, required: true, minlength: field.minlength || null,
        autocomplete: field.type === "password" || !field.type ? "new-password" : "off",
        "data-lpignore": "true"
      });
      inputs[field.name] = input;
      form.append(h("label", null, h("span", { text: field.label }), input));
      if (index === 0) setTimeout(() => {
        if (activeModal === modalToken) input.focus();
      }, 0);
    });
    const cancel = h("button", { class: "secondary", type: "button", text: "取消", onclick: closeModal });
    const submit = h("button", { class: danger ? "primary danger" : "primary", type: "submit", text: confirmText });
    const close = h("button", { class: "close-modal", type: "button", "aria-label": "关闭", text: "×", onclick: closeModal });
    form.append(error, h("div", { class: "modal-actions" }, cancel, submit));
    let busy = false;
    form.addEventListener("submit", async event => {
      event.preventDefault();
      if (busy) return;
      busy = true;
      error.textContent = "";
      submit.disabled = true;
      cancel.disabled = true;
      close.disabled = true;
      const submitEpoch = securityEpoch;
      const stillOpen = () => isCurrentOperation(submitEpoch) && activeModal === modalToken;
      try {
        await onSubmit(inputs, stillOpen, submitEpoch);
        if (stillOpen()) closeModal();
      } catch (err) {
        if (!stillOpen()) return;
        error.textContent = err.message || "操作失败";
        submit.disabled = false;
        cancel.disabled = false;
        close.disabled = false;
        busy = false;
      }
    });
    const dialog = h("div", { class: "modal", role: "dialog", "aria-modal": "true", "aria-label": title },
      close, h("h2", { text: title }), description ? h("p", { text: description }) : null, form
    );
    layer.append(dialog);
    layer.hidden = false;
  }
  function downloadText(filename, text) {
    const blob = new Blob([text], { type: "application/json;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = h("a", { href: url, download: filename });
    const timer = setTimeout(() => {
      URL.revokeObjectURL(url);
      pendingDownloads.delete(url);
    }, 1000);
    pendingDownloads.set(url, timer);
    try {
      document.body.append(link);
      link.click();
      link.remove();
    } catch (err) {
      clearTimeout(timer);
      pendingDownloads.delete(url);
      URL.revokeObjectURL(url);
      throw err;
    }
  }
  async function exportVaultFor(vault, epoch, message = "") {
    if (!isCurrentOperation(epoch, vault)) return false;
    let text;
    try {
      text = await vault.encrypt();
    } catch (err) {
      if (!isCurrentOperation(epoch, vault)) return false;
      throw err;
    }
    if (!isCurrentOperation(epoch, vault)) return false;
    downloadText("my-ziping-vault.ziping.json", text);
    if (!isCurrentOperation(epoch, vault)) return false;
    if (message) toast(message);
    return true;
  }
  async function exportVault() {
    const vault = session;
    const epoch = securityEpoch;
    if (!vault || !isCurrentOperation(epoch, vault)) return;
    try {
      await exportVaultFor(vault, epoch, "已生成最新密文文件，请立即保存并覆盖旧版");
    } catch (err) {
      if (isCurrentOperation(epoch, vault)) toast(err.message || "生成密文文件失败");
    }
  }
  function currentPassword(inputs) {
    const password = inputs.password.value;
    if (inputs.confirm && password !== inputs.confirm.value) throw new Error("两次口令不一致");
    Vault.validatePassword(password);
    return password;
  }
  function clearPasswordInputs(inputs) {
    Object.values(inputs).forEach(input => { input.value = ""; });
  }
  function askCreateVault() {
    openModal({
      title: "创建个人命例库", confirmText: "创建并解锁", description: "口令至少 12 位，并含大写、小写、数字、符号中的三类。口令不可找回；命例库文件需由你自行保存最新版。",
      fields: [
        { name: "password", label: "设置个人口令（不回显）" },
        { name: "confirm", label: "再次输入口令确认" }
      ],
      onSubmit: async (inputs, stillOpen) => {
        const password = currentPassword(inputs);
        clearPasswordInputs(inputs);
        const created = await Vault.VaultSession.create(password);
        if (!stillOpen()) {
          created.lock();
          return;
        }
        session = created;
        renderVault();
        toast("已创建空命例库；请手动导出并妥善保存文件");
      }
    });
  }
  function askImportVault(text) {
    openModal({
      title: "解锁个人命例库", confirmText: "解锁", description: "口令只在本次会话内存中派生密钥，不写入页面存储。错误口令或损坏文件会被拒绝。",
      fields: [{ name: "password", label: "个人口令（不回显）" }],
      onSubmit: async (inputs, stillOpen) => {
        const password = inputs.password.value;
        clearPasswordInputs(inputs);
        const imported = await Vault.VaultSession.import(text, password);
        if (!stillOpen()) {
          imported.lock();
          return;
        }
        session = imported;
        renderVault();
        toast("命例库已在本机解锁");
      }
    });
  }
  function chooseVaultFile() {
    const input = $("vaultFileInput");
    pendingFilePick = { epoch: securityEpoch };
    input.value = "";
    try {
      input.click();
    } catch (err) {
      pendingFilePick = null;
      toast(err.message || "无法打开文件选择器");
    }
  }
  async function saveIntoVault(vault, epoch, chart, input, preferredId) {
    if (!isCurrentOperation(epoch, vault)) return false;
    let savedId = preferredId && vault.get(preferredId) ? preferredId : null;
    if (savedId) vault.replace(savedId, input);
    else savedId = vault.add(input).id;
    if (isCurrentOperation(epoch, vault) && currentChart === chart) {
      currentSavedId = savedId;
      $("saveCaseBtn").textContent = "更新密文文件";
    }
    const exported = await exportVaultFor(vault, epoch);
    if (!exported || !isCurrentOperation(epoch, vault)) return false;
    if (currentChart === chart) {
      currentSavedId = savedId;
      $("saveCaseBtn").textContent = "更新密文文件";
    }
    return true;
  }
  function saveCurrentCase() {
    const chart = currentChart;
    if (!chart) return;
    const epoch = securityEpoch;
    const input = { ...chart.input };
    const vault = session;
    if (vault) {
      if (savePendingEpoch !== null) return;
      savePendingEpoch = epoch;
      const button = $("saveCaseBtn");
      button.disabled = true;
      button.textContent = "正在生成最新文件…";
      (async () => {
        try {
          const exported = await saveIntoVault(vault, epoch, chart, input, currentSavedId);
          if (exported && isCurrentOperation(epoch, vault)) toast("命例已保存，最新密文已下载；请替换旧文件");
        } catch (err) {
          if (isCurrentOperation(epoch, vault)) toast(err.message || "保存或生成文件失败");
        } finally {
          if (savePendingEpoch === epoch) {
            savePendingEpoch = null;
            if (isCurrentOperation(epoch, vault)) {
              button.disabled = false;
              button.textContent = currentSavedId ? "更新密文文件" : "保存至命例库";
            }
          }
        }
      })();
      return;
    }
    openModal({
      title: "先创建个人命例库", confirmText: "保存并下载", description: "保存当前命盘前需要设置个人口令。随后浏览器会下载最新密文文件；页面不会自动把它存回磁盘。",
      fields: [
        { name: "password", label: "设置个人口令（至少 12 位）" },
        { name: "confirm", label: "再次输入口令确认" }
      ],
      onSubmit: async (inputs, stillOpen, submitEpoch) => {
        if (!stillOpen() || currentChart !== chart) return;
        const password = currentPassword(inputs);
        clearPasswordInputs(inputs);
        const created = await Vault.VaultSession.create(password);
        if (!stillOpen() || currentChart !== chart) {
          created.lock();
          return;
        }
        session = created;
        try {
          const exported = await saveIntoVault(created, submitEpoch, chart, input, null);
          if (exported && stillOpen()) toast("命例已保存至新库，最新密文已下载；请替换旧文件");
        } catch (err) {
          if (stillOpen()) toast("命例已存入本次解锁的库；文件生成失败，请点“更新密文文件”重试");
        }
      }
    });
  }
  function renderPillar(p) {
    if (p.unknown) return h("article", { class: "pillar-card" },
      h("div", { class: "pillar-title", text: p.title }), h("div", { class: "unknown-pillar", text: "时辰未详" }),
      h("div", { class: "meta-line", text: "不填 12 点，不冒充已知" })
    );
    const hidden = h("div", { class: "hidden-list" });
    p.hidden.forEach(item => hidden.append(h("div", { class: "hidden-item" },
      h("span", { class: "element-" + item.element, text: item.gan }), " ", h("em", { text: item.role + " · " }), item.tenGod
    )));
    return h("article", { class: "pillar-card" },
      h("div", { class: "pillar-title", text: p.title }),
      h("div", { class: "stem-god", text: p.tenGod }),
      h("div", { class: "big-pillar" },
        h("span", { class: "element-" + p.stemElement, text: p.stem }),
        h("span", { class: "element-" + p.branchElement, text: p.branch })
      ),
      hidden,
      h("div", { class: "meta-line", text: p.nayin }),
      h("div", { class: "meta-line", text: "旬空 " + p.xunkong })
    );
  }
  function summaryRows(rows) {
    return rows.map(([label, value]) => h("div", { class: "summary-row" }, h("span", { text: label }), h("b", { text: value })));
  }
  function renderResult() {
    if (!currentChart) return;
    const chart = currentChart;
    const renderEpoch = securityEpoch;
    const sameChart = () => isCurrentOperation(renderEpoch) && currentChart === chart;
    $("resultMeta").textContent = `${chart.input.name ? chart.input.name + " · " : ""}${chart.solar.text} · ${chart.input.gender}`;
    const saveButton = $("saveCaseBtn");
    saveButton.textContent = currentSavedId ? "更新密文文件" : "保存至命例库";
    saveButton.disabled = savePendingEpoch !== null;
    const root = $("resultContent");
    clear(root);
    const grid = h("div", { class: "pillar-grid" });
    ["year", "month", "day", "hour"].forEach(key => grid.append(renderPillar(chart.pillars[key])));
    root.append(grid);
    if (chart.uncertainty) root.append(h("div", { class: "alert", text: `${chart.uncertainty.summary} 年柱：${chart.uncertainty.year.join(" / ")}；月柱：${chart.uncertainty.month.join(" / ")}。` }));
    if (chart.input.unknownTime) root.append(h("div", { class: "alert", text: "时辰不详：时柱留空，不使用中午 12 点代替；精确起运、大运和流月计算均已停止。" }));
    const info = h("div", { class: "result-grid" },
      h("section", { class: "result-card" }, h("h2", { text: "盘面摘要" }), ...summaryRows([
        ["公历", chart.solar.text], ["农历", chart.lunar?.text || "未覆盖"], ["日主", `${chart.dayMaster.gan}${chart.dayMaster.element} · ${chart.dayMaster.yinYang}`],
        ["交节", `上一节 ${chart.terms.previousJie.name} ${chart.terms.previousJie.at.slice(0, 16)}`],
        ["下一节", `${chart.terms.nextJie.name} ${chart.terms.nextJie.at.slice(0, 16)}`]
      ])),
      h("section", { class: "result-card" }, h("h2", { text: "口径与边界" }), ...summaryRows([
        ["时区", chart.convention.timezone], ["换年 / 换月", "立春换年 · 十二节换月"], ["子时", chart.convention.dayBoundary],
        ["真太阳时", chart.convention.trueSolarTime], ["支持范围", chart.convention.span], ["农历历表", chart.convention.lunarTable]
      ]))
    );
    root.append(info);
    if (chart.luck) {
      const luck = chart.luck;
      const strip = h("div", { class: "dayun-strip", "aria-label": "大运" });
      luck.dayun.forEach((item, index) => strip.append(h("button", {
        type: "button", class: "dayun-btn" + (index === selectedDayun ? " active" : ""),
        onclick: () => {
          if (!sameChart()) return;
          selectedDayun = index;
          selectedYear = null;
          renderResult();
        }
      }, h("b", { text: item.pillar }), h("small", { text: item.start.slice(0, 10) + " 起" }))));
      const luckCard = h("section", { class: "result-card luck-card" },
        h("div", { class: "luck-head" }, h("h2", { text: "起运与大运" }), h("p", { text: `${luck.rule}；距${luck.targetJie} ${luck.distanceDays.toFixed(2)} 日` })),
        h("div", { class: "luck-head" }, h("b", { text: `公历交运：${luck.start}` }), h("span", { text: `${luck.direction} · 折 ${luck.duration.years}年${luck.duration.months}月${luck.duration.days}日` })),
        strip
      );
      const chosen = luck.dayun[selectedDayun];
      const years = h("div", { class: "year-strip" });
      chosen.annuals.forEach(year => years.append(h("button", {
        type: "button", class: "year-btn" + (year.year === selectedYear ? " active" : ""), text: `${year.year} ${year.pillar}`,
        onclick: () => {
          if (!sameChart()) return;
          selectedYear = year.year;
          renderResult();
        }
      })));
      luckCard.append(years);
      if (selectedYear) {
        const months = Engine.liuMonths(selectedYear);
        const tbody = h("tbody");
        months.forEach(month => tbody.append(h("tr", null,
          h("td", { text: month.pillar }), h("td", { text: month.name }), h("td", { text: month.start.slice(0, 10) }), h("td", { text: month.end.slice(0, 10) })
        )));
        luckCard.append(h("table", { class: "month-table" },
          h("thead", null, h("tr", null, h("th", { text: "月柱" }), h("th", { text: "节令" }), h("th", { text: "起" }), h("th", { text: "止" }))), tbody
        ));
      }
      root.append(luckCard);
    }
  }
  function caseSummary(item) {
    const i = item.input;
    const calendar = i.calendar === "lunar" ? `农历${i.leap ? "闰" : ""}` : "公历";
    const time = i.unknownTime ? "时辰不详" : `${String(i.hour).padStart(2, "0")}:${String(i.minute).padStart(2, "0")}`;
    return `${calendar} ${i.year}-${String(i.month).padStart(2, "0")}-${String(i.day).padStart(2, "0")} · ${time} · ${i.gender}`;
  }
  function renderVault() {
    const root = $("vaultContent");
    clear(root);
    if (!session) {
      root.append(h("div", { class: "paper-card vault-empty" },
        h("h2", { text: "尚未解锁个人库" }),
        h("p", { class: "lead", text: "命例不会自动出现，也不会列出别人的资料。请新建个人库，或选择你自己保存的密文文件并输入口令。" }),
        h("div", { class: "vault-actions" },
          h("button", { class: "primary", type: "button", text: "新建命例库", onclick: askCreateVault }),
          h("button", { class: "secondary", type: "button", text: "导入并解锁", onclick: chooseVaultFile })
        )
      ));
      return;
    }
    const vault = session;
    const renderEpoch = securityEpoch;
    const items = vault.list();
    root.append(
      h("div", { class: "warn-box", text: "每次新增、修改或删除后请保存浏览器下载的新密文，并手动替换旧文件；页面不能覆盖磁盘文件。口令不可找回，也没有云同步。" }),
      h("div", { class: "vault-toolbar" },
        h("span", { text: `当前独立命例库 · ${items.length} 例` }),
        h("div", null,
          h("button", { class: "secondary compact", type: "button", text: "手动导出下载", onclick: exportVault }),
          h("button", { class: "text-btn danger", type: "button", text: "锁定并清空", onclick: () => lockAll("已锁定并清空所有私密内容") })
        )
      )
    );
    if (!items.length) {
      root.append(h("div", { class: "paper-card vault-empty" }, h("p", { text: "这个库还是空的。可在新排盘结果页主动保存。" })));
      return;
    }
    const list = h("div", { class: "case-list" });
    items.forEach(item => {
      const actions = h("div", { class: "case-actions" },
        h("button", { class: "secondary compact", type: "button", text: "查看并重新排盘", onclick: () => {
          if (!isCurrentOperation(renderEpoch, vault)) return;
          try {
            currentChart = Engine.calculate(item.input);
            currentSavedId = item.id;
            editingSavedId = null;
            selectedDayun = 0;
            selectedYear = null;
            renderResult();
            showScreen("screen-result");
            touchIdle();
          } catch (err) {
            toast(err.message);
          }
        } }),
        h("button", { class: "text-btn danger", type: "button", text: "删除", onclick: () => {
          if (!isCurrentOperation(renderEpoch, vault)) return;
          openModal({
            title: "删除这则命例？", description: "删除只在当前内存库生效。确认后会下载更新后的密文，请手动替换旧文件；旧文件本身不会自行改变。", confirmText: "确认删除", danger: true,
            onSubmit: async (_inputs, stillOpen, submitEpoch) => {
              if (!stillOpen() || !isCurrentOperation(submitEpoch, vault)) return;
              vault.remove(item.id);
              if (currentSavedId === item.id) currentSavedId = null;
              const exported = await exportVaultFor(vault, submitEpoch);
              if (!exported || !stillOpen()) return;
              renderVault();
              toast("命例已删除，更新后的密文已下载；请手动替换旧文件");
            }
          });
        } })
      );
      list.append(h("article", { class: "paper-card case-row" },
        h("div", { class: "case-main" }, h("b", { text: item.input.name || "未命名命例" }), h("p", { text: caseSummary(item) })),
        actions
      ));
    });
    root.append(list);
  }
  function resetForm() {
    $("chartForm").reset();
    ["year", "month", "day", "hour", "minute"].forEach(id => { $(id).value = ""; });
    $("alias").value = "";
    $("calendar").value = "solar";
    $("gender").value = "";
    $("leap").checked = false;
    $("unknownTime").checked = false;
    $("leapLine").hidden = true;
    $("dateLegend").textContent = "公历年月日";
    $("year").min = "1900";
    $("day").max = "31";
    $("hour").disabled = false;
    $("minute").disabled = false;
    $("formError").textContent = "";
    editingSavedId = null;
  }
  function fillForm(input) {
    const lunar = input.calendar === "lunar";
    $("calendar").value = lunar ? "lunar" : "solar";
    $("dateLegend").textContent = lunar ? "农历年月日" : "公历年月日";
    $("leapLine").hidden = !lunar;
    $("day").max = lunar ? "30" : "31";
    $("year").value = String(input.year);
    $("month").value = String(input.month);
    $("day").value = String(input.day);
    $("gender").value = input.gender;
    $("leap").checked = Boolean(input.leap);
    $("unknownTime").checked = Boolean(input.unknownTime);
    $("hour").disabled = Boolean(input.unknownTime);
    $("minute").disabled = Boolean(input.unknownTime);
    $("hour").value = input.unknownTime ? "" : String(input.hour);
    $("minute").value = input.unknownTime ? "" : String(input.minute);
    $("alias").value = input.name || "";
  }
  function lockAll(message = "") {
    // 先淘汰全部异步操作，再销毁密钥和 DOM；任何晚到的 Promise 都不能重新赋值。
    securityEpoch++;
    pendingFilePick = null;
    savePendingEpoch = null;
    clearTimeout(idleTimer);
    idleTimer = null;
    clearToast();
    const oldSession = session;
    session = null;
    currentChart = null;
    currentSavedId = null;
    editingSavedId = null;
    selectedDayun = 0;
    selectedYear = null;
    if (oldSession) {
      try { oldSession.lock(); } catch {}
    }
    clear($("resultContent"));
    clear($("vaultContent"));
    closeModal();
    resetForm();
    $("vaultFileInput").value = "";
    $("resultMeta").textContent = "";
    $("saveCaseBtn").textContent = "保存至命例库";
    $("saveCaseBtn").disabled = false;
    showScreen("screen-home");
    if (message) toast(message);
  }
  function touchIdle() {
    clearTimeout(idleTimer);
    idleTimer = setTimeout(() => {
      idleTimer = null;
      lockAll("闲置五分钟，已自动锁定并清空");
    }, 5 * 60 * 1000);
  }

  $("newChartBtn").addEventListener("click", () => {
    lockAll();
    showScreen("screen-new");
    touchIdle();
  });
  $("myVaultBtn").addEventListener("click", () => {
    lockAll();
    renderVault();
    showScreen("screen-vault");
    touchIdle();
  });
  document.querySelectorAll("[data-home]").forEach(button => button.addEventListener("click", () => {
    lockAll("已返回首页并锁定、清空当前内容");
  }));
  $("brandHome").addEventListener("click", () => {
    lockAll("已返回首页并锁定、清空当前内容");
  });
  $("calendar").addEventListener("change", () => {
    const lunar = $("calendar").value === "lunar";
    $("dateLegend").textContent = lunar ? "农历年月日" : "公历年月日";
    $("leapLine").hidden = !lunar;
    $("day").max = lunar ? "30" : "31";
  });
  $("unknownTime").addEventListener("change", () => {
    const unknown = $("unknownTime").checked;
    $("hour").disabled = unknown;
    $("minute").disabled = unknown;
    if (unknown) {
      $("hour").value = "";
      $("minute").value = "";
    }
  });
  function inputNumber(id) {
    const value = $(id).value;
    return value === "" ? null : Number(value);
  }
  $("chartForm").addEventListener("submit", event => {
    event.preventDefault();
    $("formError").textContent = "";
    try {
      const input = {
        calendar: $("calendar").value, year: inputNumber("year"), month: inputNumber("month"), day: inputNumber("day"),
        hour: inputNumber("hour"), minute: inputNumber("minute"), gender: $("gender").value,
        name: $("alias").value, leap: $("leap").checked, unknownTime: $("unknownTime").checked
      };
      currentChart = Engine.calculate(input);
      currentSavedId = editingSavedId;
      editingSavedId = null;
      selectedDayun = 0;
      selectedYear = null;
      renderResult();
      showScreen("screen-result");
      touchIdle();
    } catch (err) {
      $("formError").textContent = err.message || "输入有误，请检查后重试";
    }
  });
  $("editChartBtn").addEventListener("click", () => {
    const input = currentChart?.input;
    const savedId = currentSavedId;
    resetForm();
    if (input) fillForm(input);
    editingSavedId = input ? savedId : null;
    showScreen("screen-new");
    touchIdle();
  });
  $("saveCaseBtn").addEventListener("click", saveCurrentCase);
  $("vaultFileInput").addEventListener("change", async event => {
    const input = event.currentTarget;
    const file = input.files[0];
    const pick = pendingFilePick;
    pendingFilePick = null;
    input.value = "";
    if (!file || !pick || pick.epoch !== securityEpoch || !isCurrentOperation(pick.epoch)) return;
    const readEpoch = securityEpoch;
    try {
      if (file.size > 10 * 1024 * 1024) throw new Error("命例库文件异常过大，已拒绝");
      const text = await file.text();
      if (!isCurrentOperation(readEpoch)) return;
      askImportVault(text);
    } catch (err) {
      if (isCurrentOperation(readEpoch)) toast(err.message || "读取命例库文件失败");
    }
  });
  ["pointerdown", "touchstart", "keydown"].forEach(name => window.addEventListener(name, touchIdle, { passive: true }));
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) lockAll();
  });
  document.addEventListener("freeze", () => lockAll());
  window.addEventListener("pagehide", () => lockAll());
  window.addEventListener("pageshow", event => {
    if (event.persisted) lockAll();
  });
  touchIdle();
})();
