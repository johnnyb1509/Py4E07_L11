const find = (id) => document.getElementById(id);
const number = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 1 });
const pct = new Intl.NumberFormat("vi-VN", { style: "percent", maximumFractionDigits: 1 });
const format = (value) => number.format(value);
const shortDate = (date) => date.slice(5).split("-").reverse().join("/");
const filters = find("filters");

function tableRow(values) {
  const row = document.createElement("tr");
  for (const value of values) {
    const cell = document.createElement("td");
    cell.textContent = value ?? "—";
    row.append(cell);
  }
  return row;
}

const chart = find("chart");
const frame = find("chart-frame");
const tooltip = find("tooltip");
let points = [];
let data;
let request;

function draw() {
  if (!data) return;
  const { width, height } = chart.getBoundingClientRect();
  if (!width || !height) return;
  const ratio = window.devicePixelRatio || 1;
  chart.width = Math.round(width * ratio);
  chart.height = Math.round(height * ratio);
  const ctx = chart.getContext("2d");
  ctx.scale(ratio, ratio);
  const count = data.history.length;
  const rows = [...data.history.map((row) => ({ week: row.week, units: row.ordered })), ...data.forecast];
  const left = 53, right = width - 16, top = 28, bottom = height - 30;
  const max = Math.max(...rows.map((row) => row.units));
  const magnitude = 10 ** Math.floor(Math.log10(Math.max(1, max / 4)));
  const step = Math.ceil(max / (4 * magnitude)) * magnitude;
  const ceiling = 4 * Math.max(1, step);
  points = rows.map((row, index) => ({
    ...row, x: left + index * (right - left) / (rows.length - 1),
    y: bottom - (bottom - top) * row.units / ceiling,
  }));
  const boundary = (points[count - 1].x + points[count].x) / 2;
  ctx.fillStyle = "#fff6e7";
  ctx.fillRect(boundary, top, right - boundary, bottom - top);
  ctx.font = "11px Segoe UI, sans-serif";
  for (let i = 0; i <= 4; i++) {
    const y = bottom - (bottom - top) * i / 4;
    ctx.strokeStyle = "#dae6df";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(left, y);
    ctx.lineTo(right, y);
    ctx.stroke();
    ctx.fillStyle = "#526760";
    ctx.textAlign = "right";
    ctx.fillText(format(ceiling * i / 4), left - 8, y + 4);
  }
  ctx.textAlign = "left";
  ctx.fillText("Đơn vị / tuần", left, top - 10);
  ctx.textAlign = "center";
  const indices = width < 480 ? [0, count - 1, rows.length - 1] : [0, 5, count - 1, count + 2, rows.length - 1];
  for (const index of new Set(indices)) {
    ctx.fillText(shortDate(points[index].week), points[index].x, bottom + 19);
  }

  for (const [part, color, dash] of [
    [points.slice(0, count), "#086652", []],
    [points.slice(count - 1), "#945900", [6, 4]],
  ]) {
    ctx.beginPath();
    ctx.setLineDash(dash);
    ctx.strokeStyle = color;
    ctx.lineWidth = 2.5;
    part.forEach(({ x, y }, index) => index ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
    ctx.stroke();
  }
}

chart.addEventListener("pointermove", (event) => {
  if (!points.length) return;
  const x = event.clientX - chart.getBoundingClientRect().left;
  const point = points.reduce((a, b) => Math.abs(a.x - x) <= Math.abs(b.x - x) ? a : b);
  const isForecast = points.indexOf(point) >= data.history.length;
  tooltip.textContent = [point.week, isForecast ? "Dự báo" : "Đã đặt", format(point.units)].join(" · ");
  tooltip.hidden = false;
  tooltip.style.left = Math.max(0, Math.min(point.x + 8, frame.clientWidth - tooltip.offsetWidth)) + "px";
});
chart.addEventListener("pointerleave", () => { tooltip.hidden = true; });
new ResizeObserver(draw).observe(frame);

function render(payload, horizon, uplift) {
  data = payload;
  const { history, forecast, kpis, validation, inventory } = payload;
  find("revenue").textContent = format(kpis.revenue) + " ₫";
  find("fulfilled").textContent = format(kpis.fulfilled);
  find("fill-rate").textContent = pct.format(kpis.fill_rate);
  find("forecast-total").textContent = format(kpis.forecast_units);
  find("forecast-caption").textContent = horizon + " tuần · kịch bản " + uplift;
  find("period").textContent = history[0].week + " → " + forecast.at(-1).week;
  find("validation-period").textContent = validation.start + " → " + validation.end;
  find("model-mae").textContent = format(validation.model_mae);
  find("baseline-mae").textContent = format(validation.baseline_mae);
  find("weekly").replaceChildren(
    ...history.map((row) => tableRow([row.week, format(row.ordered), format(row.fulfilled), format(row.revenue), null])),
    ...forecast.map((row) => tableRow([row.week, null, null, null, format(row.units)])),
  );
  find("inventory").replaceChildren(...inventory.map((item) => {
    const row = tableRow([item.product, item.warehouse, item.lead_weeks, item.on_hand,
      item.lead_demand, item.target, item.reorder].map((value) => typeof value === "number" ? format(value) : value));
    row.lastElementChild.classList.toggle("order", item.reorder > 0);
    return row;
  }));
  find("results").hidden = false;
  tooltip.hidden = true;
  draw();
}

async function load() {
  request?.abort();
  const currentRequest = new AbortController();
  request = currentRequest;
  const params = new URLSearchParams(new FormData(filters));
  const uplift = Number(params.get("uplift"));
  const upliftLabel = (uplift > 0 ? "+" : "") + uplift + "%";
  find("uplift-value").value = upliftLabel;
  find("status").textContent = "Đang cập nhật…";
  find("status").classList.remove("error");
  try {
    const response = await fetch("/api/dashboard?" + params, { signal: currentRequest.signal });
    if (!response.ok || !response.headers.get("content-type")?.includes("application/json")) {
      throw new Error("Unexpected dashboard response");
    }
    const payload = await response.json();
    if (currentRequest.signal.aborted) return;
    render(payload, params.get("horizon"), upliftLabel);
    find("status").textContent = "Đang hiển thị " + payload.inventory.length + " cặp sản phẩm × kho";
  } catch (error) {
    if (currentRequest.signal.aborted) return;
    find("results").hidden = true;
    find("status").textContent = "Không tải được dữ liệu. Thử đổi bộ lọc hoặc tải lại trang.";
    find("status").classList.add("error");
  }
}

filters.addEventListener("submit", (event) => event.preventDefault());
filters.addEventListener("input", load);
load();
