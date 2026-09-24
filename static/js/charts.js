/**
 * SmartFeeder - SCADA Interactive Charting Engine
 * Powered by Chart.js with Industrial Light Theme styling.
 */

const ChartManager = {
  instances: {},

  // Industrial SCADA Light Theme Color Palette
  colors: {
    actual: '#0284c7',       // Sky 600 - Electrical Cyan/Blue for Actual
    forecast: '#d97706',     // Amber 600 - Distinct Orange/Gold for Forecast
    error: '#dc2626',        // Red 600 for Forecast Error %
    solar: '#b45309',        // Amber 700
    bessPower: '#0891b2',    // Cyan 600
    bessEnergy: '#059669',   // Emerald 600
    bessSoc: '#7c3aed',      // Violet 600
    bessSoh: '#db2777',      // Pink 600
    temp: '#ea580c',         // Orange 600
    humidity: '#0284c7',     // Sky 600
    precip: '#4f46e5',       // Indigo 600
    grid: '#e2e8f0',         // Slate 200 light grid line
    text: '#475569'          // Slate 600 readable text
  },

  destroy(chartId) {
    if (this.instances[chartId]) {
      this.instances[chartId].destroy();
      delete this.instances[chartId];
    }
  },

  destroyAll() {
    Object.keys(this.instances).forEach(id => this.destroy(id));
  },

  /**
   * Render or update a SCADA time-series line chart
   * @param {string} canvasId 
   * @param {Array<string>} labels (24 hourly intervals)
   * @param {Object} options
   */
  renderTimeSeries(canvasId, labels, {
    title = '',
    unit = '',
    mode = 'both', // 'actual', 'forecast', 'both'
    actualData = [],
    forecastData = [],
    errorData = [],
    actualLabel = 'Actual',
    forecastLabel = 'Forecast',
    colorActual = null,
    colorForecast = null,
    yMin = null,
    yMax = null
  }) {
    this.destroy(canvasId);
    const canvas = document.getElementById(canvasId);
    if (!canvas) return null;

    const ctx = canvas.getContext('2d');
    const datasets = [];

    const colActual = colorActual || this.colors.actual;
    const colForecast = colorForecast || this.colors.forecast;

    if (mode === 'actual' || mode === 'both') {
      datasets.push({
        label: `${actualLabel} (${unit})`,
        data: actualData,
        borderColor: colActual,
        backgroundColor: colActual + '18',
        borderWidth: 2.5,
        pointBackgroundColor: colActual,
        pointBorderColor: '#ffffff',
        pointBorderWidth: 1.5,
        pointRadius: 3.5,
        pointHoverRadius: 6,
        tension: 0.25,
        fill: false,
        yAxisID: 'y'
      });
    }

    if (mode === 'forecast' || mode === 'both') {
      datasets.push({
        label: `${forecastLabel} (${unit})`,
        data: forecastData,
        borderColor: colForecast,
        backgroundColor: colForecast + '15',
        borderWidth: 2.2,
        borderDash: mode === 'both' ? [5, 4] : [],
        pointBackgroundColor: colForecast,
        pointBorderColor: '#ffffff',
        pointBorderWidth: 1.5,
        pointRadius: 3,
        pointHoverRadius: 5.5,
        tension: 0.25,
        fill: false,
        yAxisID: 'y'
      });
    }

    // When comparison mode is active, display Forecast Error % on secondary right y-axis
    if (mode === 'both' && errorData && errorData.length > 0) {
      datasets.push({
        label: 'Forecast Error %',
        data: errorData,
        borderColor: this.colors.error,
        backgroundColor: 'rgba(220, 38, 38, 0.08)',
        borderWidth: 1.8,
        borderDash: [3, 3],
        pointBackgroundColor: this.colors.error,
        pointBorderColor: '#ffffff',
        pointBorderWidth: 1.5,
        pointRadius: 3,
        pointHoverRadius: 5.5,
        tension: 0.2,
        fill: false,
        yAxisID: 'y1'
      });
    }

    const scalesConfig = {
      x: {
        grid: {
          color: 'rgba(226, 232, 240, 0.7)',
          drawBorder: false
        },
        ticks: {
          color: '#64748b',
          font: { family: "'Inter', sans-serif", size: 11, weight: '500' },
          maxRotation: 45
        }
      },
      y: {
        position: 'left',
        grid: {
          color: 'rgba(226, 232, 240, 0.7)',
          drawBorder: false
        },
        ticks: {
          color: '#475569',
          font: { family: "'Inter', sans-serif", size: 11, weight: '600' },
          callback: function(val) {
            return `${val} ${unit}`;
          }
        },
        min: yMin !== null ? yMin : undefined,
        max: yMax !== null ? yMax : undefined
      }
    };

    if (mode === 'both' && errorData && errorData.length > 0) {
      scalesConfig.y1 = {
        position: 'right',
        grid: {
          drawOnChartArea: false
        },
        ticks: {
          color: '#dc2626',
          font: { family: "'Inter', sans-serif", size: 11, weight: '600' },
          callback: function(val) {
            return `${val}%`;
          }
        },
        min: 0
      };
    }

    // Chart.js Configuration for Light Theme
    const chart = new Chart(ctx, {
      type: 'line',
      data: {
        labels: labels,
        datasets: datasets
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: {
          mode: 'index',
          intersect: false
        },
        plugins: {
          title: {
            display: false
          },
          legend: {
            display: true,
            position: 'top',
            align: 'end',
            labels: {
              boxWidth: 14,
              boxHeight: 14,
              color: '#0f172a',
              font: {
                family: "'Inter', 'Segoe UI', sans-serif",
                size: 12,
                weight: '600'
              },
              usePointStyle: true,
              pointStyle: 'circle'
            }
          },
          tooltip: {
            backgroundColor: 'rgba(15, 23, 42, 0.95)',
            titleColor: '#38bdf8',
            titleFont: { weight: 'bold', size: 13 },
            bodyColor: '#ffffff',
            bodyFont: { size: 12 },
            borderColor: '#334155',
            borderWidth: 1,
            padding: 12,
            boxPadding: 6,
            usePointStyle: true,
            callbacks: {
              label: function(context) {
                const val = context.parsed.y;
                return `${context.dataset.label}: ${val !== null && val !== undefined ? Number(val).toFixed(2) : 'N/A'}`;
              },
              afterBody: function(tooltipItems) {
                if (mode === 'both' && errorData && errorData.length > 0) {
                  const idx = tooltipItems[0].dataIndex;
                  const err = errorData[idx];
                  return err !== null && err !== undefined
                    ? [`Calculated Error: ${err.toFixed(2)}%`]
                    : ['Calculated Error: N/A (Actual = 0)'];
                }
                return [];
              }
            }
          }
        },
        scales: scalesConfig
      }
    });

    this.instances[canvasId] = chart;
    return chart;
  },

  /**
   * Render or update a SCADA bar chart (Grouped or Stacked)
   * @param {string} canvasId 
   * @param {Array<string>} labels 
   * @param {Array<Object>} datasets 
   * @param {Object} options 
   */
  renderBarChart(canvasId, labels, datasets, { unit = 'kW', stacked = false, title = '' } = {}) {
    this.destroy(canvasId);
    const canvas = document.getElementById(canvasId);
    if (!canvas) return null;

    const ctx = canvas.getContext('2d');
    const chart = new Chart(ctx, {
      type: 'bar',
      data: {
        labels: labels,
        datasets: datasets
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: {
          mode: 'index',
          intersect: false
        },
        plugins: {
          legend: {
            display: true,
            position: 'top',
            align: 'end',
            labels: {
              boxWidth: 14,
              boxHeight: 14,
              color: '#0f172a',
              font: { family: "'Inter', 'Segoe UI', sans-serif", size: 12, weight: '600' },
              usePointStyle: true
            }
          },
          tooltip: {
            backgroundColor: 'rgba(15, 23, 42, 0.95)',
            titleColor: '#38bdf8',
            titleFont: { weight: 'bold', size: 13 },
            bodyColor: '#ffffff',
            bodyFont: { size: 12 },
            borderColor: '#334155',
            borderWidth: 1,
            padding: 12,
            boxPadding: 6,
            callbacks: {
              label: function(context) {
                const val = context.parsed.y;
                return `${context.dataset.label}: ${val !== null && val !== undefined ? Number(val).toFixed(2) : 'N/A'} ${unit}`;
              }
            }
          }
        },
        scales: {
          x: {
            stacked: stacked,
            grid: { color: 'rgba(226, 232, 240, 0.7)', drawBorder: false },
            ticks: {
              color: '#64748b',
              font: { family: "'Inter', sans-serif", size: 11, weight: '500' }
            }
          },
          y: {
            stacked: stacked,
            grid: { color: 'rgba(226, 232, 240, 0.7)', drawBorder: false },
            ticks: {
              color: '#475569',
              font: { family: "'Inter', sans-serif", size: 11, weight: '600' },
              callback: function(val) {
                return `${val} ${unit}`;
              }
            }
          }
        }
      }
    });

    this.instances[canvasId] = chart;
    return chart;
  }
};
