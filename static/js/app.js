(() => {
  "use strict";

  const STORAGE_KEY = "diet-pdf-draft";
  let currentStep = 0;
  const totalSteps = 4;

  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => document.querySelectorAll(sel);

  const els = {
    stepNav: $("#stepNav"),
    panels: $$(".panel"),
    btnPrev: $("#btnPrev"),
    btnNext: $("#btnNext"),
    btnGenerate: $("#btnGenerate"),
    btnMenu: $("#btnMenu"),
    drawer: $("#drawer"),
    overlay: $("#overlay"),
    mealsContainer: $("#mealsContainer"),
    toast: $("#toast"),
    fileImport: $("#fileImport"),
    fileExcelPdf: $("#fileExcelPdf"),
    phoneHint: $("#phoneHint"),
  };

  function toast(msg, isError = false) {
    els.toast.textContent = msg;
    els.toast.classList.toggle("error", isError);
    els.toast.classList.add("show");
    setTimeout(() => els.toast.classList.remove("show"), 2800);
  }

  function setStep(step) {
    currentStep = Math.max(0, Math.min(totalSteps - 1, step));
    $$(".step").forEach((s) => s.classList.toggle("active", +s.dataset.step === currentStep));
    els.panels.forEach((p) => p.classList.toggle("active", +p.dataset.panel === currentStep));
    els.btnPrev.disabled = currentStep === 0;
    els.btnNext.hidden = currentStep === totalSteps - 1;
    els.btnGenerate.hidden = currentStep !== totalSteps - 1;
    saveDraft();
  }

  function addFoodRow(container, item = {}) {
    const tpl = document.getElementById("foodTemplate");
    const row = tpl.content.cloneNode(true).querySelector(".food-row");
    row.querySelector(".food-name").value = item.food || "";
    row.querySelector(".food-portion").value = item.portion || "";
    row.querySelector(".food-cal").value = item.calories || "";
    row.querySelector(".food-p").value = item.protein || "";
    row.querySelector(".food-c").value = item.carbs || "";
    row.querySelector(".food-f").value = item.fat || "";
    row.querySelector(".food-remove").addEventListener("click", () => {
      row.remove();
      saveDraft();
    });
    row.querySelectorAll("input").forEach((inp) => inp.addEventListener("input", debounce(saveDraft, 400)));
    container.appendChild(row);
  }

  function addMeal(meal = {}) {
    const tpl = document.getElementById("mealTemplate");
    const card = tpl.content.cloneNode(true).querySelector(".meal-card");
    card.querySelector(".meal-name").value = meal.name || "Meal";
    card.querySelector(".meal-time").value = meal.time || "";
    card.querySelector(".meal-notes").value = meal.notes || "";

    const foodList = card.querySelector(".food-list");
    const items = meal.items?.length ? meal.items : [{}];
    items.forEach((item) => addFoodRow(foodList, item));

    card.querySelector(".add-food").addEventListener("click", () => {
      addFoodRow(foodList);
      saveDraft();
    });
    card.querySelector(".meal-remove").addEventListener("click", () => {
      if (els.mealsContainer.children.length > 1) {
        card.remove();
        saveDraft();
      } else {
        toast("Keep at least one meal", true);
      }
    });
    card.querySelectorAll("input").forEach((inp) => inp.addEventListener("input", debounce(saveDraft, 400)));
    els.mealsContainer.appendChild(card);
  }

  function collectData() {
    const meals = [...els.mealsContainer.querySelectorAll(".meal-card")].map((card) => ({
      name: card.querySelector(".meal-name").value.trim() || "Meal",
      time: card.querySelector(".meal-time").value.trim(),
      notes: card.querySelector(".meal-notes").value.trim(),
      items: [...card.querySelectorAll(".food-row")].map((row) => ({
        food: row.querySelector(".food-name").value.trim(),
        portion: row.querySelector(".food-portion").value.trim(),
        calories: num(row.querySelector(".food-cal").value),
        protein: num(row.querySelector(".food-p").value),
        carbs: num(row.querySelector(".food-c").value),
        fat: num(row.querySelector(".food-f").value),
      })).filter((i) => i.food),
    })).filter((m) => m.items.length);

    return {
      client: {
        brand_name: $("#brandName").value.trim() || "Nutrition Studio",
        name: $("#clientName").value.trim(),
        date: $("#planDate").value || new Date().toISOString().slice(0, 10),
        plan_duration: $("#planDuration").value.trim(),
        coach_name: $("#coachName").value.trim(),
        goal: $("#goal").value.trim(),
      },
      macros: {
        calories: int($("#calories").value),
        protein_g: num($("#protein").value),
        carbs_g: num($("#carbs").value),
        fat_g: num($("#fat").value),
        fiber_g: num($("#fiber").value),
        water_l: num($("#water").value),
      },
      meals,
      guidelines: lines($("#guidelines").value),
      supplements: lines($("#supplements").value),
      disclaimer: $("#disclaimer").value.trim(),
    };
  }

  function populate(data) {
    const c = data.client || {};
    $("#brandName").value = c.brand_name || "";
    $("#clientName").value = c.name || "";
    $("#planDate").value = c.date || new Date().toISOString().slice(0, 10);
    $("#planDuration").value = c.plan_duration || "";
    $("#coachName").value = c.coach_name || "";
    $("#goal").value = c.goal || "";

    const m = data.macros || {};
    $("#calories").value = m.calories || "";
    $("#protein").value = m.protein_g || "";
    $("#carbs").value = m.carbs_g || "";
    $("#fat").value = m.fat_g || "";
    $("#fiber").value = m.fiber_g || "";
    $("#water").value = m.water_l || "";

    els.mealsContainer.innerHTML = "";
    (data.meals?.length ? data.meals : [{ name: "Breakfast", items: [{}] }]).forEach(addMeal);

    $("#guidelines").value = (data.guidelines || []).join("\n");
    $("#supplements").value = (data.supplements || []).join("\n");
    $("#disclaimer").value = data.disclaimer || "";
    saveDraft();
  }

  function saveDraft() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(collectData()));
    } catch (_) { /* quota */ }
  }

  function loadDraft() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) populate(JSON.parse(raw));
    } catch (_) { /* ignore */ }
  }

  async function loadSample() {
    const res = await fetch("/api/sample");
    const data = await res.json();
    populate(data);
    toast("Sample loaded");
    closeDrawer();
  }

  async function generatePdf() {
    const data = collectData();
    if (!data.client.name) {
      toast("Client name is required", true);
      setStep(0);
      $("#clientName").focus();
      return;
    }
    if (!data.meals.length) {
      toast("Add at least one food item", true);
      setStep(2);
      return;
    }

    const btn = els.btnGenerate;
    btn.classList.add("loading");
    btn.querySelector(".spinner").hidden = false;
    btn.disabled = true;

    try {
      const res = await fetch("/api/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      });

      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.error || "Generation failed");
      }

      const blob = await res.blob();
      const name = data.client.name.replace(/\s+/g, "_");
      const url = URL.createObjectURL(blob);

      const a = document.createElement("a");
      a.href = url;
      a.download = `${name}_diet_plan.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();

      // Mobile: also open in new tab so user can view/share
      if (/iPhone|iPad|Android/i.test(navigator.userAgent)) {
        window.open(url, "_blank");
      }

      setTimeout(() => URL.revokeObjectURL(url), 60000);
      toast("PDF ready!");
    } catch (e) {
      toast(e.message, true);
    } finally {
      btn.classList.remove("loading");
      btn.querySelector(".spinner").hidden = true;
      btn.disabled = false;
    }
  }

  function downloadFile(url, filename) {
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
  }

  async function exportExcel() {
    try {
      const res = await fetch("/api/export-excel", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(collectData()),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.error || "Export failed");
      }
      const blob = await res.blob();
      const name = ($("#clientName").value.trim() || "diet_plan").replace(/\s+/g, "_");
      const url = URL.createObjectURL(blob);
      downloadFile(url, `${name}.xlsx`);
      URL.revokeObjectURL(url);
      closeDrawer();
      toast("Excel exported");
    } catch (e) {
      toast(e.message, true);
    }
  }

  async function importExcel(file) {
    const form = new FormData();
    form.append("file", file);
    try {
      const res = await fetch("/api/import-excel", { method: "POST", body: form });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Import failed");
      populate(data);
      closeDrawer();
      toast("Excel imported");
    } catch (e) {
      toast(e.message, true);
    }
  }

  async function generateFromExcel(file) {
    const form = new FormData();
    form.append("file", file);
    try {
      toast("Generating PDF...");
      const res = await fetch("/api/generate-excel", { method: "POST", body: form });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.error || "Generation failed");
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const filename = file.name.replace(/\.xlsx?$/i, "_diet_plan.pdf");
      downloadFile(url, filename);
      if (/iPhone|iPad|Android/i.test(navigator.userAgent)) {
        window.open(url, "_blank");
      }
      setTimeout(() => URL.revokeObjectURL(url), 60000);
      closeDrawer();
      toast("PDF ready from Excel!");
    } catch (e) {
      toast(e.message, true);
    }
  }

  function openDrawer() {
    els.drawer.hidden = false;
    els.overlay.hidden = false;
    document.body.style.overflow = "hidden";
  }

  function closeDrawer() {
    els.drawer.hidden = true;
    els.overlay.hidden = true;
    document.body.style.overflow = "";
  }

  function num(v) { return v === "" || v == null ? 0 : parseFloat(v) || 0; }
  function int(v) { return v === "" || v == null ? 0 : parseInt(v, 10) || 0; }
  function lines(v) { return v.split("\n").map((s) => s.trim()).filter(Boolean); }

  function debounce(fn, ms) {
    let t;
    return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), ms); };
  }

  // Events
  $$(".step").forEach((s) => s.addEventListener("click", () => setStep(+s.dataset.step)));
  els.btnPrev.addEventListener("click", () => setStep(currentStep - 1));
  els.btnNext.addEventListener("click", () => setStep(currentStep + 1));
  els.btnGenerate.addEventListener("click", generatePdf);
  $("#btnAddMeal").addEventListener("click", () => { addMeal(); saveDraft(); });

  els.btnMenu.addEventListener("click", openDrawer);
  els.overlay.addEventListener("click", closeDrawer);

  $$(".drawer-item").forEach((btn) => {
    btn.addEventListener("click", () => {
      const action = btn.dataset.action;
      if (action === "sample") loadSample();
      else if (action === "template") { downloadFile("/api/template.xlsx", "diet_plan_template.xlsx"); closeDrawer(); toast("Template downloaded"); }
      else if (action === "sample-xlsx") { downloadFile("/api/sample.xlsx", "sample_client.xlsx"); closeDrawer(); toast("Sample Excel downloaded"); }
      else if (action === "export") exportExcel();
      else if (action === "import") els.fileImport.click();
      else if (action === "excel-pdf") els.fileExcelPdf.click();
      else if (action === "clear") {
        localStorage.removeItem(STORAGE_KEY);
        populate({ meals: [{ name: "Breakfast", items: [{}] }] });
        toast("Form cleared");
        closeDrawer();
      }
    });
  });

  els.fileImport.addEventListener("change", (e) => {
    if (e.target.files[0]) importExcel(e.target.files[0]);
    e.target.value = "";
  });

  els.fileExcelPdf.addEventListener("change", (e) => {
    if (e.target.files[0]) generateFromExcel(e.target.files[0]);
    e.target.value = "";
  });

  document.querySelectorAll(".field input, .field textarea").forEach((el) => {
    el.addEventListener("input", debounce(saveDraft, 400));
  });

  // PWA
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  }

  // Access hint
  fetch("/api/health")
    .then((r) => r.json())
    .then((d) => {
      if (d.cloud) {
        els.phoneHint.innerHTML = `<strong>Cloud mode</strong><br>Access from any device, anywhere.`;
      } else if (d.local_ip && d.local_ip !== "127.0.0.1") {
        els.phoneHint.innerHTML = `<strong>On your phone</strong><br>Open: http://${d.local_ip}:5050<br><small>Same Wi-Fi required</small>`;
      }
    })
    .catch(() => {});

  // Init
  if (!localStorage.getItem(STORAGE_KEY)) {
    loadSample();
  } else {
    loadDraft();
  }
  if (!els.mealsContainer.children.length) addMeal({ name: "Breakfast", items: [{}] });
  setStep(0);
})();