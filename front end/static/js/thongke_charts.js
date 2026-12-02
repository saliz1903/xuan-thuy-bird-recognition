(function () {
  "use strict";

  function $(id) {
    return document.getElementById(id);
  }

  async function fetchJson(url) {
    const res = await fetch(url, { credentials: "same-origin" });
    if (!res.ok) {
      throw new Error(`${url} -> HTTP ${res.status}`);
    }
    return await res.json();
  }

  function setText(id, value) {
    const el = $(id);
    if (!el) return;
    el.textContent = value == null ? "N/A" : String(value);
  }

  function asNumber(value, fallback) {
    const n = Number(value);
    return Number.isFinite(n) ? n : fallback;
  }

  function destroyIfExists(chartRef) {
    if (chartRef && typeof chartRef.destroy === "function") {
      chartRef.destroy();
    }
  }

  function buildBarChart(canvasId, labels, dataSets, options) {
    const canvas = $(canvasId);
    if (!canvas) return null;
    if (!window.Chart) return null;

    return new window.Chart(canvas, {
      type: "bar",
      data: {
        labels,
        datasets: dataSets,
      },
      options: Object.assign(
        {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { display: true },
          },
          scales: {
            x: { ticks: { autoSkip: false } },
            y: { beginAtZero: true },
          },
        },
        options || {}
      ),
    });
  }

  function buildDoughnutChart(canvasId, labels, values, options) {
    const canvas = $(canvasId);
    if (!canvas) return null;
    if (!window.Chart) return null;

    return new window.Chart(canvas, {
      type: "doughnut",
      data: {
        labels,
        datasets: [
          {
            data: values,
          },
        ],
      },
      options: Object.assign(
        {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { position: "bottom" } },
        },
        options || {}
      ),
    });
  }

  function buildLineChart(canvasId, labels, values, options) {
    const canvas = $(canvasId);
    if (!canvas) return null;
    if (!window.Chart) return null;

    return new window.Chart(canvas, {
      type: "line",
      data: {
        labels,
        datasets: [
          {
            label: "Số lượt nhận diện",
            data: values,
            tension: 0.25,
            fill: false,
            pointRadius: 2,
          },
        ],
      },
      options: Object.assign(
        {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: {
            y: { beginAtZero: true },
          },
        },
        options || {}
      ),
    });
  }

  let chartConfidence = null;
  let chartTopSpecies = null;
  let chartSeason = null;
  let chartRedbook = null;
  let chartTime = null;

  async function loadSystemStatsAndCharts() {
    try {
      const settled = await Promise.allSettled([
        fetchJson("/api/statistics/overview"),
        fetchJson("/api/statistics/recognition-summary?min_conf=0.50&min_conf_low=0.30"),
        fetchJson("/api/statistics/recognition-by-species?limit=10&min_conf=0.50"),
        fetchJson("/api/statistics/recognition-by-season?min_conf=0.50"),
        fetchJson("/api/statistics/redbook-summary?min_conf=0.50"),
        fetchJson("/api/statistics/recognition-by-time?days=30"),
      ]);

      const overview = settled[0].status === "fulfilled" ? settled[0].value : null;
      const recogSummary = settled[1].status === "fulfilled" ? settled[1].value : null;
      const topSpecies = settled[2].status === "fulfilled" ? settled[2].value : null;
      const bySeason = settled[3].status === "fulfilled" ? settled[3].value : null;
      const redbook = settled[4].status === "fulfilled" ? settled[4].value : null;
      const byTime = settled[5].status === "fulfilled" ? settled[5].value : null;

      if (overview && overview.success) {
        setText("sysTotalUsers", overview.statistics.total_users);
        setText("sysTotalSpecies", overview.statistics.total_species);
        setText("sysTotalRecognitions", overview.statistics.total_recognitions);
        setText("sysEndangeredSpecies", overview.statistics.endangered_species);
      }

      if (recogSummary && recogSummary.success) {
        setText("sysTotalUploads", recogSummary.statistics.total_uploads);
        setText("sysRecognizedCount", recogSummary.statistics.recognized_count);
      }

      if (redbook && redbook.success) {
        setText("sysRedbookSpecies", redbook.statistics.total_redbook_species);
        setText("sysRedbookRecognitions", redbook.statistics.total_redbook_recognitions);
      }

      // Charts
      destroyIfExists(chartConfidence);
      destroyIfExists(chartTopSpecies);
      destroyIfExists(chartSeason);
      destroyIfExists(chartRedbook);
      destroyIfExists(chartTime);

      if (recogSummary && recogSummary.success) {
        const stats = recogSummary.statistics;
        chartConfidence = buildDoughnutChart(
          "chartConfidence",
          [
            `Nhận diện ≥ ${(asNumber(stats.min_conf_recognized, 0.5) * 100).toFixed(0)}%`,
            `30%–<${(asNumber(stats.min_conf_recognized, 0.5) * 100).toFixed(0)}%`,
            `< ${(asNumber(stats.min_conf_low, 0.3) * 100).toFixed(0)}%`,
          ],
          [
            asNumber(stats.recognized_count, 0),
            asNumber(stats.low_confidence_count, 0),
            asNumber(stats.unrecognized_count, 0),
          ]
        );
      }

      if (topSpecies && topSpecies.success) {
        const labels = topSpecies.data.map((x) => x.name_vi || x.name_en || `#${x.bird_id}`);
        const values = topSpecies.data.map((x) => asNumber(x.recognition_count, 0));
        chartTopSpecies = buildBarChart(
          "chartTopSpecies",
          labels,
          [
            {
              label: "Số lượt nhận diện (≥ 50%)",
              data: values,
            },
          ],
          {
            plugins: { legend: { display: false } },
          }
        );
      }

      if (bySeason && bySeason.success) {
        const labels = bySeason.data.map((x) => x.season || "Unknown");
        const values = bySeason.data.map((x) => asNumber(x.recognition_count, 0));
        chartSeason = buildBarChart(
          "chartSeason",
          labels,
          [
            {
              label: "Số lượt nhận diện (≥ 50%)",
              data: values,
            },
          ],
          {
            plugins: { legend: { display: false } },
          }
        );
      }

      if (redbook && redbook.success) {
        const labelOrder = redbook.statistics.statuses || ["VU", "EN", "CR"];
        const speciesCountByStatus = new Map(
          (redbook.statistics.species_by_status || []).map((x) => [x.status, asNumber(x.count, 0)])
        );
        const recogCountByStatus = new Map(
          (redbook.statistics.recognitions_by_status || []).map((x) => [x.status, asNumber(x.count, 0)])
        );

        chartRedbook = buildBarChart("chartRedbook", labelOrder, [
          {
            label: "Số loài",
            data: labelOrder.map((s) => speciesCountByStatus.get(s) || 0),
          },
          {
            label: "Số lượt nhận diện (≥ 50%)",
            data: labelOrder.map((s) => recogCountByStatus.get(s) || 0),
          },
        ]);
      }

      if (byTime && byTime.success) {
        const labels = (byTime.data || []).map((x) => x.date || "");
        const values = (byTime.data || []).map((x) => asNumber(x.count, 0));

        chartTime = buildLineChart("chartTime", labels, values, {
          scales: {
            x: {
              ticks: {
                maxRotation: 0,
                autoSkip: true,
              },
            },
            y: { beginAtZero: true },
          },
        });
      }

      const statusEl = $("systemStatsStatus");
      if (statusEl) {
        const failedCount = settled.filter((x) => x.status === "rejected").length;
        statusEl.textContent = failedCount ? "Một vài thống kê không tải được (một số chart có thể trống)." : "";
      }
    } catch (err) {
      console.error(err);
      const statusEl = $("systemStatsStatus");
      if (statusEl) {
        statusEl.textContent = "Không tải được dữ liệu thống kê (vui lòng thử lại sau).";
      }
    }
  }

  window.addEventListener("DOMContentLoaded", function () {
    // Only run if section exists
    if (!$("systemStatsSection")) return;
    loadSystemStatsAndCharts();
  });
})();
