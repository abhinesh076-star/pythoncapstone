"use strict";

let activeCharts = [];

function setChartEmptyState(canvas, hasData) {
  const parent = canvas.parentElement;
  let message = parent.querySelector(".chart-empty");
  if (!hasData) {
    canvas.style.display = "none";
    if (!message) {
      message = document.createElement("div");
      message.className = "chart-empty";
      message.innerHTML = '<span>⌁</span><strong>No data to display yet</strong><small>Add transactions or widen the date range.</small>';
      parent.appendChild(message);
    }
    return true;
  }
  if (message) message.remove();
  canvas.style.display = "block";
  return false;
}

async function drawSpendWiseCharts(query = "") {
  activeCharts.forEach((chart) => chart.destroy());
  activeCharts = [];
  const status = document.getElementById("chart-status");
  try {
    const response = await fetch(`/api/analytics${query ? `?${query}` : ""}`, {
      headers: { Accept: "application/json" }
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Analytics data could not be loaded.");

    const colors = ["#7158E2", "#4388F5", "#18A77B", "#F39B5C", "#E26070", "#40B7C4", "#A980D8", "#E5C35B"];
    Chart.defaults.font.family = "DM Sans, sans-serif";
    Chart.defaults.color = "#7B839B";

    let canvas = document.getElementById("category-chart");
    if (!setChartEmptyState(canvas, data.categories.labels.length)) activeCharts.push(new Chart(canvas, {
      type: "doughnut",
      data: { labels: data.categories.labels, datasets: [{ data: data.categories.values, backgroundColor: colors, borderWidth: 0, hoverOffset: 7 }] },
      options: { responsive: true, maintainAspectRatio: false, cutout: "68%", plugins: { legend: { position: "bottom", labels: { usePointStyle: true, padding: 18 } } } }
    }));

    canvas = document.getElementById("monthly-chart");
    if (!setChartEmptyState(canvas, data.months.labels.length)) activeCharts.push(new Chart(canvas, {
      type: "bar",
      data: { labels: data.months.labels, datasets: [
        { label: "Income", data: data.months.income, backgroundColor: "#22A77A", borderRadius: 5 },
        { label: "Expenses", data: data.months.expenses, backgroundColor: "#EA737D", borderRadius: 5 }
      ] },
      options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true, grid: { color: "#EEF0F5" } }, x: { grid: { display: false } } }, plugins: { legend: { position: "bottom", labels: { usePointStyle: true } } } }
    }));

    canvas = document.getElementById("trend-chart");
    if (!setChartEmptyState(canvas, data.trend.labels.length)) activeCharts.push(new Chart(canvas, {
      type: "line",
      data: { labels: data.trend.labels, datasets: [{ label: "Daily expenses", data: data.trend.values,
        borderColor: "#7158E2", backgroundColor: "rgba(113, 88, 226, .12)", fill: true, tension: .35, pointRadius: 2 }] },
      options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true, grid: { color: "#EEF0F5" } }, x: { grid: { display: false }, ticks: { maxTicksLimit: 9 } } }, plugins: { legend: { display: false } } }
    }));

    canvas = document.getElementById("comparison-chart");
    if (!setChartEmptyState(canvas, data.categories.labels.length)) activeCharts.push(new Chart(canvas, {
      type: "bar",
      data: { labels: data.categories.labels, datasets: [{ label: "Expenses by category", data: data.categories.values,
        backgroundColor: data.categories.labels.map((_, index) => colors[index % colors.length]), borderRadius: 5 }] },
      options: { indexAxis: "y", responsive: true, maintainAspectRatio: false, scales: { x: { beginAtZero: true, grid: { color: "#EEF0F5" } }, y: { grid: { display: false } } }, plugins: { legend: { display: false } } }
    }));
    status.innerHTML = '<i class="fa-solid fa-circle-info"></i> Charts reflect the selected date range and your saved transactions.';
    status.classList.remove("chart-error");
  } catch (error) {
    status.textContent = error.message;
    status.classList.add("chart-error");
  }
}

const filterForm = document.getElementById("analytics-filter");
filterForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const values = new URLSearchParams(new FormData(filterForm));
  drawSpendWiseCharts(values.toString());
});
filterForm.addEventListener("reset", () => setTimeout(() => drawSpendWiseCharts(), 0));
drawSpendWiseCharts();
