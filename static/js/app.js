/**
 * SMART ENERGY MANAGEMENT SYSTEM - SCADA / EMS Main Application
 * Professional Industrial Light Theme
 */

const App = {
  data: null,
  currentDateIso: '2026-08-05',
  currentHour: 12, // Default interval 12-13
  currentView: 'login',
  activeFeederId: 1,
  activeSolarId: 'A',
  activeBessId: 'A',
  simulationInterval: null,
  isSimulating: false,
  navigationHistory: [],

  async init() {
    Auth.init();
    await this.loadData();
    this.setupEventListeners();
    this.checkInitialRoute();
  },

  async loadData() {
    try {
      let resp;
      try {
        resp = await fetch('/api/data');
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      } catch (apiErr) {
        console.warn('Backend API /api/data error, falling back to static file:', apiErr);
        resp = await fetch('/data/data.json');
      }
      let text = await resp.text();
      text = text.replace(/:\s*NaN\b/g, ': null');
      this.data = JSON.parse(text);
      console.log('SmartFeeder SCADA dataset loaded successfully:', this.data.meta);
      this.populateDateSelectors();
    } catch (e) {
      console.error('Failed to load dataset:', e);
      this.showToast('Failed to load substation telemetry dataset.', 'error');
    }
  },

  checkInitialRoute() {
    if (!Auth.checkSession()) {
      // Auto-authenticate as default Administrator so full dashboard telemetry and charts display immediately
      Auth.login('admin', 'admin123');
    }
    this.updateUserUI();
    this.navigateTo('home');
  },

  populateDateSelectors() {
    if (!this.data || !this.data.dates) return;
    const dateSelect = document.getElementById('global-date-select');
    if (!dateSelect) return;

    dateSelect.innerHTML = '';
    this.data.dates.forEach(d => {
      const opt = document.createElement('option');
      opt.value = d.iso;
      opt.textContent = `${d.display} (${d.str})`;
      if (d.iso === this.currentDateIso) opt.selected = true;
      dateSelect.appendChild(opt);
    });

    this.syncAllCalendarInputs(this.currentDateIso);
  },

  syncAllCalendarInputs(isoDate) {
    const globalDateSelect = document.getElementById('global-date-select');
    if (globalDateSelect) {
      const match = Array.from(globalDateSelect.options).find(o => o.value === isoDate);
      if (match) globalDateSelect.value = isoDate;
    }

    const pickerIds = [
      'global-calendar-picker',
      'weather-calendar-input',
      'feeder-calendar-input',
      'solar-calendar-input',
      'bess-calendar-input'
    ];

    pickerIds.forEach(id => {
      const el = document.getElementById(id);
      if (el) el.value = isoDate;
    });
  },

  handleCalendarChange(isoDate) {
    if (!isoDate) return;
    this.currentDateIso = isoDate;
    this.syncAllCalendarInputs(isoDate);

    const hasData = this.data && this.data.records && this.data.records.some(r => r.date_iso === isoDate);
    const dnaBanner = document.getElementById('data-not-available-banner');

    if (!hasData) {
      if (dnaBanner) {
        dnaBanner.style.display = 'flex';
        const formattedDate = this.formatDateDisplay(isoDate);
        document.getElementById('dna-banner-title').textContent = `Data is Not Available for Selected Date (${formattedDate})`;
        document.getElementById('dna-banner-desc').textContent =
          `Historical telemetry in this distribution substation dataset is recorded between 05-Aug-2026 and 20-Sep-2026. Please select a date within this range or use the quick jump buttons.`;
      }
      this.showToast(`No telemetry recorded for ${isoDate}`, 'error');
    } else {
      if (dnaBanner) dnaBanner.style.display = 'none';
      this.showToast(`Substation date set to ${this.formatDateDisplay(isoDate)}`, 'info');
    }

    this.renderCurrentView();
  },

  formatDateDisplay(iso) {
    if (!iso) return '';
    const parts = iso.split('-');
    if (parts.length === 3) return `${parts[2]}-${parts[1]}-${parts[0]}`;
    return iso;
  },

  getCurrentRecord() {
    if (!this.data || !this.data.records) return null;
    return this.data.records.find(
      r => r.date_iso === this.currentDateIso && r.hour === this.currentHour
    ) || null;
  },

  getCurrentDayRecords() {
    if (!this.data || !this.data.records) return [];
    return this.data.records.filter(r => r.date_iso === this.currentDateIso);
  },

  // ==========================================
  // NAVIGATION ROUTER (Section 25)
  // ==========================================
  navigateTo(viewId, params = {}, isBack = false) {
    if (!isBack && this.currentView !== 'login' && this.currentView !== viewId) {
      this.navigationHistory.push({
        view: this.currentView,
        feederId: this.activeFeederId,
        solarId: this.activeSolarId,
        bessId: this.activeBessId
      });
    }

    this.currentView = viewId;
    if (params.feederId) this.activeFeederId = params.feederId;
    if (params.solarId) this.activeSolarId = params.solarId;
    if (params.bessId) this.activeBessId = params.bessId;

    // Toggle view containers
    document.querySelectorAll('.view-panel').forEach(p => p.classList.remove('active'));
    const targetPanel = document.getElementById(`view-${viewId}`);
    if (targetPanel) targetPanel.classList.add('active');

    // Update Breadcrumbs & Header visibility
    const isLogin = viewId === 'login';
    const appHeader = document.getElementById('app-header');
    const navSubstrip = document.getElementById('nav-substrip');

    if (appHeader) appHeader.style.display = isLogin ? 'none' : 'flex';
    if (navSubstrip) navSubstrip.style.display = isLogin ? 'none' : 'flex';

    if (!isLogin) {
      this.updateBreadcrumbs(viewId);
      this.renderCurrentView();
    }

    // Scroll to top of main content
    window.scrollTo({ top: 0, behavior: 'smooth' });
  },

  navigateBack() {
    if (this.navigationHistory.length > 0) {
      const prev = this.navigationHistory.pop();
      this.navigateTo(prev.view, prev, true);
    } else {
      this.navigateTo('home', {}, true);
    }
  },

  updateBreadcrumbs(viewId) {
    const breadcrumb = document.getElementById('breadcrumb-container');
    if (!breadcrumb) return;

    let html = `<span class="nav-link" onclick="App.navigateTo('home')">Substation Home</span>`;

    if (viewId === 'bus1') {
      html += ` <span class="nav-separator">/</span> <span class="nav-current">11 kV Bus 1 Details</span>`;
    } else if (viewId === 'bus2') {
      html += ` <span class="nav-separator">/</span> <span class="nav-current">11 kV Bus 2 Details</span>`;
    } else if (viewId === 'weather') {
      html += ` <span class="nav-separator">/</span> <span class="nav-current">Weather Monitoring & Forecasting</span>`;
    } else if (viewId === 'feeder') {
      const parentBus = this.activeFeederId <= 4 ? 'bus1' : 'bus2';
      const busLabel = this.activeFeederId <= 4 ? 'Bus 1' : 'Bus 2';
      html += ` <span class="nav-separator">/</span> <span class="nav-link" onclick="App.navigateTo('${parentBus}')">${busLabel}</span>`;
      html += ` <span class="nav-separator">/</span> <span class="nav-current">Feeder ${this.activeFeederId} Analysis</span>`;
    } else if (viewId === 'solar') {
      const parentBus = this.activeSolarId === 'A' ? 'bus1' : 'bus2';
      const busLabel = this.activeSolarId === 'A' ? 'Bus 1' : 'Bus 2';
      html += ` <span class="nav-separator">/</span> <span class="nav-link" onclick="App.navigateTo('${parentBus}')">${busLabel}</span>`;
      html += ` <span class="nav-separator">/</span> <span class="nav-current">Solar ${this.activeSolarId} Analysis</span>`;
    } else if (viewId === 'bess') {
      const parentBus = this.activeBessId === 'A' ? 'bus1' : 'bus2';
      const busLabel = this.activeBessId === 'A' ? 'Bus 1' : 'Bus 2';
      html += ` <span class="nav-separator">/</span> <span class="nav-link" onclick="App.navigateTo('${parentBus}')">${busLabel}</span>`;
      html += ` <span class="nav-separator">/</span> <span class="nav-current">BESS ${this.activeBessId} Analysis</span>`;
    }

    breadcrumb.innerHTML = html;
  },

  // ==========================================
  // RENDER CONTROLLER
  // ==========================================
  renderCurrentView() {
    const dayRecords = this.getCurrentDayRecords();
    const rec = this.getCurrentRecord();

    // Update global interval display
    const timeDisplay = document.getElementById('current-time-interval');
    if (timeDisplay && rec) timeDisplay.textContent = rec.time_interval;

    if (this.currentView === 'home') {
      this.renderHome(rec);
    } else if (this.currentView === 'bus1') {
      this.renderBus1(rec);
    } else if (this.currentView === 'bus2') {
      this.renderBus2(rec);
    } else if (this.currentView === 'weather') {
      this.renderWeatherAnalysis(dayRecords);
    } else if (this.currentView === 'feeder') {
      this.renderFeederAnalysis(dayRecords);
    } else if (this.currentView === 'solar') {
      this.renderSolarAnalysis(dayRecords);
    } else if (this.currentView === 'bess') {
      this.renderBessAnalysis(dayRecords);
    }
  },

  // ------------------------------------------
  // HOME PAGE (Section 11)
  // ------------------------------------------
  renderHome(rec) {
    if (!rec) {
      // Out of range date selected
      ['home-b1-demand', 'home-b1-voltage', 'home-b1-frequency', 'home-b1-pf', 'home-b1-bess-soc',
       'home-b2-demand', 'home-b2-voltage', 'home-b2-frequency', 'home-b2-pf', 'home-b2-bess-soc',
       'home-weather-temp', 'home-weather-humidity', 'home-weather-precip', 'home-weather-wind',
       'sld-total-demand', 'sld-b1-load', 'sld-b2-load', 'sld-solar1-gen', 'sld-solar2-gen', 'sld-bess1-p', 'sld-bess2-p'
      ].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.textContent = '--';
      });
      ChartManager.destroy('chart-home-feeders-bar');
      ChartManager.destroy('chart-home-energy-bar');
      return;
    }

    // Bus 1 Major Card
    document.getElementById('home-b1-demand').textContent = rec.bus1_demand.toFixed(2);
    document.getElementById('home-b1-voltage').textContent = rec.bus1_voltage.toFixed(2);
    document.getElementById('home-b1-frequency').textContent = rec.bus1_frequency.toFixed(2);
    document.getElementById('home-b1-pf').textContent = rec.bus1_pf.toFixed(3);
    
    const s1StatusEl = document.getElementById('home-b1-solar-status');
    s1StatusEl.textContent = rec.solar1_status;
    s1StatusEl.className = `card-status-pill ${rec.solar1_status === 'ACTIVE' ? 'status-active' : 'status-inactive'}`;
    
    const bess1StatusEl = document.getElementById('home-b1-bess-status');
    bess1StatusEl.textContent = rec.bess1_status;
    bess1StatusEl.className = `card-status-pill status-${rec.bess1_status.toLowerCase()}`;
    
    document.getElementById('home-b1-bess-soc').textContent = rec.bess1_soc.toFixed(1);

    // Bus 2 Major Card
    document.getElementById('home-b2-demand').textContent = rec.bus2_demand.toFixed(2);
    document.getElementById('home-b2-voltage').textContent = rec.bus2_voltage.toFixed(2);
    document.getElementById('home-b2-frequency').textContent = rec.bus2_frequency.toFixed(2);
    document.getElementById('home-b2-pf').textContent = rec.bus2_pf.toFixed(3);
    
    const s2StatusEl = document.getElementById('home-b2-solar-status');
    s2StatusEl.textContent = rec.solar2_status;
    s2StatusEl.className = `card-status-pill ${rec.solar2_status === 'ACTIVE' ? 'status-active' : 'status-inactive'}`;
    
    const bess2StatusEl = document.getElementById('home-b2-bess-status');
    bess2StatusEl.textContent = rec.bess2_status;
    bess2StatusEl.className = `card-status-pill status-${rec.bess2_status.toLowerCase()}`;
    
    document.getElementById('home-b2-bess-soc').textContent = rec.bess2_soc.toFixed(1);

    // Weather Major Card
    document.getElementById('home-weather-temp').textContent = rec.temperature.toFixed(1);
    document.getElementById('home-weather-humidity').textContent = rec.humidity.toFixed(1);
    document.getElementById('home-weather-precip').textContent = rec.precipitation.toFixed(2);
    document.getElementById('home-weather-wind').textContent = rec.wind_speed.toFixed(2);

    // Update SLD Visuals
    this.updateSld(rec);

    // Update Bar Charts on Home View
    const intervalEl = document.getElementById('home-bar-interval');
    if (intervalEl) intervalEl.textContent = rec.time_interval;

    // 1. Feeder Demand Loading Comparison Bar Chart (F1 to F8)
    const feederLabels = ['Feeder 1', 'Feeder 2', 'Feeder 3', 'Feeder 4', 'Feeder 5', 'Feeder 6', 'Feeder 7', 'Feeder 8'];
    const feederActuals = [rec.f1_demand, rec.f2_demand, rec.f3_demand, rec.f4_demand, rec.f5_demand, rec.f6_demand, rec.f7_demand, rec.f8_demand];
    const feederForecasts = [rec.f1_demand_forecast, rec.f2_demand_forecast, rec.f3_demand_forecast, rec.f4_demand_forecast, rec.f5_demand_forecast, rec.f6_demand_forecast, rec.f7_demand_forecast, rec.f8_demand_forecast];

    ChartManager.renderBarChart('chart-home-feeders-bar', feederLabels, [
      {
        label: 'Actual Demand (kW)',
        data: feederActuals,
        backgroundColor: '#0284c7',
        borderColor: '#0369a1',
        borderWidth: 1,
        borderRadius: 4
      },
      {
        label: 'Forecast Demand (kW)',
        data: feederForecasts,
        backgroundColor: '#f59e0b',
        borderColor: '#d97706',
        borderWidth: 1,
        borderRadius: 4
      }
    ], { unit: 'kW', title: 'Feeder Loading Profile' });

    // 2. Substation 24-Hour Energy Profile Bar Chart
    const dayRecords = this.getCurrentDayRecords();
    if (dayRecords.length > 0) {
      const dayLabels = dayRecords.map(r => r.time_interval);
      ChartManager.renderBarChart('chart-home-energy-bar', dayLabels, [
        {
          label: 'Bus 1 Demand (kW)',
          data: dayRecords.map(r => r.bus1_demand),
          backgroundColor: '#0284c7',
          borderRadius: 3
        },
        {
          label: 'Bus 2 Demand (kW)',
          data: dayRecords.map(r => r.bus2_demand),
          backgroundColor: '#6366f1',
          borderRadius: 3
        },
        {
          label: 'Total Solar Gen (kW)',
          data: dayRecords.map(r => r.solar1_gen + r.solar2_gen),
          backgroundColor: '#f59e0b',
          borderRadius: 3
        }
      ], { unit: 'kW', title: 'Substation 24-Hour Energy Profile' });
    }
  },

  updateSld(rec) {
    const sldTot = document.getElementById('sld-total-demand');
    if (sldTot) sldTot.textContent = `${rec.total_demand.toFixed(1)} kW`;

    const sldB1 = document.getElementById('sld-b1-load');
    if (sldB1) sldB1.textContent = `${rec.bus1_demand.toFixed(1)} kW | ${rec.bus1_voltage.toFixed(2)} kV`;

    const sldB2 = document.getElementById('sld-b2-load');
    if (sldB2) sldB2.textContent = `${rec.bus2_demand.toFixed(1)} kW | ${rec.bus2_voltage.toFixed(2)} kV`;

    const sldS1 = document.getElementById('sld-solar1-gen');
    if (sldS1) sldS1.textContent = `${rec.solar1_gen.toFixed(1)} kW`;

    const sldS2 = document.getElementById('sld-solar2-gen');
    if (sldS2) sldS2.textContent = `${rec.solar2_gen.toFixed(1)} kW`;

    const sldBess1 = document.getElementById('sld-bess1-p');
    if (sldBess1) sldBess1.textContent = `${rec.bess1_power.toFixed(1)} kW (${rec.bess1_soc.toFixed(0)}%)`;

    const sldBess2 = document.getElementById('sld-bess2-p');
    if (sldBess2) sldBess2.textContent = `${rec.bess2_power.toFixed(1)} kW (${rec.bess2_soc.toFixed(0)}%)`;
  },

  // ------------------------------------------
  // BUS 1 DETAILS (Section 13)
  // ------------------------------------------
  renderBus1(rec) {
    if (!rec) {
      for (let f = 1; f <= 4; f++) {
        document.getElementById(`b1-f${f}-demand`).textContent = '--';
        document.getElementById(`b1-f${f}-voltage`).textContent = '--';
        document.getElementById(`b1-f${f}-frequency`).textContent = '--';
        document.getElementById(`b1-f${f}-pf`).textContent = '--';
      }
      return;
    }

    // Feeders 1 to 4
    for (let f = 1; f <= 4; f++) {
      document.getElementById(`b1-f${f}-demand`).textContent = rec[`f${f}_demand`].toFixed(2);
      document.getElementById(`b1-f${f}-voltage`).textContent = rec[`f${f}_voltage`].toFixed(2);
      document.getElementById(`b1-f${f}-frequency`).textContent = rec.system_frequency.toFixed(2);
      document.getElementById(`b1-f${f}-pf`).textContent = rec[`f${f}_pf`].toFixed(3);
    }

    // Solar A (= Solar 1, 495 kW)
    document.getElementById('b1-solar-gen').textContent = rec.solar1_gen.toFixed(2);
    document.getElementById('b1-solar-temp').textContent = rec.temperature.toFixed(1);
    // Section 27: Grid Import and BESS Contribution "N/A"
    document.getElementById('b1-solar-grid-import').textContent = 'N/A';
    document.getElementById('b1-solar-bess-contrib').textContent = 'N/A';

    // BESS A
    document.getElementById('b1-bess-soc').textContent = rec.bess1_soc.toFixed(1);
    document.getElementById('b1-bess-soh').textContent = rec.bess1_soh.toFixed(2);
    document.getElementById('b1-bess-power').textContent = rec.bess1_power.toFixed(2);
    document.getElementById('b1-bess-energy').textContent = rec.bess1_energy.toFixed(2);
    document.getElementById('b1-bess-capacity').textContent = rec.bess1_capacity.toFixed(1);
    
    const bessStatusPill = document.getElementById('b1-bess-status');
    bessStatusPill.textContent = rec.bess1_status;
    bessStatusPill.className = `card-status-pill status-${rec.bess1_status.toLowerCase()}`;
    
    // Missing parameters explicitly N/A
    document.getElementById('b1-bess-temp').textContent = 'N/A';
    document.getElementById('b1-bess-dyn-reserve').textContent = 'N/A';
  },

  // ------------------------------------------
  // BUS 2 DETAILS (Section 14)
  // ------------------------------------------
  renderBus2(rec) {
    if (!rec) {
      for (let f = 5; f <= 8; f++) {
        document.getElementById(`b2-f${f}-demand`).textContent = '--';
        document.getElementById(`b2-f${f}-voltage`).textContent = '--';
        document.getElementById(`b2-f${f}-frequency`).textContent = '--';
        document.getElementById(`b2-f${f}-pf`).textContent = '--';
      }
      return;
    }

    // Feeders 5 to 8
    for (let f = 5; f <= 8; f++) {
      document.getElementById(`b2-f${f}-demand`).textContent = rec[`f${f}_demand`].toFixed(2);
      document.getElementById(`b2-f${f}-voltage`).textContent = rec[`f${f}_voltage`].toFixed(2);
      document.getElementById(`b2-f${f}-frequency`).textContent = rec.system_frequency.toFixed(2);
      document.getElementById(`b2-f${f}-pf`).textContent = rec[`f${f}_pf`].toFixed(3);
    }

    // Solar B (= Solar 2, 420 kW)
    document.getElementById('b2-solar-gen').textContent = rec.solar2_gen.toFixed(2);
    document.getElementById('b2-solar-temp').textContent = rec.temperature.toFixed(1);
    document.getElementById('b2-solar-grid-import').textContent = 'N/A';
    document.getElementById('b2-solar-bess-contrib').textContent = 'N/A';

    // BESS B
    document.getElementById('b2-bess-soc').textContent = rec.bess2_soc.toFixed(1);
    document.getElementById('b2-bess-soh').textContent = rec.bess2_soh.toFixed(2);
    document.getElementById('b2-bess-power').textContent = rec.bess2_power.toFixed(2);
    document.getElementById('b2-bess-energy').textContent = rec.bess2_energy.toFixed(2);
    document.getElementById('b2-bess-capacity').textContent = rec.bess2_capacity.toFixed(1);
    
    const bessStatusPill = document.getElementById('b2-bess-status');
    bessStatusPill.textContent = rec.bess2_status;
    bessStatusPill.className = `card-status-pill status-${rec.bess2_status.toLowerCase()}`;
    
    document.getElementById('b2-bess-temp').textContent = 'N/A';
    document.getElementById('b2-bess-dyn-reserve').textContent = 'N/A';
  },

  // ------------------------------------------
  // WEATHER ANALYSIS PAGE (Section 15)
  // ------------------------------------------
  renderWeatherAnalysis(dayRecords = this.getCurrentDayRecords()) {
    if (!dayRecords.length) {
      ChartManager.destroy('chart-weather-temp');
      ChartManager.destroy('chart-weather-hum');
      ChartManager.destroy('chart-weather-precip');
      const tbody = document.getElementById('weather-error-tbody');
      if (tbody) tbody.innerHTML = `<tr><td colspan="10" style="text-align:center; padding: 2rem; color: #64748b;">Telemetry data is not available for ${this.formatDateDisplay(this.currentDateIso)}. Please select a date between 05-Aug-2026 and 20-Sep-2026.</td></tr>`;
      return;
    }

    const labels = dayRecords.map(r => r.time_interval);

    // 1. Temperature Chart
    const tempMode = document.getElementById('weather-temp-mode')?.value || 'both';
    ChartManager.renderTimeSeries('chart-weather-temp', labels, {
      title: 'Ambient Temperature',
      unit: '°C',
      mode: tempMode,
      actualData: dayRecords.map(r => r.temperature),
      forecastData: dayRecords.map(r => r.temperature_forecast),
      errorData: dayRecords.map(r => r.temperature_error),
      colorActual: ChartManager.colors.temp,
      colorForecast: ChartManager.colors.forecast
    });

    // 2. Humidity Chart
    const humMode = document.getElementById('weather-hum-mode')?.value || 'both';
    ChartManager.renderTimeSeries('chart-weather-hum', labels, {
      title: 'Relative Humidity',
      unit: '%',
      mode: humMode,
      actualData: dayRecords.map(r => r.humidity),
      forecastData: dayRecords.map(r => r.humidity_forecast),
      errorData: dayRecords.map(r => r.humidity_error),
      colorActual: ChartManager.colors.humidity,
      colorForecast: ChartManager.colors.forecast
    });

    // 3. Precipitation Chart
    const precipMode = document.getElementById('weather-precip-mode')?.value || 'both';
    ChartManager.renderTimeSeries('chart-weather-precip', labels, {
      title: 'Precipitation',
      unit: 'mm',
      mode: precipMode,
      actualData: dayRecords.map(r => r.precipitation),
      forecastData: dayRecords.map(r => r.precipitation_forecast),
      errorData: dayRecords.map(r => r.precipitation_error),
      colorActual: ChartManager.colors.precip,
      colorForecast: ChartManager.colors.forecast
    });

    // Populate Weather Hourly Error Table
    this.renderWeatherErrorTable(dayRecords);
  },

  renderWeatherErrorTable(dayRecords) {
    const tbody = document.getElementById('weather-error-tbody');
    if (!tbody) return;

    tbody.innerHTML = dayRecords.map(r => `
      <tr>
        <td><strong>${r.time_interval}</strong></td>
        <td>${r.temperature.toFixed(2)} °C</td>
        <td>${r.temperature_forecast.toFixed(2)} °C</td>
        <td><span class="card-status-pill ${r.temperature_error !== null ? 'status-active' : ''}">${r.temperature_error !== null ? r.temperature_error.toFixed(2) + '%' : 'N/A'}</span></td>
        <td>${r.humidity.toFixed(1)} %</td>
        <td>${r.humidity_forecast.toFixed(1)} %</td>
        <td><span class="card-status-pill ${r.humidity_error !== null ? 'status-active' : ''}">${r.humidity_error !== null ? r.humidity_error.toFixed(2) + '%' : 'N/A'}</span></td>
        <td>${r.precipitation.toFixed(3)} mm</td>
        <td>${r.precipitation_forecast.toFixed(3)} mm</td>
        <td><span class="card-status-pill ${r.precipitation_error !== null ? 'status-active' : ''}">${r.precipitation_error !== null ? r.precipitation_error.toFixed(2) + '%' : 'N/A'}</span></td>
      </tr>
    `).join('');
  },

  // ------------------------------------------
  // FEEDER ANALYSIS PAGE (Section 16)
  // ------------------------------------------
  renderFeederAnalysis(dayRecords = this.getCurrentDayRecords()) {
    const fNum = this.activeFeederId;
    const fKey = `f${fNum}`;

    document.getElementById('feeder-analysis-name').textContent = `Feeder ${fNum} (Bus ${fNum <= 4 ? 1 : 2})`;

    if (!dayRecords.length) {
      document.getElementById('feeder-peak-val').textContent = 'N/A';
      document.getElementById('feeder-peak-time').textContent = 'N/A';
      document.getElementById('feeder-peak-duration').textContent = 'N/A';
      ChartManager.destroy('chart-feeder-demand');
      const tbody = document.getElementById('feeder-error-tbody');
      if (tbody) tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding: 2rem; color: #64748b;">Telemetry data is not available for ${this.formatDateDisplay(this.currentDateIso)}. Please select a date between 05-Aug-2026 and 20-Sep-2026.</td></tr>`;
      return;
    }

    // Peak Demand Stats from precalculated daily peaks
    const datePeaks = this.data && this.data.daily_peaks ? this.data.daily_peaks[this.currentDateIso] : null;
    const fPeak = datePeaks ? datePeaks[`feeder_${fNum}`] : null;

    if (fPeak) {
      document.getElementById('feeder-peak-val').textContent = `${fPeak.peak_demand_kw.toFixed(2)} kW`;
      document.getElementById('feeder-peak-time').textContent = fPeak.peak_time;
      document.getElementById('feeder-peak-duration').textContent = fPeak.peak_duration;
    }

    // Feeder Demand Chart
    const labels = dayRecords.map(r => r.time_interval);
    const mode = document.getElementById('feeder-chart-mode')?.value || 'both';

    ChartManager.renderTimeSeries('chart-feeder-demand', labels, {
      title: `Feeder ${fNum} Demand`,
      unit: 'kW',
      mode: mode,
      actualData: dayRecords.map(r => r[`${fKey}_demand`]),
      forecastData: dayRecords.map(r => r[`${fKey}_demand_forecast`]),
      errorData: dayRecords.map(r => r[`${fKey}_demand_error`]),
      colorActual: ChartManager.colors.actual,
      colorForecast: ChartManager.colors.forecast
    });

    // Populate Feeder Hourly Error Table
    this.renderFeederErrorTable(dayRecords, fNum);
  },

  renderFeederErrorTable(dayRecords, fNum) {
    const tbody = document.getElementById('feeder-error-tbody');
    if (!tbody) return;

    const fKey = `f${fNum}`;
    tbody.innerHTML = dayRecords.map(r => {
      const err = r[`${fKey}_demand_error`];
      return `
        <tr>
          <td><strong>${r.time_interval}</strong></td>
          <td>${r[`${fKey}_demand`].toFixed(2)} kW</td>
          <td>${r[`${fKey}_demand_forecast`].toFixed(2)} kW</td>
          <td><span class="card-status-pill ${err !== null ? 'status-active' : ''}">${err !== null ? err.toFixed(2) + '%' : 'N/A'}</span></td>
          <td>${r[`${fKey}_voltage`].toFixed(2)} kV</td>
          <td>${r.system_frequency.toFixed(2)} Hz</td>
          <td>${r[`${fKey}_pf`].toFixed(3)}</td>
        </tr>
      `;
    }).join('');
  },

  // ------------------------------------------
  // SOLAR ANALYSIS PAGE (Section 17)
  // ------------------------------------------
  renderSolarAnalysis(dayRecords = this.getCurrentDayRecords()) {
    const sId = this.activeSolarId;
    const sNum = sId === 'A' ? 1 : 2;
    const sKey = `solar${sNum}_gen`;
    const capacity = sNum === 1 ? 495 : 420;

    document.getElementById('solar-analysis-title').textContent = `Solar ${sId} (Connected to Bus ${sNum})`;
    document.getElementById('solar-analysis-capacity').textContent = `${capacity} kW`;

    if (!dayRecords.length) {
      ChartManager.destroy('chart-solar-gen');
      const utilBox = document.getElementById('solar-util-container');
      if (utilBox) utilBox.innerHTML = '';
      const tbody = document.getElementById('solar-error-tbody');
      if (tbody) tbody.innerHTML = `<tr><td colspan="6" style="text-align:center; padding: 2rem; color: #64748b;">Telemetry data is not available for ${this.formatDateDisplay(this.currentDateIso)}. Please select a date between 05-Aug-2026 and 20-Sep-2026.</td></tr>`;
      return;
    }

    const labels = dayRecords.map(r => r.time_interval);
    const mode = document.getElementById('solar-chart-mode')?.value || 'both';

    // Chart 1: Solar Generation Actual vs Forecast
    ChartManager.renderTimeSeries('chart-solar-gen', labels, {
      title: `Solar ${sId} Generation`,
      unit: 'kW',
      mode: mode,
      actualData: dayRecords.map(r => r[sKey]),
      forecastData: dayRecords.map(r => r[`${sKey}_forecast`]),
      errorData: dayRecords.map(r => r[`${sKey}_error`]),
      colorActual: ChartManager.colors.solar,
      colorForecast: ChartManager.colors.forecast
    });

    // Chart 2: Solar Generated vs Utilized (Section 17: Displays "Solar Utilization Data Not Available")
    const utilBox = document.getElementById('solar-util-container');
    if (utilBox) {
      utilBox.innerHTML = `
        <div class="chart-empty-placeholder">
          <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="#64748b" stroke-width="2">
            <circle cx="12" cy="12" r="10"></circle>
            <line x1="12" y1="8" x2="12" y2="12"></line>
            <line x1="12" y1="16" x2="12.01" y2="16"></line>
          </svg>
          <div style="font-weight: 700; font-size: 1.05rem; color: #0f172a;">Solar Utilization Data Not Available</div>
          <div style="font-size: 0.82rem; color: #64748b; max-width: 440px; text-align: center;">
            Substation metering dataset does not measure dedicated captive solar utilization. In accordance with system engineering guidelines, utilization is not fabricated.
          </div>
        </div>
      `;
    }

    // Solar Error Table
    this.renderSolarErrorTable(dayRecords, sNum);
  },

  renderSolarErrorTable(dayRecords, sNum) {
    const tbody = document.getElementById('solar-error-tbody');
    if (!tbody) return;

    const sKey = `solar${sNum}_gen`;
    tbody.innerHTML = dayRecords.map(r => {
      const err = r[`${sKey}_error`];
      return `
        <tr>
          <td><strong>${r.time_interval}</strong></td>
          <td>${r[sKey].toFixed(2)} kW</td>
          <td>${r[`${sKey}_forecast`].toFixed(2)} kW</td>
          <td><span class="card-status-pill ${err !== null ? 'status-active' : ''}">${err !== null ? err.toFixed(2) + '%' : 'N/A'}</span></td>
          <td>N/A</td>
          <td>${r.temperature.toFixed(1)} °C</td>
        </tr>
      `;
    }).join('');
  },

  // ------------------------------------------
  // BESS ANALYSIS PAGE (Section 18)
  // ------------------------------------------
  renderBessAnalysis(dayRecords = this.getCurrentDayRecords()) {
    const bId = this.activeBessId;
    const bNum = bId === 'A' ? 1 : 2;
    const bKey = `bess${bNum}`;

    document.getElementById('bess-analysis-title').textContent = `BESS ${bId} (Connected to Bus ${bNum})`;

    if (!dayRecords.length) {
      ChartManager.destroy('chart-bess-power');
      ChartManager.destroy('chart-bess-energy');
      ChartManager.destroy('chart-bess-soc');
      ChartManager.destroy('chart-bess-soh');
      const tbody = document.getElementById('bess-error-tbody');
      if (tbody) tbody.innerHTML = `<tr><td colspan="11" style="text-align:center; padding: 2rem; color: #64748b;">Telemetry data is not available for ${this.formatDateDisplay(this.currentDateIso)}. Please select a date between 05-Aug-2026 and 20-Sep-2026.</td></tr>`;
      return;
    }

    const labels = dayRecords.map(r => r.time_interval);

    // 1. Power Chart
    const pMode = document.getElementById('bess-power-mode')?.value || 'both';
    ChartManager.renderTimeSeries('chart-bess-power', labels, {
      title: 'BESS Active Power',
      unit: 'kW',
      mode: pMode,
      actualData: dayRecords.map(r => r[`${bKey}_power`]),
      forecastData: dayRecords.map(r => r[`${bKey}_power_forecast`]),
      errorData: dayRecords.map(r => r[`${bKey}_power_error`]),
      colorActual: ChartManager.colors.bessPower,
      colorForecast: ChartManager.colors.forecast
    });

    // 2. Energy Chart
    const eMode = document.getElementById('bess-energy-mode')?.value || 'both';
    ChartManager.renderTimeSeries('chart-bess-energy', labels, {
      title: 'BESS Energy Level',
      unit: 'kWh',
      mode: eMode,
      actualData: dayRecords.map(r => r[`${bKey}_energy`]),
      forecastData: dayRecords.map(r => r[`${bKey}_energy_forecast`]),
      errorData: dayRecords.map(r => r[`${bKey}_energy_error`]),
      colorActual: ChartManager.colors.bessEnergy,
      colorForecast: ChartManager.colors.forecast
    });

    // 3. SOC Chart
    const socMode = document.getElementById('bess-soc-mode')?.value || 'both';
    ChartManager.renderTimeSeries('chart-bess-soc', labels, {
      title: 'State of Charge (SOC)',
      unit: '%',
      mode: socMode,
      actualData: dayRecords.map(r => r[`${bKey}_soc`]),
      forecastData: dayRecords.map(r => r[`${bKey}_soc_forecast`]),
      errorData: dayRecords.map(r => r[`${bKey}_soc_error`]),
      colorActual: ChartManager.colors.bessSoc,
      colorForecast: ChartManager.colors.forecast
    });

    // 4. SOH Chart
    const sohMode = document.getElementById('bess-soh-mode')?.value || 'both';
    ChartManager.renderTimeSeries('chart-bess-soh', labels, {
      title: 'State of Health (SOH)',
      unit: '%',
      mode: sohMode,
      actualData: dayRecords.map(r => r[`${bKey}_soh`]),
      forecastData: dayRecords.map(r => r[`${bKey}_soh_forecast`]),
      errorData: dayRecords.map(r => r[`${bKey}_soh_error`]),
      colorActual: ChartManager.colors.bessSoh,
      colorForecast: ChartManager.colors.forecast
    });

    // Populate BESS Hourly Error Table
    this.renderBessErrorTable(dayRecords, bNum);
  },

  renderBessErrorTable(dayRecords, bNum) {
    const tbody = document.getElementById('bess-error-tbody');
    if (!tbody) return;

    const bKey = `bess${bNum}`;
    tbody.innerHTML = dayRecords.map(r => {
      const pErr = r[`${bKey}_power_error`];
      const eErr = r[`${bKey}_energy_error`];
      const socErr = r[`${bKey}_soc_error`];
      const sohErr = r[`${bKey}_soh_error`];
      return `
        <tr>
          <td><strong>${r.time_interval}</strong></td>
          <td>${r[`${bKey}_power`].toFixed(1)}</td>
          <td><span class="card-status-pill ${pErr !== null ? 'status-active' : ''}">${pErr !== null ? pErr.toFixed(1) + '%' : 'N/A'}</span></td>
          <td>${r[`${bKey}_energy`].toFixed(1)}</td>
          <td><span class="card-status-pill ${eErr !== null ? 'status-active' : ''}">${eErr !== null ? eErr.toFixed(1) + '%' : 'N/A'}</span></td>
          <td>${r[`${bKey}_soc`].toFixed(1)}%</td>
          <td><span class="card-status-pill ${socErr !== null ? 'status-active' : ''}">${socErr !== null ? socErr.toFixed(1) + '%' : 'N/A'}</span></td>
          <td>${r[`${bKey}_soh`].toFixed(2)}%</td>
          <td><span class="card-status-pill ${sohErr !== null ? 'status-active' : ''}">${sohErr !== null ? sohErr.toFixed(2) + '%' : 'N/A'}</span></td>
          <td><span class="card-status-pill status-${r[`${bKey}_status`].toLowerCase()}">${r[`${bKey}_status`]}</span></td>
          <td>${r[`${bKey}_capacity`].toFixed(1)}</td>
        </tr>
      `;
    }).join('');
  },

  // ==========================================
  // EXCEL REPORT & MODALS (Section 22)
  // ==========================================
  triggerExcelDownload(type) {
    const dayRecords = this.getCurrentDayRecords();
    if (!dayRecords.length) {
      this.showToast(`Cannot export: No measurement records exist for ${this.formatDateDisplay(this.currentDateIso)}.`, 'error');
      return;
    }

    const dateStr = dayRecords[0].date_str;

    if (type === 'feeder') {
      ExcelExporter.exportFeederReport(this.activeFeederId, dateStr, dayRecords);
    } else if (type === 'weather') {
      ExcelExporter.exportWeatherReport(dateStr, dayRecords);
    } else if (type === 'solar') {
      ExcelExporter.exportSolarReport(this.activeSolarId, dateStr, dayRecords);
    } else if (type === 'bess') {
      ExcelExporter.exportBessReport(this.activeBessId, dateStr, dayRecords);
    }

    this.showToast(`SmartFeeder_Hourly_Report_${dateStr}.xlsx downloaded!`, 'success');
  },

  openHourlyReportModal(type) {
    const dayRecords = this.getCurrentDayRecords();
    if (!dayRecords.length) {
      this.showToast(`No telemetry data available for ${this.formatDateDisplay(this.currentDateIso)}.`, 'error');
      return;
    }

    const modal = document.getElementById('report-preview-modal');
    const titleEl = document.getElementById('report-modal-title');
    const previewContent = document.getElementById('report-modal-preview-area');
    const dlBtn = document.getElementById('report-modal-download-btn');

    const dateStr = dayRecords[0].date_str;
    titleEl.textContent = `Hourly Report Preview: SmartFeeder_Hourly_Report_${dateStr}.xlsx`;

    let previewHtml = '';
    if (type === 'feeder') {
      const fNum = this.activeFeederId;
      const fKey = `f${fNum}`;
      previewHtml = `
        <div style="margin-bottom:0.75rem; font-size:0.85rem; color:#64748b;">
          Generating Feeder report for <strong>Feeder ${fNum}</strong> on <strong>${dateStr}</strong>.
        </div>
        <div class="scada-table-wrap" style="max-height: 380px;">
          <table class="scada-table">
            <thead>
              <tr>
                <th>Time</th><th>Actual Demand (kW)</th><th>Forecast Demand (kW)</th><th>Error %</th>
                <th>Voltage (kV)</th><th>Voltage Type</th><th>Frequency (Hz)</th><th>Freq Type</th>
                <th>Power Factor</th><th>PF Type</th>
              </tr>
            </thead>
            <tbody>
              ${dayRecords.map(r => {
                const err = r[`${fKey}_demand_error`];
                return `
                  <tr>
                    <td>${r.time_interval}</td>
                    <td>${r[`${fKey}_demand`].toFixed(2)}</td>
                    <td>${r[`${fKey}_demand_forecast`].toFixed(2)}</td>
                    <td>${err !== null ? err.toFixed(2) + '%' : 'N/A'}</td>
                    <td>${r[`${fKey}_voltage`].toFixed(2)}</td>
                    <td>Synthetic Simulation</td>
                    <td>${r.system_frequency.toFixed(2)}</td>
                    <td>Synthetic Simulation</td>
                    <td>${r[`${fKey}_pf`].toFixed(3)}</td>
                    <td>Synthetic Simulation</td>
                  </tr>
                `;
              }).join('')}
            </tbody>
          </table>
        </div>
      `;
    } else if (type === 'weather') {
      previewHtml = `
        <div style="margin-bottom:0.75rem; font-size:0.85rem; color:#64748b;">
          Generating Weather telemetry report on <strong>${dateStr}</strong>.
        </div>
        <div class="scada-table-wrap" style="max-height: 380px;">
          <table class="scada-table">
            <thead>
              <tr>
                <th>Time</th><th>Actual Temp (°C)</th><th>Forecast Temp</th><th>Temp Err %</th>
                <th>Actual Hum (%)</th><th>Forecast Hum</th><th>Hum Err %</th>
                <th>Actual Precip (mm)</th><th>Forecast Precip</th><th>Precip Err %</th>
              </tr>
            </thead>
            <tbody>
              ${dayRecords.map(r => `
                <tr>
                  <td>${r.time_interval}</td>
                  <td>${r.temperature.toFixed(2)}</td>
                  <td>${r.temperature_forecast.toFixed(2)}</td>
                  <td>${r.temperature_error !== null ? r.temperature_error.toFixed(2) + '%' : 'N/A'}</td>
                  <td>${r.humidity.toFixed(1)}</td>
                  <td>${r.humidity_forecast.toFixed(1)}</td>
                  <td>${r.humidity_error !== null ? r.humidity_error.toFixed(2) + '%' : 'N/A'}</td>
                  <td>${r.precipitation.toFixed(3)}</td>
                  <td>${r.precipitation_forecast.toFixed(3)}</td>
                  <td>${r.precipitation_error !== null ? r.precipitation_error.toFixed(2) + '%' : 'N/A'}</td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      `;
    } else if (type === 'solar') {
      const sNum = this.activeSolarId === 'A' ? 1 : 2;
      const sKey = `solar${sNum}_gen`;
      previewHtml = `
        <div style="margin-bottom:0.75rem; font-size:0.85rem; color:#64748b;">
          Generating Solar generation & utilization report for <strong>Solar ${this.activeSolarId}</strong> on <strong>${dateStr}</strong>.
        </div>
        <div class="scada-table-wrap" style="max-height: 380px;">
          <table class="scada-table">
            <thead>
              <tr>
                <th>Time</th><th>Actual Solar Gen (kW)</th><th>Forecast Solar Gen (kW)</th><th>Error %</th>
                <th>Solar Utilized</th><th>Temperature (°C)</th>
              </tr>
            </thead>
            <tbody>
              ${dayRecords.map(r => {
                const err = r[`${sKey}_error`];
                return `
                  <tr>
                    <td>${r.time_interval}</td>
                    <td>${r[sKey].toFixed(2)}</td>
                    <td>${r[`${sKey}_forecast`].toFixed(2)}</td>
                    <td>${err !== null ? err.toFixed(2) + '%' : 'N/A'}</td>
                    <td>N/A</td>
                    <td>${r.temperature.toFixed(1)}</td>
                  </tr>
                `;
              }).join('')}
            </tbody>
          </table>
        </div>
      `;
    } else if (type === 'bess') {
      const bNum = this.activeBessId === 'A' ? 1 : 2;
      const bKey = `bess${bNum}`;
      previewHtml = `
        <div style="margin-bottom:0.75rem; font-size:0.85rem; color:#64748b;">
          Generating BESS state and electrical report for <strong>BESS ${this.activeBessId}</strong> on <strong>${dateStr}</strong>.
        </div>
        <div class="scada-table-wrap" style="max-height: 380px;">
          <table class="scada-table">
            <thead>
              <tr>
                <th>Time</th><th>Power (kW)</th><th>P. Err</th><th>Energy (kWh)</th><th>E. Err</th>
                <th>SOC (%)</th><th>SOC Err</th><th>SOH (%)</th><th>Status</th><th>Capacity (kWh)</th>
              </tr>
            </thead>
            <tbody>
              ${dayRecords.map(r => `
                <tr>
                  <td>${r.time_interval}</td>
                  <td>${r[`${bKey}_power`].toFixed(1)}</td>
                  <td>${r[`${bKey}_power_error`] !== null ? r[`${bKey}_power_error`].toFixed(1) + '%' : 'N/A'}</td>
                  <td>${r[`${bKey}_energy`].toFixed(1)}</td>
                  <td>${r[`${bKey}_energy_error`] !== null ? r[`${bKey}_energy_error`].toFixed(1) + '%' : 'N/A'}</td>
                  <td>${r[`${bKey}_soc`].toFixed(1)}</td>
                  <td>${r[`${bKey}_soc_error`] !== null ? r[`${bKey}_soc_error`].toFixed(1) + '%' : 'N/A'}</td>
                  <td>${r[`${bKey}_soh`].toFixed(2)}</td>
                  <td>${r[`${bKey}_status`]}</td>
                  <td>${r[`${bKey}_capacity`].toFixed(1)}</td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      `;
    }

    previewContent.innerHTML = previewHtml;
    dlBtn.onclick = () => {
      this.triggerExcelDownload(type);
      modal.classList.remove('open');
    };

    modal.classList.add('open');
  },

  // ==========================================
  // EVENT LISTENERS & UI CONTROLS
  // ==========================================
  setupEventListeners() {
    // Login form submit
    const loginForm = document.getElementById('login-form');
    if (loginForm) {
      loginForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const u = document.getElementById('login-username').value;
        const p = document.getElementById('login-password').value;
        const res = Auth.login(u, p);
        if (res.success) {
          this.updateUserUI();
          this.navigateTo('home');
          this.showToast(`Welcome back, ${res.user.name}!`, 'success');
        } else {
          const alertEl = document.getElementById('login-alert');
          alertEl.textContent = res.message;
          alertEl.classList.add('show', 'alert-error');
        }
      });
    }

    // Password show/hide toggle
    const togglePassBtn = document.getElementById('toggle-password-visibility');
    if (togglePassBtn) {
      togglePassBtn.addEventListener('click', () => {
        const passInput = document.getElementById('login-password');
        if (passInput.type === 'password') {
          passInput.type = 'text';
          togglePassBtn.innerHTML = `
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"></path>
              <line x1="1" y1="1" x2="23" y2="23"></line>
            </svg>
          `;
        } else {
          passInput.type = 'password';
          togglePassBtn.innerHTML = `
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path>
              <circle cx="12" cy="12" r="3"></circle>
            </svg>
          `;
        }
      });
    }

    // Global Hour / Interval Selector
    const hourSelect = document.getElementById('global-hour-select');
    if (hourSelect) {
      hourSelect.addEventListener('change', (e) => {
        this.currentHour = parseInt(e.target.value, 10);
        this.renderCurrentView();
      });
    }

    // Simulation Live Play/Pause
    const simBtn = document.getElementById('sim-play-pause-btn');
    if (simBtn) {
      simBtn.addEventListener('click', () => {
        this.toggleSimulation();
      });
    }

    // User Management Modal triggers
    const userMenuBtn = document.getElementById('user-menu-btn');
    if (userMenuBtn) {
      userMenuBtn.addEventListener('click', () => {
        this.openUserManagementModal();
      });
    }

    // Modal Close buttons
    document.querySelectorAll('.modal-close-trigger').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('.modal-backdrop').forEach(m => m.classList.remove('open'));
      });
    });
  },

  toggleSimulation() {
    this.isSimulating = !this.isSimulating;
    const btn = document.getElementById('sim-play-pause-btn');
    if (this.isSimulating) {
      if (btn) btn.innerHTML = `
        <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
          <rect x="6" y="4" width="4" height="16"></rect>
          <rect x="14" y="4" width="4" height="16"></rect>
        </svg> Pause
      `;
      this.simulationInterval = setInterval(() => {
        this.currentHour = (this.currentHour + 1) % 24;
        const hourSelect = document.getElementById('global-hour-select');
        if (hourSelect) hourSelect.value = this.currentHour;
        this.renderCurrentView();
      }, 1500);
      this.showToast('Substation live playback simulation active (1.5s/hr)', 'info');
    } else {
      if (btn) btn.innerHTML = `
        <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
          <polygon points="5 3 19 12 5 21 5 3"></polygon>
        </svg> Play
      `;
      clearInterval(this.simulationInterval);
      this.simulationInterval = null;
      this.showToast('Simulation paused', 'info');
    }
  },

  updateUserUI() {
    if (!Auth.currentUser) return;
    const nameEl = document.getElementById('user-display-name');
    const roleEl = document.getElementById('user-display-role');
    const avatarEl = document.getElementById('user-display-avatar');

    if (nameEl) nameEl.textContent = Auth.currentUser.name;
    if (roleEl) roleEl.textContent = Auth.currentUser.role;
    if (avatarEl) avatarEl.textContent = Auth.currentUser.username.substring(0, 2).toUpperCase();
  },

  openUserManagementModal() {
    const modal = document.getElementById('user-mgmt-modal');
    this.cancelEditUser();
    this.renderUserList();
    modal.classList.add('open');
  },

  renderUserList() {
    const userTableBody = document.getElementById('user-mgmt-tbody');
    if (!userTableBody) return;

    userTableBody.innerHTML = Auth.users.map(u => `
      <tr>
        <td><strong>${u.username}</strong></td>
        <td>${u.name}</td>
        <td><span class="substation-badge" style="font-size:0.7rem;">${u.role}</span></td>
        <td>
          <span class="card-status-pill ${u.status === 'Active' ? 'status-active' : 'status-inactive'}">
            ${u.status}
          </span>
        </td>
        <td>${u.created_at}</td>
        <td>
          ${Auth.isAdmin() ? `
            <div style="display:flex; gap:0.35rem;">
              <button class="btn btn-secondary btn-sm" onclick="App.openEditUserDialog('${u.id}')">Edit</button>
              <button class="btn btn-secondary btn-sm" onclick="App.toggleUserStatus('${u.id}')">${u.status === 'Active' ? 'Disable' : 'Enable'}</button>
              ${u.username !== Auth.currentUser.username ? `
                <button class="btn btn-danger btn-sm" onclick="App.deleteUserAction('${u.id}')">Delete</button>
              ` : ''}
            </div>
          ` : '<span style="color:#64748b; font-size:0.75rem;">View Only</span>'}
        </td>
      </tr>
    `).join('');

    // Toggle add user form based on admin role
    const addSection = document.getElementById('add-user-section');
    if (addSection) {
      addSection.style.display = Auth.isAdmin() ? 'block' : 'none';
    }
  },

  openEditUserDialog(id) {
    const user = Auth.users.find(u => u.id === id);
    if (!user) return;

    const editSection = document.getElementById('edit-user-section');
    if (!editSection) return;

    document.getElementById('edit-usr-id').value = user.id;
    document.getElementById('edit-usr-name').value = user.name;
    document.getElementById('edit-usr-role').value = user.role;
    document.getElementById('edit-usr-password').value = '';
    document.getElementById('edit-usr-name-heading').textContent = user.username;

    editSection.style.display = 'block';
    editSection.scrollIntoView({ behavior: 'smooth' });
  },

  cancelEditUser() {
    const editSection = document.getElementById('edit-user-section');
    if (editSection) editSection.style.display = 'none';
  },

  saveEditUserSubmit() {
    const id = document.getElementById('edit-usr-id').value;
    const name = document.getElementById('edit-usr-name').value;
    const role = document.getElementById('edit-usr-role').value;
    const pass = document.getElementById('edit-usr-password').value;

    const updates = {};
    if (name) updates.name = name;
    if (role) updates.role = role;
    if (pass && pass.trim().length >= 4) {
      updates.password = pass.trim();
    } else if (pass && pass.trim().length < 4) {
      this.showToast('New password must be at least 4 characters.', 'error');
      return;
    }

    const res = Auth.updateUser(id, updates);
    if (res.success) {
      this.showToast(`User updated successfully!`, 'success');
      this.cancelEditUser();
      this.renderUserList();
      this.updateUserUI();
    } else {
      this.showToast(res.message, 'error');
    }
  },

  addNewUserSubmit() {
    if (!Auth.isAdmin()) {
      this.showToast('Administrator privileges required.', 'error');
      return;
    }

    const u = document.getElementById('new-usr-username').value;
    const p = document.getElementById('new-usr-password').value;
    const n = document.getElementById('new-usr-name').value;
    const r = document.getElementById('new-usr-role').value;

    if (!u || !p) {
      this.showToast('Username and password are required', 'error');
      return;
    }

    const res = Auth.addUser({ username: u, password: p, name: n, role: r, status: 'Active' });
    if (res.success) {
      this.showToast(`User ${u} created successfully`, 'success');
      document.getElementById('new-usr-username').value = '';
      document.getElementById('new-usr-password').value = '';
      document.getElementById('new-usr-name').value = '';
      this.renderUserList();
    } else {
      this.showToast(res.message, 'error');
    }
  },

  toggleUserStatus(id) {
    const res = Auth.toggleUserStatus(id);
    if (res.success) {
      this.showToast(`User status changed to ${res.user.status}`, 'info');
      this.renderUserList();
    } else {
      this.showToast(res.message, 'error');
    }
  },

  deleteUserAction(id) {
    const user = Auth.users.find(u => u.id === id);
    if (!user) return;
    if (confirm(`Are you sure you want to permanently delete user "${user.username}"?`)) {
      const res = Auth.deleteUser(id);
      if (res.success) {
        this.showToast(`User deleted`, 'success');
        this.renderUserList();
      } else {
        this.showToast(res.message, 'error');
      }
    }
  },

  logoutAction() {
    Auth.logout();
    document.querySelectorAll('.modal-backdrop').forEach(m => m.classList.remove('open'));
    this.navigateTo('login');
    this.showToast('You have been logged out safely.', 'info');
  },

  showToast(message, type = 'info') {
    let container = document.getElementById('toast-container');
    if (!container) {
      container = document.createElement('div');
      container.id = 'toast-container';
      container.className = 'toast-container';
      document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `<span>${message}</span>`;
    container.appendChild(toast);

    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateY(10px)';
      setTimeout(() => toast.remove(), 250);
    }, 3200);
  }
};

window.addEventListener('DOMContentLoaded', () => {
  App.init();
});
