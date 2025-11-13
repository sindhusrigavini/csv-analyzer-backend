async function uploadCSV() {
  const file = document.getElementById("file").files[0];
  const output = document.getElementById("output");
  const loader = document.getElementById("loader");

  if (!file) {
    alert("Please select a CSV file first.");
    return;
  }

  output.innerHTML = "";
  loader.classList.remove("hidden");

  const formData = new FormData();
  formData.append("file", file);

  try {
    const res = await fetch("/analyze", { method: "POST", body: formData });
    const data = await res.json();
    loader.classList.add("hidden");

    if (data.error) {
      output.innerHTML = `<p style="color:red;">❌ ${data.error}</p>`;
      return;
    }

    let html = `
      <h2>📊 CSV Analysis Report</h2>
      <p>${data.summary}</p>
      <h3>💡 Key Insights</h3>
      <ul>${data.insights.map(i => `<li>${i}</li>`).join('')}</ul>
    `;

    if (data.visuals.trend_chart) {
      html += `
        <h3>📈 Trend Chart</h3>
        <img src="data:image/png;base64,${data.visuals.trend_chart}" class="chart-img">
      `;
    }

    if (data.visuals.heatmap_chart) {
      html += `
        <h3>🔗 Correlation Heatmap</h3>
        <img src="data:image/png;base64,${data.visuals.heatmap_chart}" class="chart-img">
      `;
    }

    html += `
      <h3>🧾 Full Report</h3>
      <pre>${data.report}</pre>
    `;

    output.innerHTML = html;
  } catch (err) {
    loader.classList.add("hidden");
    output.innerHTML = `<p style="color:red;">⚠️ Error: ${err.message}</p>`;
    console.error(err);
  }
}
