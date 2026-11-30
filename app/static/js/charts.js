window.TrainerCharts = {
  renderDoughnut(canvasId, labels, values, colors) {
    const el = document.getElementById(canvasId);
    if (!el || typeof Chart === "undefined") return null;

    return new Chart(el, {
      type: "doughnut",
      data: {
        labels,
        datasets: [
          {
            data: values,
            backgroundColor: colors || ["#2563eb", "#10b981", "#f59e0b", "#ef4444", "#6b7280"],
            borderWidth: 0,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            position: "bottom",
          },
        },
        cutout: "65%",
      },
    });
  },

  renderBar(canvasId, labels, datasets) {
    const el = document.getElementById(canvasId);
    if (!el || typeof Chart === "undefined") return null;

    return new Chart(el, {
      type: "bar",
      data: {
        labels,
        datasets,
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          y: {
            beginAtZero: true,
            ticks: {
              precision: 0,
            },
          },
        },
        plugins: {
          legend: {
            position: "bottom",
          },
        },
      },
    });
  },
};
