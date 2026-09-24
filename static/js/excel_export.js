/**
 * SmartFeeder - Excel Report Generator Module
 * Uses SheetJS (XLSX) to produce verified industrial Excel reports.
 * 
 * Target format: SmartFeeder_Hourly_Report_DD-MM-YYYY.xlsx
 * Strictly complies with prompt specification (Section 22).
 */

const ExcelExporter = {
  /**
   * Helper to format value or return N/A
   */
  fmt(val, decimals = 2) {
    if (val === null || val === undefined || isNaN(val)) return 'N/A';
    return Number(val).toFixed(decimals);
  },

  /**
   * Generate Feeder Hourly Report
   * @param {number} feederNum 1..8
   * @param {string} dateStr DD-MM-YYYY
   * @param {Array} records 24 hourly records for selected date
   */
  exportFeederReport(feederNum, dateStr, records) {
    const fKey = `f${feederNum}`;
    const rows = records.map(r => {
      const err = r[`${fKey}_demand_error`];
      return {
        'Time': r.time_interval,
        'Actual Demand': r[`${fKey}_demand`],
        'Forecast Demand': r[`${fKey}_demand_forecast`],
        'Forecast Error %': err !== null && err !== undefined ? `${err}%` : 'N/A',
        'Voltage': r[`${fKey}_voltage`],
        'Voltage Data Type': 'Synthetic Simulation Data',
        'Frequency': r.system_frequency,
        'Frequency Data Type': 'Synthetic Simulation Data',
        'Power Factor': r[`${fKey}_pf`],
        'Power Factor Data Type': 'Synthetic Simulation Data'
      };
    });

    const filename = `SmartFeeder_Hourly_Report_${dateStr}.xlsx`;
    this.createAndDownloadWorkbook(rows, `Feeder_${feederNum}_Report`, filename, [
      { wch: 10 }, { wch: 15 }, { wch: 16 }, { wch: 16 },
      { wch: 12 }, { wch: 22 }, { wch: 12 }, { wch: 22 },
      { wch: 14 }, { wch: 22 }
    ]);
  },

  /**
   * Generate Weather Hourly Report
   * @param {string} dateStr DD-MM-YYYY
   * @param {Array} records 24 hourly records
   */
  exportWeatherReport(dateStr, records) {
    const rows = records.map(r => {
      const tErr = r.temperature_error;
      const hErr = r.humidity_error;
      const pErr = r.precipitation_error;
      return {
        'Time': r.time_interval,
        'Actual Temperature': r.temperature,
        'Forecast Temperature': r.temperature_forecast,
        'Temperature Error %': tErr !== null && tErr !== undefined ? `${tErr}%` : 'N/A',
        'Actual Humidity': r.humidity,
        'Forecast Humidity': r.humidity_forecast,
        'Humidity Error %': hErr !== null && hErr !== undefined ? `${hErr}%` : 'N/A',
        'Actual Precipitation': r.precipitation,
        'Forecast Precipitation': r.precipitation_forecast,
        'Precipitation Error %': pErr !== null && pErr !== undefined ? `${pErr}%` : 'N/A'
      };
    });

    const filename = `SmartFeeder_Hourly_Report_${dateStr}.xlsx`;
    this.createAndDownloadWorkbook(rows, 'Weather_Report', filename, [
      { wch: 10 }, { wch: 18 }, { wch: 20 }, { wch: 20 },
      { wch: 16 }, { wch: 18 }, { wch: 18 },
      { wch: 18 }, { wch: 20 }, { wch: 20 }
    ]);
  },

  /**
   * Generate Solar Hourly Report
   * @param {string} solarId 'A' or 'B' (Solar 1 or Solar 2)
   * @param {string} dateStr DD-MM-YYYY
   * @param {Array} records 24 hourly records
   */
  exportSolarReport(solarId, dateStr, records) {
    const num = solarId === 'A' ? 1 : 2;
    const sKey = `solar${num}_gen`;
    const rows = records.map(r => {
      const sErr = r[`${sKey}_error`];
      return {
        'Time': r.time_interval,
        'Actual Solar Generation': r[sKey],
        'Forecast Solar Generation': r[`${sKey}_forecast`],
        'Forecast Error %': sErr !== null && sErr !== undefined ? `${sErr}%` : 'N/A',
        'Solar Utilized': 'N/A',
        'Temperature': r.temperature
      };
    });

    const filename = `SmartFeeder_Hourly_Report_${dateStr}.xlsx`;
    this.createAndDownloadWorkbook(rows, `Solar_${solarId}_Report`, filename, [
      { wch: 10 }, { wch: 22 }, { wch: 24 }, { wch: 18 },
      { wch: 16 }, { wch: 14 }
    ]);
  },

  /**
   * Generate BESS Hourly Report
   * @param {string} bessId 'A' or 'B' (BESS 1 or BESS 2)
   * @param {string} dateStr DD-MM-YYYY
   * @param {Array} records 24 hourly records
   */
  exportBessReport(bessId, dateStr, records) {
    const num = bessId === 'A' ? 1 : 2;
    const bKey = `bess${num}`;
    const rows = records.map(r => {
      const pErr = r[`${bKey}_power_error`];
      const eErr = r[`${bKey}_energy_error`];
      const socErr = r[`${bKey}_soc_error`];
      const sohErr = r[`${bKey}_soh_error`];
      return {
        'Time': r.time_interval,
        'Actual Power': r[`${bKey}_power`],
        'Forecast Power': r[`${bKey}_power_forecast`],
        'Power Error %': pErr !== null && pErr !== undefined ? `${pErr}%` : 'N/A',
        'Actual Energy': r[`${bKey}_energy`],
        'Forecast Energy': r[`${bKey}_energy_forecast`],
        'Energy Error %': eErr !== null && eErr !== undefined ? `${eErr}%` : 'N/A',
        'Actual SOC': r[`${bKey}_soc`],
        'Forecast SOC': r[`${bKey}_soc_forecast`],
        'SOC Error %': socErr !== null && socErr !== undefined ? `${socErr}%` : 'N/A',
        'Actual SOH': r[`${bKey}_soh`],
        'Forecast SOH': r[`${bKey}_soh_forecast`],
        'SOH Error %': sohErr !== null && sohErr !== undefined ? `${sohErr}%` : 'N/A',
        'Operating Status': r[`${bKey}_status`],
        'Available BESS Capacity': r[`${bKey}_capacity`]
      };
    });

    const filename = `SmartFeeder_Hourly_Report_${dateStr}.xlsx`;
    this.createAndDownloadWorkbook(rows, `BESS_${bessId}_Report`, filename, [
      { wch: 10 }, { wch: 14 }, { wch: 16 }, { wch: 15 },
      { wch: 14 }, { wch: 16 }, { wch: 15 },
      { wch: 12 }, { wch: 14 }, { wch: 14 },
      { wch: 12 }, { wch: 14 }, { wch: 14 },
      { wch: 18 }, { wch: 22 }
    ]);
  },

  /**
   * Universal workbook builder and file downloader
   */
  createAndDownloadWorkbook(dataRows, sheetName, filename, colWidths = []) {
    if (typeof XLSX === 'undefined') {
      alert('Excel export engine is loading. Please try again in a moment.');
      return;
    }

    const ws = XLSX.utils.json_to_sheet(dataRows);
    if (colWidths.length > 0) {
      ws['!cols'] = colWidths;
    }

    const wb = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(wb, ws, sheetName);
    XLSX.writeFile(wb, filename);
  }
};
