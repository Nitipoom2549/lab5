"""Vanilla JavaScript embedded in the Lab 06 standalone page."""

PAGE_JS = r"""
(function () {
  "use strict";

  var PRESETS = __PRESETS__;
  var SELF_CHECK = __SELF_CHECK__;

  var FAMILY_LABELS = {
    jfet: "N-channel JFET",
    dmosfet: "N-channel d-MOSFET",
    emosfet: "N-channel e-MOSFET"
  };
  var BIAS_LABELS = {
    fixed: "Fixed Bias",
    self: "Self-Bias",
    divider: "Voltage-Divider Bias",
    feedback: "Drain Feedback Bias"
  };
  var SUPPORTED_BIASES = {
    jfet: ["fixed", "self", "divider"],
    dmosfet: ["fixed", "self", "divider"],
    emosfet: ["fixed", "divider", "feedback"]
  };
  var PARAM_SPECS = {
    vdd: { label: "VDD (แรงดันแหล่งจ่าย)", unit: "V", min: 1, max: 30, step: 0.5 },
    rd: { label: "RD (Drain Resistor)", unit: "kΩ", min: 0, max: 10, step: 0.5 },
    rs: { label: "RS (Source Resistor)", unit: "kΩ", min: 0, max: 10, step: 0.1 },
    r1: { label: "R1 (Divider Upper)", unit: "kΩ", min: 10, max: 600, step: 10 },
    r2: { label: "R2 (Divider Lower)", unit: "kΩ", min: 10, max: 600, step: 10 },
    vg: { label: "VG (Gate Bias)", unit: "V", min: -10, max: 10, step: 0.1 },
    idss: { label: "IDSS (Drain Current at VGS=0)", unit: "mA", min: 1, max: 20, step: 0.5 },
    vp: { label: "VP = VGS(off)", unit: "V", min: -10, max: -0.5, step: 0.5 },
    vt: { label: "VT (Threshold Voltage)", unit: "V", min: 0.5, max: 10, step: 0.1 },
    k: { label: "K (Conduction Parameter)", unit: "mA/V²", min: 0.1, max: 5, step: 0.05 }
  };

  var lastPresetId = "EE02";
  var lastSelfCheck = null;

  /* ---------- Model (must match src/fet_bias.py) ---------- */

  function fmt(value, digits) {
    var d = (digits === undefined) ? 3 : digits;
    var s = Number(value).toFixed(d);
    if (s.indexOf(".") !== -1) {
      s = s.replace(/0+$/, "").replace(/\.$/, "");
    }
    if (s === "-0") s = "0";
    return s;
  }

  function fmtFixed(value, digits) {
    var d = (digits === undefined) ? 3 : digits;
    var s = Number(value).toFixed(d);
    if (s === "-0.000") s = "0.000";
    return s;
  }

  function numParam(params, key, opts) {
    opts = opts || {};
    if (!Object.prototype.hasOwnProperty.call(params, key)) {
      throw new Error("missing parameter: " + key);
    }
    var value = params[key];
    if (typeof value !== "number" || !isFinite(value)) {
      throw new Error(key + " must be a finite number");
    }
    value = Number(value);
    if (opts.positive && value <= 0) {
      throw new Error(key + " must be > 0, got " + fmt(value, 6));
    }
    if (opts.nonnegative && value < 0) {
      throw new Error(key + " must be >= 0, got " + fmt(value, 6));
    }
    return value;
  }

  function shockley(idss, vp, vgs) {
    if (vgs <= vp) return 0;
    var r = 1 - vgs / vp;
    return idss * r * r;
  }

  function squareLaw(k, vt, vgs) {
    if (vgs <= vt) return 0;
    var over = vgs - vt;
    return k * over * over;
  }

  function bisect(fn, lo, hi) {
    var fLo = fn(lo);
    var fHi = fn(hi);
    if (fLo === 0) return lo;
    if (fHi === 0) return hi;
    if (fLo * fHi > 0) throw new Error("no root bracketed in the physical range");
    for (var i = 0; i < 200; i++) {
      var mid = (lo + hi) / 2;
      var fMid = fn(mid);
      if (fMid === 0 || (hi - lo) < 1e-12) return mid;
      if (fLo * fMid < 0) {
        hi = mid;
        fHi = fMid;
      } else {
        lo = mid;
        fLo = fMid;
      }
    }
    return (lo + hi) / 2;
  }

  function finalize(o) {
    var idq = o.cutoff ? 0 : o.idq;
    var vs = idq * o.rs;
    var vd = o.vdd - idq * o.rd;
    var vgsq = o.vg - vs;
    var vdsq = vd - vs;
    var hasVp = o.vp !== undefined && o.vp !== null;
    var vdsSat = o.cutoff ? 0 : (hasVp ? vgsq - o.vp : vgsq - o.vt);
    var region, status;
    if (o.cutoff) {
      region = "cutoff";
      status = "CUTOFF";
    } else if (vdsq < 0) {
      region = "invalid";
      status = "WARNING: model not applicable (VDSQ < 0 V)";
    } else if (vdsq < vdsSat) {
      region = "ohmic";
      status = "WARNING: model not applicable (device in ohmic region)";
    } else {
      region = "saturation";
      status = "PASS";
    }
    return {
      family: o.family,
      bias: o.bias,
      device_model: hasVp ? "Shockley" : "Square-law",
      idq_ma: idq,
      vgsq_v: vgsq,
      vdsq_v: vdsq,
      vds_sat_v: vdsSat,
      vg_v: o.vg,
      vs_v: vs,
      vd_v: vd,
      region: region,
      status: status
    };
  }

  function validateFamilyBias(family, bias) {
    if (!Object.prototype.hasOwnProperty.call(SUPPORTED_BIASES, family)) {
      throw new Error("unsupported FET family: " + family);
    }
    if (SUPPORTED_BIASES[family].indexOf(bias) === -1) {
      throw new Error(
        bias + " bias is not supported for " + family + "; choose one of " +
        SUPPORTED_BIASES[family].join(", ")
      );
    }
  }

  function solveQPoint(family, bias, params) {
    validateFamilyBias(family, bias);
    var vdd = numParam(params, "vdd", { positive: true });
    var rd = numParam(params, "rd", { nonnegative: true });
    var idss, vp, vt, k;
    if (family === "jfet" || family === "dmosfet") {
      idss = numParam(params, "idss", { positive: true });
      vp = numParam(params, "vp");
      if (vp >= 0) {
        throw new Error("VP must be < 0 V for an N-channel " + family + ", got " + fmt(vp, 6) + " V");
      }
    } else {
      vt = numParam(params, "vt", { positive: true });
      k = numParam(params, "k", { positive: true });
    }

    if (bias === "fixed") {
      var vg = numParam(params, "vg");
      var rs = 0;
      if (family === "jfet" || family === "dmosfet") {
        if (family === "jfet" && vg > 0) {
          throw new Error("VGS > 0 V is outside the N-channel JFET reverse-biased gate model");
        }
        if (vg <= vp) {
          return finalize({
            family: family, bias: bias, vdd: vdd, rd: rd, rs: rs,
            vg: vg, idq: 0, vp: vp, cutoff: true
          });
        }
        return finalize({
          family: family, bias: bias, vdd: vdd, rd: rd, rs: rs,
          vg: vg, idq: shockley(idss, vp, vg), vp: vp
        });
      }
      if (vg <= vt) {
        return finalize({
          family: family, bias: bias, vdd: vdd, rd: rd, rs: rs,
          vg: vg, idq: 0, vt: vt, cutoff: true
        });
      }
      return finalize({
        family: family, bias: bias, vdd: vdd, rd: rd, rs: rs,
        vg: vg, idq: squareLaw(k, vt, vg), vt: vt
      });
    }

    if (bias === "self") {
      var selfRs = numParam(params, "rs", { positive: true });
      var upper = Math.min(idss, Math.abs(vp) / selfRs);
      var selfId = bisect(function (i) { return shockley(idss, vp, -i * selfRs) - i; }, 0, upper);
      return finalize({
        family: family, bias: bias, vdd: vdd, rd: rd, rs: selfRs,
        vg: 0, idq: selfId, vp: vp
      });
    }

    if (bias === "divider") {
      var divRs = numParam(params, "rs", { nonnegative: true });
      var r1 = numParam(params, "r1", { positive: true });
      var r2 = numParam(params, "r2", { positive: true });
      var vgDiv = vdd * r2 / (r1 + r2);
      if (family === "jfet" || family === "dmosfet") {
        if (vgDiv <= vp) {
          return finalize({
            family: family, bias: bias, vdd: vdd, rd: rd, rs: divRs,
            vg: vgDiv, idq: 0, vp: vp, cutoff: true
          });
        }
        if (divRs === 0) {
          if (family === "jfet" && vgDiv > 0) {
            throw new Error("VGS > 0 V is outside the N-channel JFET reverse-biased gate model");
          }
          return finalize({
            family: family, bias: bias, vdd: vdd, rd: rd, rs: divRs,
            vg: vgDiv, idq: shockley(idss, vp, vgDiv), vp: vp
          });
        }
        var divUpper = (vgDiv - vp) / divRs;
        if (family === "jfet") {
          var lower = Math.max(0, vgDiv / divRs);
          var hLo = shockley(idss, vp, vgDiv - lower * divRs) - lower;
          if (hLo < -1e-9) {
            throw new Error(
              "No physical JFET root with VGS <= 0 V: gate bias VG is too high for the selected RS"
            );
          }
          var divId = hLo <= 0 ? lower : bisect(function (i) {
            return shockley(idss, vp, vgDiv - i * divRs) - i;
          }, lower, divUpper);
          return finalize({
            family: family, bias: bias, vdd: vdd, rd: rd, rs: divRs,
            vg: vgDiv, idq: divId, vp: vp
          });
        }
        var dId = bisect(function (i) {
          return shockley(idss, vp, vgDiv - i * divRs) - i;
        }, 0, divUpper);
        return finalize({
          family: family, bias: bias, vdd: vdd, rd: rd, rs: divRs,
          vg: vgDiv, idq: dId, vp: vp
        });
      }
      if (vgDiv <= vt) {
        return finalize({
          family: family, bias: bias, vdd: vdd, rd: rd, rs: divRs,
          vg: vgDiv, idq: 0, vt: vt, cutoff: true
        });
      }
      var eId;
      if (divRs === 0) {
        eId = squareLaw(k, vt, vgDiv);
      } else {
        var eUpper = (vgDiv - vt) / divRs;
        eId = bisect(function (i) {
          return squareLaw(k, vt, vgDiv - i * divRs) - i;
        }, 0, eUpper);
      }
      return finalize({
        family: family, bias: bias, vdd: vdd, rd: rd, rs: divRs,
        vg: vgDiv, idq: eId, vt: vt
      });
    }

    /* Drain-to-gate feedback (e-MOSFET, source grounded, RS = 0). */
    var fbRd = numParam(params, "rd", { positive: true });
    if (vdd <= vt) {
      return finalize({
        family: family, bias: bias, vdd: vdd, rd: fbRd, rs: 0,
        vg: vdd, idq: 0, vt: vt, cutoff: true
      });
    }
    var fbUpper = (vdd - vt) / fbRd;
    var fbId = bisect(function (i) {
      return squareLaw(k, vt, vdd - i * fbRd) - i;
    }, 0, fbUpper);
    var fbVg = vdd - fbId * fbRd;
    return finalize({
      family: family, bias: bias, vdd: vdd, rd: fbRd, rs: 0,
      vg: fbVg, idq: fbId, vt: vt
    });
  }

  /* ---------- UI helpers ---------- */

  function byId(id) { return document.getElementById(id); }
  function setText(id, value) {
    var el = byId(id);
    if (el) el.textContent = value;
  }
  function findPreset(caseId) {
    for (var i = 0; i < PRESETS.length; i++) {
      if (PRESETS[i].id === caseId) return PRESETS[i];
    }
    return null;
  }
  function findPresetByCombo(family, bias) {
    for (var i = 0; i < PRESETS.length; i++) {
      if (PRESETS[i].family === family && PRESETS[i].bias === bias) return PRESETS[i];
    }
    return null;
  }
  function visibleKeys(family, bias) {
    var keys = ["vdd", "rd"];
    if (bias === "fixed") keys.push("vg");
    if (bias === "self") keys.push("rs");
    if (bias === "divider") keys.push("rs", "r1", "r2");
    if (family === "emosfet") keys.push("vt", "k");
    else keys.push("idss", "vp");
    return keys;
  }
  function readParams(family, bias) {
    var params = {};
    visibleKeys(family, bias).forEach(function (key) {
      var el = byId("p-" + key + "-num");
      if (!el) {
        params[key] = NaN;
        return;
      }
      var text = String(el.value).trim();
      params[key] = text === "" ? NaN : Number(text);
    });
    return params;
  }
  function fieldHtml(key, value) {
    var spec = PARAM_SPECS[key];
    var rangeValue = Math.min(spec.max, Math.max(spec.min, value));
    return "<div class=\"control\">" +
      "<label for=\"p-" + key + "-num\">" + spec.label + " <span class=\"unit\">(" + spec.unit + ")</span></label>" +
      "<div class=\"row\">" +
      "<input type=\"range\" id=\"p-" + key + "-range\" data-key=\"" + key + "\" min=\"" + spec.min +
      "\" max=\"" + spec.max + "\" step=\"" + spec.step + "\" value=\"" + rangeValue + "\" aria-label=\"" + spec.label + "\">" +
      "<input type=\"number\" id=\"p-" + key + "-num\" data-key=\"" + key + "\" step=\"any\" value=\"" + value + "\" aria-label=\"" + spec.label + " (" + spec.unit + ")\">" +
      "<span class=\"unit\">" + spec.unit + "</span>" +
      "</div></div>";
  }
  function renderParams(family, bias, params) {
    var host = byId("params");
    host.innerHTML = visibleKeys(family, bias).map(function (key) {
      return fieldHtml(key, params[key]);
    }).join("");
    var hints = {
      fixed: "Fixed Bias: Source ต่อกราวด์ (RS = 0) และ VGS = VG; JFET ต้องมี VG ≤ 0 V, ส่วน d-MOSFET ใช้ VGS บวกได้",
      self: "Self-Bias: Gate อ้างกราวด์ผ่าน RG (IG ≈ 0, VG ≈ 0) และ VGS = −ID·RS",
      divider: "Voltage-Divider: VG = VDD·R2/(R1+R2) แล้ว VGS = VG − ID·RS; R1, R2 ต้องมากกว่า 0",
      feedback: "Drain Feedback: Gate ต่อ Drain ผ่าน RG (IG ≈ 0) ทำให้ VG ≈ VD; Source ต่อกราวด์ (RS = 0)"
    };
    setText("bias-hint", hints[bias] || "");
  }
  function updateBiasOptions(family, selected) {
    var select = byId("bias");
    select.innerHTML = SUPPORTED_BIASES[family].map(function (bias) {
      return "<option value=\"" + bias + "\">" + BIAS_LABELS[bias] + "</option>";
    }).join("");
    if (selected && SUPPORTED_BIASES[family].indexOf(selected) !== -1) {
      select.value = selected;
    }
  }
  function updateCaseNoteFromPreset(spec) {
    setText("case-note", spec.id + " · " + spec.title + " — " + spec.note);
  }
  function markCustom() {
    var preset = byId("preset");
    if (preset.value !== "custom") preset.value = "custom";
    var spec = findPreset(lastPresetId);
    var extra = spec ? (" (เริ่มจาก " + spec.id + " · " + spec.title + ")") : "";
    setText("case-note", "กำหนดเอง" + extra + " — ปรับค่าแล้ว Q-point, วงจร และกราฟอัปเดตทันที");
  }
  function loadPreset(caseId) {
    var spec = findPreset(caseId);
    if (!spec) return;
    lastPresetId = spec.id;
    byId("family").value = spec.family;
    updateBiasOptions(spec.family, spec.bias);
    byId("bias").value = spec.bias;
    byId("preset").value = spec.id;
    renderParams(spec.family, spec.bias, spec.params);
    updateCaseNoteFromPreset(spec);
    renderAll();
  }

  /* ---------- Result and equations ---------- */

  function formulaNumber(value) {
    return fmt(value, 4);
  }

  function buildEquations(family, bias, params, q) {
    var device, biasText;
    if (family === "emosfet") {
      device = "ID = K(VGS − VT)² = " + formulaNumber(params.k) +
        " × (VGS − " + formulaNumber(params.vt) + ")² mA · ใช้เมื่อ VGS > VT; ถ้า VGS ≤ VT → ID = 0 (cutoff)";
    } else if (family === "jfet") {
      device = "ID = IDSS(1 − VGS/VP)² = " + formulaNumber(params.idss) +
        " × (1 − VGS/(" + formulaNumber(params.vp) + "))² mA · ใช้เมื่อ VP < VGS ≤ 0";
    } else {
      device = "ID = IDSS(1 − VGS/VP)² = " + formulaNumber(params.idss) +
        " × (1 − VGS/(" + formulaNumber(params.vp) + "))² mA · ใช้เมื่อ VP < VGS (รวม VGS บวกได้)";
    }

    if (bias === "fixed") {
      biasText = "Fixed Bias (Source grounded, RS = 0): VGS = VG = " + fmtFixed(params.vg, 3) + " V";
    } else if (bias === "self") {
      biasText = "Self-Bias: VG = 0 V → VGS = −ID·RS = −ID × " + formulaNumber(params.rs) + " kΩ";
    } else if (bias === "divider") {
      var vg = params.vdd * params.r2 / (params.r1 + params.r2);
      biasText = "Voltage-Divider: VG = VDD·R2/(R1+R2) = " +
        formulaNumber(params.vdd) + "×" + formulaNumber(params.r2) + "/(" +
        formulaNumber(params.r1) + "+" + formulaNumber(params.r2) + ") = " +
        fmtFixed(vg, 3) + " V → VGS = VG − ID·RS = " +
        fmtFixed(vg, 3) + " − ID×" + formulaNumber(params.rs) + " kΩ";
    } else {
      biasText = "Drain Feedback: IG ≈ 0 → VG ≈ VD = VDD − ID·RD = " +
        formulaNumber(params.vdd) + " − ID×" + formulaNumber(params.rd) +
        " kΩ; Source grounded → VGS = VG = VDS";
    }

    var nodeText = "VG = " + fmtFixed(q.vg_v, 3) + " V; VS = IDQ·RS = " +
      fmtFixed(q.vs_v, 3) + " V; VD = VDD − IDQ·RD = " + fmtFixed(q.vd_v, 3) +
      " V → VGS = VG − VS = " + fmtFixed(q.vgsq_v, 3) + " V; VDS = VD − VS = " +
      fmtFixed(q.vdsq_v, 3) + " V";

    var checkText;
    if (q.region === "cutoff") {
      checkText = "IDQ = 0 mA → CUTOFF (" +
        (family === "emosfet" ? "VGSQ ≤ VT" : "VGSQ ≤ VP") +
        "); VG = " + fmtFixed(q.vg_v, 3) + " V, VS = 0 V, VD = VDD = " +
        fmtFixed(q.vd_v, 3) + " V; ไม่มี channel จึงไม่คำนวณ VDS,sat (แสดง 0 V)";
    } else {
      var threshold = family === "emosfet" ? "VT" : "VP";
      var thresholdValue = family === "emosfet" ? params.vt : params.vp;
      checkText = "IDQ = " + fmtFixed(q.idq_ma, 3) + " mA, VGSQ = " + fmtFixed(q.vgsq_v, 3) +
        " V; VDS,sat = VGSQ − " + threshold + " = " + fmtFixed(q.vgsq_v, 3) + " − (" +
        fmtFixed(thresholdValue, 3) + ") = " + fmtFixed(q.vds_sat_v, 3) + " V; VDSQ = " +
        fmtFixed(q.vdsq_v, 3) + " V → ";
      if (q.region === "saturation") {
        checkText += "VDSQ ≥ VDS,sat → saturation → PASS";
      } else if (q.region === "ohmic") {
        checkText += "VDSQ < VDS,sat → device in ohmic region → saturation model not applicable (WARNING)";
      } else {
        checkText += "VDSQ < 0 V → model not applicable (WARNING)";
      }
    }
    return { device: device, bias: biasText, node: nodeText, check: checkText };
  }

  function showInvalid(message) {
    ["idq", "vgsq", "vdsq", "vdssat", "region", "vg", "vs", "vd"].forEach(function (id) {
      setText(id, "—");
    });
    var badge = byId("status-badge");
    badge.textContent = "INVALID";
    badge.className = "badge invalid";
    var warning = byId("warning");
    warning.style.display = "block";
    warning.textContent = "INVALID: " + message;
    ["eq-device", "eq-bias", "eq-node", "eq-check"].forEach(function (id) { setText(id, "—"); });
    setText("transfer-note", "ไม่แสดงกราฟขณะ input ไม่ผ่าน validation");
    setText("loadline-note", "ไม่แสดงกราฟขณะ input ไม่ผ่าน validation");
  }

  function updateResult(family, bias, params, q) {
    setText("res-device", FAMILY_LABELS[family] + " · " + BIAS_LABELS[bias]);
    setText("res-device-short", FAMILY_LABELS[family] + " / " + BIAS_LABELS[bias]);
    setText("res-title", "Q-point · " + FAMILY_LABELS[family]);
    setText("idq", fmtFixed(q.idq_ma, 3) + " mA");
    setText("vgsq", fmtFixed(q.vgsq_v, 3) + " V");
    setText("vdsq", fmtFixed(q.vdsq_v, 3) + " V");
    setText("vdssat", fmtFixed(q.vds_sat_v, 3) + " V");
    setText("region", q.region);
    setText("vg", fmtFixed(q.vg_v, 3) + " V");
    setText("vs", fmtFixed(q.vs_v, 3) + " V");
    setText("vd", fmtFixed(q.vd_v, 3) + " V");

    var badge = byId("status-badge");
    var selfCheckFailed = lastSelfCheck && lastSelfCheck.allPass === false;
    if (q.region === "saturation") {
      badge.textContent = selfCheckFailed ? "WARNING" : "PASS";
      badge.className = selfCheckFailed ? "badge warn" : "badge pass";
    } else if (q.region === "cutoff") {
      badge.textContent = "CUTOFF";
      badge.className = "badge cutoff";
    } else if (q.region === "ohmic") {
      badge.textContent = "WARNING";
      badge.className = "badge warn";
    } else {
      badge.textContent = "WARNING";
      badge.className = "badge warn";
    }
    var warning = byId("warning");
    if (q.status === "PASS") {
      if (selfCheckFailed) {
        warning.style.display = "block";
        warning.textContent = "SELF-CHECK FAIL — ตารางตรวจสอบภายในหน้าเว็บไม่ผ่าน จึงไม่ยืนยันผล PASS";
      } else {
        warning.style.display = "none";
        warning.textContent = "";
      }
    } else {
      warning.style.display = "block";
      if (q.region === "cutoff") {
        warning.textContent = "CUTOFF — " + (family === "emosfet" ? "VGSQ ≤ VT" : "VGSQ ≤ VP") +
          " ทำให้ IDQ = 0 mA; อุปกรณ์ไม่นำกระแส";
      } else {
        warning.textContent = q.status +
          (q.region === "ohmic" ? " — ค่า Q จากสมการ saturation ไม่ใช่ Q-point ที่ใช้ได้จริง" : "");
      }
    }

    var eq = buildEquations(family, bias, params, q);
    setText("eq-device", eq.device);
    setText("eq-bias", eq.bias);
    setText("eq-node", eq.node);
    setText("eq-check", eq.check);

    if (q.region === "saturation") {
      setText("transfer-note", "จุดตัด Device Transfer กับ Bias Relation: VGSQ = " +
        fmtFixed(q.vgsq_v, 3) + " V, IDQ = " + fmtFixed(q.idq_ma, 3) +
        " mA (Q อยู่บนเส้นทั้งสอง)");
      setText("loadline-note", "Q อยู่บน Drain Load Line: VDSQ = VDD − IDQ(RD + RS) = " +
        fmtFixed(q.vdsq_v, 3) + " V, IDQ = " + fmtFixed(q.idq_ma, 3) + " mA");
    } else if (q.region === "cutoff") {
      setText("transfer-note", "Cutoff: IDQ = 0 mA ที่ VGSQ = " + fmtFixed(q.vgsq_v, 3) +
        " V; Bias Relation ตัดแกน ID = 0 (ไม่ใช่ Shockley/Square-law ที่นำกระแส)");
      setText("loadline-note", "Q อยู่ที่ปลายล่างของ Drain Load Line: VDSQ = VDD = " +
        fmtFixed(q.vdsq_v, 3) + " V, IDQ = 0 mA");
    } else {
      setText("transfer-note", "มีจุดตัดทางคณิตศาสตร์ที่ VGSQ = " + fmtFixed(q.vgsq_v, 3) +
        " V, IDQ = " + fmtFixed(q.idq_ma, 3) + " mA แต่ Operating Region ไม่ผ่านเงื่อนไข");
      setText("loadline-note", "Q อยู่บน Drain Load Line ที่ VDSQ = " + fmtFixed(q.vdsq_v, 3) +
        " V, IDQ = " + fmtFixed(q.idq_ma, 3) + " mA — ต้องอ่าน Warning ประกอบ");
    }
  }

  /* ---------- Circuit schematic (inline SVG) ---------- */

  function pval(params, key, digits) {
    var v = params[key];
    if (typeof v !== "number" || !isFinite(v)) return "—";
    return fmtFixed(v, digits === undefined ? 2 : digits);
  }

  function circuitSvg(family, bias, params, q) {
    var w = 440, h = 470;
    var rs = (typeof params.rs === "number" && isFinite(params.rs)) ? params.rs : 0;
    var hasRs = (bias === "self" || bias === "divider") && rs > 0;
    var railStart = (bias === "feedback") ? 220 : 140;
    var railMid = (railStart + 290) / 2;
    var deviceLabel = family === "jfet" ? "Q1 · N-JFET" :
      (family === "dmosfet" ? "Q1 · N d-MOSFET" : "Q1 · N e-MOSFET");
    var s = [];
    s.push("<rect width=\"" + w + "\" height=\"" + h + "\" fill=\"#f7fafc\" rx=\"10\"/>");
    s.push("<defs>");
    s.push("<marker id=\"jarrow\" markerWidth=\"8\" markerHeight=\"8\" refX=\"7\" refY=\"4\" orient=\"auto\"><path d=\"M0 0 L8 4 L0 8 Z\" fill=\"#395f75\"/></marker>");
    s.push("<marker id=\"bmarrow\" markerWidth=\"8\" markerHeight=\"8\" refX=\"7\" refY=\"4\" orient=\"auto\"><path d=\"M0 0 L8 4 L0 8 Z\" fill=\"#395f75\"/></marker>");
    s.push("</defs>");
    s.push("<g stroke=\"#395f75\" stroke-width=\"2.4\" fill=\"none\" stroke-linecap=\"round\">");
    /* VDD rail, RD and drain */
    s.push("<path d=\"M290 28 V56\"/>");
    s.push("<rect x=\"278\" y=\"56\" width=\"24\" height=\"54\" fill=\"#ffffff\"/>");
    s.push("<path d=\"M290 110 V150\"/>");
    /* Source path and optional RS */
    s.push("<path d=\"M290 250 V300\"/>");
    if (hasRs) {
      s.push("<rect x=\"278\" y=\"300\" width=\"24\" height=\"54\" fill=\"#ffffff\"/>");
      s.push("<path d=\"M290 354 V408\"/>");
    } else {
      s.push("<path d=\"M290 250 V408\"/>");
    }
    /* ground rail and symbol */
    s.push("<path d=\"M" + railStart + " 408 H290\"/>");
    s.push("<path d=\"M" + railMid + " 408 V418\"/>");
    s.push("<path d=\"M" + (railMid - 15) + " 418 H" + (railMid + 15) + "\"/>");
    s.push("<path d=\"M" + (railMid - 9) + " 425 H" + (railMid + 9) + "\"/>");
    s.push("<path d=\"M" + (railMid - 4) + " 432 H" + (railMid + 4) + "\"/>");

    /* Device channel / gate / body */
    if (family === "jfet") {
      s.push("<path d=\"M290 150 V250\" stroke-width=\"5\"/>");
      s.push("<path d=\"M270 172 V228\"/>");
      s.push("<path d=\"M270 200 H288\" marker-end=\"url(#jarrow)\"/>");
    } else if (family === "dmosfet") {
      s.push("<path d=\"M290 150 V250\" stroke-width=\"4\"/>");
      s.push("<path d=\"M270 172 V228\"/>");
      s.push("<path d=\"M344 232 H292\" marker-end=\"url(#bmarrow)\"/>");
      s.push("<path d=\"M344 232 V240\"/>");
    } else {
      s.push("<path d=\"M290 150 V177\" stroke-width=\"4\"/>");
      s.push("<path d=\"M290 188 V212\" stroke-width=\"4\"/>");
      s.push("<path d=\"M290 224 V250\" stroke-width=\"4\"/>");
      s.push("<path d=\"M270 172 V228\"/>");
      s.push("<path d=\"M344 232 H292\" marker-end=\"url(#bmarrow)\"/>");
      s.push("<path d=\"M344 232 V240\"/>");
    }
    /* D and S terminal taps */
    s.push("<path d=\"M290 160 H344\"/>");
    s.push("<path d=\"M290 240 H344\"/>");
    /* Gate network */
    if (bias === "fixed") {
      s.push("<path d=\"M270 200 H140 V244\"/>");
      s.push("<circle cx=\"140\" cy=\"262\" r=\"18\" fill=\"#ffffff\"/>");
      s.push("<path d=\"M140 280 V408\"/>");
    } else if (bias === "self") {
      s.push("<path d=\"M270 200 H140 V242\"/>");
      s.push("<rect x=\"128\" y=\"242\" width=\"24\" height=\"56\" fill=\"#ffffff\"/>");
      s.push("<path d=\"M140 298 V408\"/>");
    } else if (bias === "divider") {
      s.push("<path d=\"M290 42 H140 V72\"/>");
      s.push("<rect x=\"128\" y=\"72\" width=\"24\" height=\"56\" fill=\"#ffffff\"/>");
      s.push("<path d=\"M140 128 V224\"/>");
      s.push("<rect x=\"128\" y=\"224\" width=\"24\" height=\"56\" fill=\"#ffffff\"/>");
      s.push("<path d=\"M140 280 V408\"/>");
      s.push("<path d=\"M140 200 H270\"/>");
    } else {
      s.push("<path d=\"M270 200 H120 V192\"/>");
      s.push("<rect x=\"108\" y=\"136\" width=\"24\" height=\"56\" fill=\"#ffffff\"/>");
      s.push("<path d=\"M120 136 V132 H290\"/>");
    }
    s.push("</g>");

    /* junction dots */
    s.push("<g fill=\"#395f75\">");
    s.push("<circle cx=\"290\" cy=\"28\" r=\"4\"/>");
    if (bias === "divider") s.push("<circle cx=\"140\" cy=\"200\" r=\"4\"/>");
    if (bias === "feedback") s.push("<circle cx=\"290\" cy=\"132\" r=\"4\"/>");
    s.push("</g>");

    /* labels */
    s.push("<g fill=\"#17344b\" font-family=\"Tahoma, sans-serif\" font-size=\"12\">");
    s.push("<text x=\"290\" y=\"19\" text-anchor=\"middle\" font-weight=\"700\">+VDD " + pval(params, "vdd") + " V</text>");
    s.push("<text x=\"312\" y=\"80\" font-weight=\"700\">RD</text>");
    s.push("<text x=\"312\" y=\"96\">" + pval(params, "rd") + " kΩ</text>");
    if (hasRs) {
      s.push("<text x=\"312\" y=\"322\" font-weight=\"700\">RS</text>");
      s.push("<text x=\"312\" y=\"338\">" + pval(params, "rs") + " kΩ</text>");
    } else {
      s.push("<text x=\"312\" y=\"326\" fill=\"#486275\" font-size=\"11\">RS = 0</text>");
    }
    s.push("<text x=\"352\" y=\"164\" font-weight=\"700\">D</text>");
    s.push("<text x=\"352\" y=\"246\" font-weight=\"700\">S</text>");
    s.push("<text x=\"316\" y=\"198\" font-weight=\"700\" font-size=\"11\">" + deviceLabel + "</text>");
    s.push("<text x=\"16\" y=\"24\" font-size=\"11\" fill=\"#486275\">IG ≈ 0 (DC)</text>");
    s.push("<text x=\"" + railMid + "\" y=\"452\" text-anchor=\"middle\" font-weight=\"700\">GND</text>");

    if (bias === "fixed") {
      s.push("<text x=\"205\" y=\"189\" font-weight=\"700\">G</text>");
      s.push("<text x=\"140\" y=\"266\" text-anchor=\"middle\" font-size=\"10\" font-weight=\"700\">VG</text>");
      s.push("<text x=\"166\" y=\"256\" font-weight=\"700\">VG = " + pval(params, "vg") + " V</text>");
      s.push("<text x=\"166\" y=\"272\" font-size=\"10\" fill=\"#486275\">เทียบ GND (Source grounded)</text>");
    } else if (bias === "self") {
      s.push("<text x=\"164\" y=\"262\" font-weight=\"700\">RG</text>");
      s.push("<text x=\"164\" y=\"278\" font-size=\"11\">1 MΩ</text>");
      s.push("<text x=\"205\" y=\"188\" font-size=\"11\" fill=\"#486275\">VG ≈ 0</text>");
      s.push("<text x=\"205\" y=\"218\" font-size=\"11\" fill=\"#486275\">IG ≈ 0</text>");
    } else if (bias === "divider") {
      s.push("<text x=\"164\" y=\"92\" font-weight=\"700\">R1</text>");
      s.push("<text x=\"164\" y=\"108\" font-size=\"11\">" + pval(params, "r1") + " kΩ</text>");
      s.push("<text x=\"164\" y=\"246\" font-weight=\"700\">R2</text>");
      s.push("<text x=\"164\" y=\"262\" font-size=\"11\">" + pval(params, "r2") + " kΩ</text>");
      var vgText = "—";
      if (typeof params.vdd === "number" && typeof params.r1 === "number" &&
          typeof params.r2 === "number" && isFinite(params.vdd) &&
          isFinite(params.r1) && isFinite(params.r2) && (params.r1 + params.r2) > 0) {
        vgText = fmtFixed(params.vdd * params.r2 / (params.r1 + params.r2), 2);
      }
      s.push("<text x=\"164\" y=\"216\" font-size=\"11\" fill=\"#486275\">VG = " + vgText + " V</text>");
      s.push("<text x=\"205\" y=\"188\" font-size=\"11\" fill=\"#486275\">IG ≈ 0</text>");
    } else {
      s.push("<text x=\"205\" y=\"189\" font-weight=\"700\">G</text>");
      s.push("<text x=\"142\" y=\"156\" font-weight=\"700\">RG</text>");
      s.push("<text x=\"142\" y=\"172\" font-size=\"11\">1 MΩ</text>");
      s.push("<text x=\"152\" y=\"214\" font-size=\"11\" fill=\"#486275\">IG ≈ 0</text>");
      s.push("<text x=\"204\" y=\"124\" font-size=\"11\" fill=\"#486275\">VG ≈ VD</text>");
    }
    if (q && q.status !== "PASS") {
      s.push("<text x=\"16\" y=\"46\" font-size=\"11\" fill=\"#a65a2c\" font-weight=\"700\">สถานะ: " +
        (q.region === "cutoff" ? "CUTOFF" : "WARNING") + "</text>");
    }
    s.push("</g>");
    return s.join("");
  }

  /* ---------- Canvas plotting ---------- */

  function preparePlot(id) {
    var canvas = byId(id);
    var w = 640, h = 420;
    var dpr = window.devicePixelRatio || 1;
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
    var ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, w, h);
    return { ctx: ctx, w: w, h: h };
  }

  function clearCanvasMessage(env, message) {
    var ctx = env.ctx;
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, env.w, env.h);
    ctx.fillStyle = "#a3251c";
    ctx.font = "bold 16px Tahoma, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("INVALID", env.w / 2, env.h / 2 - 10);
    ctx.fillStyle = "#486275";
    ctx.font = "12px Tahoma, sans-serif";
    ctx.fillText(message || "ดูข้อความ validation ด้านบน", env.w / 2, env.h / 2 + 16);
  }

  function tickLabel(v) {
    if (Math.abs(v) < 1e-9) return "0";
    var a = Math.abs(v);
    if (a >= 100) return String(Math.round(v));
    if (a >= 10) return String(Math.round(v * 10) / 10);
    return String(Math.round(v * 100) / 100);
  }

  function mapX(v, xMin, xMax, p) {
    return p.x0 + (v - xMin) / (xMax - xMin) * (p.x1 - p.x0);
  }
  function mapY(v, yMin, yMax, p) {
    return p.y1 - (v - yMin) / (yMax - yMin) * (p.y1 - p.y0);
  }

  function plotFrame(env, xMin, xMax, yMin, yMax, xLabel, yLabel) {
    var ctx = env.ctx;
    var p = { x0: 62, x1: env.w - 16, y0: 22, y1: env.h - 46 };
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, env.w, env.h);
    ctx.font = "11px Tahoma, sans-serif";
    ctx.lineWidth = 1;
    for (var i = 0; i <= 5; i++) {
      var x = p.x0 + (p.x1 - p.x0) * i / 5;
      var xv = xMin + (xMax - xMin) * i / 5;
      ctx.strokeStyle = "#e6edf3";
      ctx.beginPath();
      ctx.moveTo(x, p.y0);
      ctx.lineTo(x, p.y1);
      ctx.stroke();
      ctx.fillStyle = "#486275";
      ctx.textAlign = "center";
      ctx.fillText(tickLabel(xv), x, p.y1 + 17);
    }
    for (var j = 0; j <= 5; j++) {
      var y = p.y1 - (p.y1 - p.y0) * j / 5;
      var yv = yMin + (yMax - yMin) * j / 5;
      ctx.strokeStyle = "#e6edf3";
      ctx.beginPath();
      ctx.moveTo(p.x0, y);
      ctx.lineTo(p.x1, y);
      ctx.stroke();
      ctx.fillStyle = "#486275";
      ctx.textAlign = "right";
      ctx.fillText(tickLabel(yv), p.x0 - 8, y + 4);
    }
    if (xMin < 0 && xMax > 0) {
      var x0 = mapX(0, xMin, xMax, p);
      ctx.strokeStyle = "#9fb4c4";
      ctx.setLineDash([3, 3]);
      ctx.beginPath();
      ctx.moveTo(x0, p.y0);
      ctx.lineTo(x0, p.y1);
      ctx.stroke();
      ctx.setLineDash([]);
    }
    ctx.strokeStyle = "#395f75";
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.moveTo(p.x0, p.y0);
    ctx.lineTo(p.x0, p.y1);
    ctx.lineTo(p.x1, p.y1);
    ctx.stroke();
    ctx.fillStyle = "#486275";
    ctx.font = "12px Tahoma, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(xLabel, (p.x0 + p.x1) / 2, env.h - 10);
    ctx.save();
    ctx.translate(15, (p.y0 + p.y1) / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillText(yLabel, 0, 0);
    ctx.restore();
    return p;
  }

  function clipPlot(ctx, p) {
    ctx.save();
    ctx.beginPath();
    ctx.rect(p.x0, p.y0, p.x1 - p.x0, p.y1 - p.y0);
    ctx.clip();
  }

  function qColor(q) {
    if (q && q.status === "PASS") return "#103658";
    if (q && q.region === "cutoff") return "#7a5b00";
    return "#a33322";
  }

  function drawQGuides(ctx, p, xMin, xMax, yMin, yMax, xv, yv, color) {
    var qx = mapX(xv, xMin, xMax, p);
    var qy = mapY(yv, yMin, yMax, p);
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.1;
    ctx.setLineDash([4, 4]);
    ctx.beginPath();
    ctx.moveTo(p.x0, qy);
    ctx.lineTo(qx, qy);
    ctx.lineTo(qx, p.y1);
    ctx.stroke();
    ctx.setLineDash([]);
  }

  function drawQDot(ctx, p, xMin, xMax, yMin, yMax, xv, yv, q, label) {
    var qx = mapX(xv, xMin, xMax, p);
    var qy = mapY(yv, yMin, yMax, p);
    var color = qColor(q);
    ctx.fillStyle = color;
    ctx.strokeStyle = "#ffffff";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(qx, qy, 6.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = color;
    ctx.font = "bold 11px Tahoma, sans-serif";
    var rightSide = qx > p.x0 + (p.x1 - p.x0) * 0.60;
    ctx.textAlign = rightSide ? "right" : "left";
    var lx = qx + (rightSide ? -10 : 10);
    var ly = qy < p.y0 + 30 ? qy + 19 : qy - 11;
    if (ly < p.y0 + 14) ly = p.y0 + 14;
    if (ly > p.y1 - 7) ly = p.y1 - 7;
    ctx.fillText(label, lx, ly);
  }

  function drawTransferGraph(family, bias, params, q) {
    var env = preparePlot("transfer-plot");
    if (!q) {
      clearCanvasMessage(env);
      return;
    }
    var ctx = env.ctx;
    var deviceAt;
    var xMin, xMax, yMax;
    var vgRef = (typeof params.vg === "number" && isFinite(params.vg)) ? params.vg : 0;

    if (family === "emosfet") {
      deviceAt = function (vgs) { return squareLaw(params.k, params.vt, vgs); };
      xMin = Math.min(0, q.vgsq_v, vgRef) - 0.25;
      xMax = Math.max(params.vt * 1.5, q.vgsq_v * 1.25 + 0.5, vgRef * 1.25 + 0.5, 4);
      yMax = deviceAt(xMax);
    } else {
      deviceAt = function (vgs) { return shockley(params.idss, params.vp, vgs); };
      /* Keep the Q point inside the Shockley x-domain (e.g. cutoff when VGSQ < VP). */
      xMin = Math.min(params.vp * 1.12, q.vgsq_v - 0.25);
      var posRef = Math.max(0, q.vgsq_v, (bias === "fixed" || bias === "divider") ? vgRef : 0);
      if (family === "dmosfet") posRef = Math.max(posRef, 0.5 * Math.abs(params.vp));
      xMax = posRef > 0 ? posRef * 1.18 : Math.max(0, q.vgsq_v) * 1.18;
      if (xMax < 0.3) xMax = 0.3;
      yMax = family === "dmosfet" ? deviceAt(xMax) : deviceAt(0);
    }
    if (!(yMax > 0)) yMax = 1;
    yMax = yMax * 1.12;
    var p = plotFrame(env, xMin, xMax, 0, yMax, "VGS (V)", "ID (mA)");

    /* Region hints and shading */
    if (family === "emosfet") {
      var cutX = Math.min(xMax, params.vt);
      if (cutX > xMin) {
        var shadeX = mapX(cutX, xMin, xMax, p);
        ctx.fillStyle = "#f1f5f8";
        ctx.fillRect(p.x0, p.y0, Math.max(0, shadeX - p.x0), p.y1 - p.y0);
        ctx.fillStyle = "#486275";
        ctx.font = "11px Tahoma, sans-serif";
        ctx.textAlign = "left";
        ctx.fillText("VGS ≤ VT (cutoff)", p.x0 + 8, p.y0 + 16);
      }
    } else if (family === "jfet" && xMax > 0) {
      var zeroX = mapX(0, xMin, xMax, p);
      ctx.fillStyle = "#fff4ea";
      ctx.fillRect(Math.max(p.x0, zeroX), p.y0, Math.max(0, p.x1 - zeroX), p.y1 - p.y0);
      ctx.fillStyle = "#a65a2c";
      ctx.font = "10px Tahoma, sans-serif";
      ctx.textAlign = "right";
      ctx.fillText("VGS > 0 (นอกแบบจำลอง JFET)", p.x1 - 8, p.y0 + 16);
    }

    clipPlot(ctx, p);
    /* Device transfer curve */
    ctx.strokeStyle = "#07766e";
    ctx.lineWidth = 2.5;
    ctx.lineJoin = "round";
    ctx.beginPath();
    var start = (family === "jfet" || family === "dmosfet") ? params.vp : xMin;
    var end = (family === "jfet") ? Math.min(0, xMax) : xMax;
    if (family === "jfet" && xMax < 0) end = xMax;
    for (var i = 0; i <= 240; i++) {
      var vgs = start + (end - start) * i / 240;
      var id = deviceAt(vgs);
      var cx = mapX(vgs, xMin, xMax, p);
      var cy = mapY(id, 0, yMax, p);
      if (i === 0) ctx.moveTo(cx, cy); else ctx.lineTo(cx, cy);
    }
    ctx.stroke();

    /* Bias relation line on the same axes */
    ctx.strokeStyle = "#a65a2c";
    ctx.lineWidth = 2.3;
    ctx.beginPath();
    if (bias === "fixed") {
      var vgFixed = params.vg;
      if (vgFixed >= xMin && vgFixed <= xMax) {
        ctx.moveTo(mapX(vgFixed, xMin, xMax, p), p.y1);
        ctx.lineTo(mapX(vgFixed, xMin, xMax, p), p.y0);
      }
    } else if (bias === "self") {
      var lo = Math.max(xMin, params.vp);
      var hi = Math.min(xMax, 0);
      if (hi >= lo) {
        ctx.moveTo(mapX(lo, xMin, xMax, p), mapY(-lo / params.rs, 0, yMax, p));
        ctx.lineTo(mapX(hi, xMin, xMax, p), mapY(-hi / params.rs, 0, yMax, p));
      }
    } else if (bias === "divider") {
      var vgDiv = params.vdd * params.r2 / (params.r1 + params.r2);
      if (params.rs > 0) {
        var dHi = Math.min(xMax, vgDiv);
        if (dHi >= xMin) {
          ctx.moveTo(mapX(xMin, xMin, xMax, p), mapY((vgDiv - xMin) / params.rs, 0, yMax, p));
          ctx.lineTo(mapX(dHi, xMin, xMax, p), mapY((vgDiv - dHi) / params.rs, 0, yMax, p));
        }
      } else if (vgDiv >= xMin && vgDiv <= xMax) {
        ctx.moveTo(mapX(vgDiv, xMin, xMax, p), p.y1);
        ctx.lineTo(mapX(vgDiv, xMin, xMax, p), p.y0);
      }
    } else {
      var fHi = Math.min(xMax, params.vdd);
      if (fHi >= xMin) {
        ctx.moveTo(mapX(xMin, xMin, xMax, p), mapY((params.vdd - xMin) / params.rd, 0, yMax, p));
        ctx.lineTo(mapX(fHi, xMin, xMax, p), mapY((params.vdd - fHi) / params.rd, 0, yMax, p));
      }
    }
    ctx.stroke();

    drawQGuides(ctx, p, xMin, xMax, 0, yMax, q.vgsq_v, q.idq_ma, qColor(q));
    ctx.restore();

    var qLabel = "Q (" + fmtFixed(q.vgsq_v, 2) + " V, " + fmtFixed(q.idq_ma, 2) + " mA)";
    drawQDot(ctx, p, xMin, xMax, 0, yMax, q.vgsq_v, q.idq_ma, q, qLabel);
  }

  function drawLoadLineGraph(family, bias, params, q) {
    var env = preparePlot("loadline-plot");
    if (!q) {
      clearCanvasMessage(env);
      return;
    }
    var ctx = env.ctx;
    var vdsq = q.vdsq_v;
    var xMin = Math.min(0, vdsq) - (vdsq < 0 ? 0.5 : 0);
    var xMax = Math.max(vdsq, params.vdd, 1) * 1.1;
    var rs = (typeof params.rs === "number" && isFinite(params.rs)) ? params.rs : 0;
    var rsum = params.rd + rs;
    var idInt = rsum > 0 ? params.vdd / rsum : Math.max(q.idq_ma * 1.5, 1);
    var yMax = Math.max(idInt, q.idq_ma, 1) * 1.12;
    var p = plotFrame(env, xMin, xMax, 0, yMax, "VDS (V)", "ID (mA)");

    if (xMin < 0) {
      var zeroX = mapX(0, xMin, xMax, p);
      ctx.fillStyle = "#fdecea";
      ctx.fillRect(p.x0, p.y0, Math.max(0, zeroX - p.x0), p.y1 - p.y0);
      ctx.fillStyle = "#a33322";
      ctx.font = "10px Tahoma, sans-serif";
      ctx.textAlign = "left";
      ctx.fillText("VDS < 0 (model limit)", p.x0 + 8, p.y0 + 16);
    }

    clipPlot(ctx, p);
    ctx.strokeStyle = "#2f6fb0";
    ctx.lineWidth = 2.4;
    ctx.beginPath();
    if (rsum > 0) {
      ctx.moveTo(mapX(xMin, xMin, xMax, p), mapY((params.vdd - xMin) / rsum, 0, yMax, p));
      ctx.lineTo(mapX(xMax, xMin, xMax, p), mapY((params.vdd - xMax) / rsum, 0, yMax, p));
    } else if (params.vdd >= xMin && params.vdd <= xMax) {
      ctx.moveTo(mapX(params.vdd, xMin, xMax, p), p.y1);
      ctx.lineTo(mapX(params.vdd, xMin, xMax, p), p.y0);
    }
    ctx.stroke();
    drawQGuides(ctx, p, xMin, xMax, 0, yMax, q.vdsq_v, q.idq_ma, qColor(q));
    ctx.restore();

    var qLabel = "Q (" + fmtFixed(q.vdsq_v, 2) + " V, " + fmtFixed(q.idq_ma, 2) + " mA)";
    drawQDot(ctx, p, xMin, xMax, 0, yMax, q.vdsq_v, q.idq_ma, q, qLabel);
  }

  /* ---------- Self-check against Python expectations ---------- */

  function approx(a, b) { return Math.abs(a - b) <= 1e-3; }

  function sameQ(actual, expected) {
    return approx(actual.idq_ma, expected.idq_ma) &&
      approx(actual.vgsq_v, expected.vgsq_v) &&
      approx(actual.vdsq_v, expected.vdsq_v) &&
      approx(actual.vg_v, expected.vg_v) &&
      approx(actual.vs_v, expected.vs_v) &&
      approx(actual.vd_v, expected.vd_v) &&
      approx(actual.vds_sat_v, expected.vds_sat_v) &&
      actual.region === expected.region &&
      actual.status === expected.status;
  }

  function trySolve(family, bias, params) {
    try {
      return { q: solveQPoint(family, bias, params), error: null };
    } catch (e) {
      return { q: null, error: e.message };
    }
  }

  function qSummary(q) {
    return "ID " + fmtFixed(q.idq_ma, 3) + " mA · VGS " + fmtFixed(q.vgsq_v, 3) +
      " V · VDS " + fmtFixed(q.vdsq_v, 3) + " V · " + q.region;
  }

  function runSelfCheck() {
    var covRows = [], limRows = [], senRows = [], senNotes = [];
    var covPass = 0, limPass = 0, senPass = 0;

    SELF_CHECK.coverage.forEach(function (item) {
      var solved = trySolve(item.family, item.bias, item.params);
      var ok = !!solved.q && sameQ(solved.q, item.expected);
      if (ok) covPass++;
      var actText = solved.q ? qSummary(solved.q) : ("error: " + solved.error);
      covRows.push("<tr><td><b>" + item.id + "</b></td><td>" + item.title +
        "</td><td>" + qSummary(item.expected) + "</td><td>" + actText +
        "</td><td class=\"" + (ok ? "pass" : "fail") + "\">" +
        (ok ? "PASS" : "FAIL") + "</td></tr>");
    });
    setText("coverage-body", "");
    byId("coverage-body").innerHTML = covRows.join("");

    SELF_CHECK.limits.forEach(function (item) {
      var solved = trySolve(item.family, item.bias, item.params);
      var ok, expText, actText;
      if (item.expected_error) {
        ok = !!solved.error;
        expText = "error (invalid input)";
        actText = solved.error ? ("error: " + solved.error) : ("no error · " + qSummary(solved.q));
      } else {
        ok = !!solved.q && sameQ(solved.q, item.expected);
        expText = qSummary(item.expected);
        actText = solved.q ? qSummary(solved.q) : ("error: " + solved.error);
      }
      if (ok) limPass++;
      limRows.push("<tr><td><b>" + item.id + "</b></td><td>" + item.label +
        "</td><td>" + expText + "</td><td>" + actText +
        "</td><td class=\"" + (ok ? "pass" : "fail") + "\">" +
        (ok ? "PASS" : "FAIL") + "</td></tr>");
    });
    byId("limits-body").innerHTML = limRows.join("");

    SELF_CHECK.sensitivity.forEach(function (item) {
      var solved = trySolve(item.family, item.bias, item.params);
      var ok = !!solved.q && sameQ(solved.q, item.expected);
      if (ok) senPass++;
      var actText = solved.q ? qSummary(solved.q) : ("error: " + solved.error);
      senRows.push("<tr><td><b>" + item.id + "</b></td><td>" + item.change +
        "</td><td>" + qSummary(item.expected) + "</td><td>" + actText +
        "</td><td class=\"" + (ok ? "pass" : "fail") + "\">" +
        (ok ? "PASS" : "FAIL") + "</td></tr>");
      senNotes.push("<li><b>" + item.id + " (" + item.base + " → " + item.change + "):</b> " +
        item.explanation + "</li>");
    });
    byId("sensitivity-body").innerHTML = senRows.join("");
    byId("sensitivity-notes").innerHTML = senNotes.join("");

    var totalCov = SELF_CHECK.coverage.length;
    var totalLim = SELF_CHECK.limits.length;
    var totalSen = SELF_CHECK.sensitivity.length;
    var allOk = (covPass === totalCov) && (limPass === totalLim) && (senPass === totalSen);
    var summary = byId("selfcheck-summary");
    summary.textContent = "Coverage EE01–EE09: " + covPass + "/" + totalCov +
      " PASS · Model limits: " + limPass + "/" + totalLim +
      " PASS · Sensitivity: " + senPass + "/" + totalSen + " PASS";
    summary.className = allOk ? "summary-ok" : "summary-fail";
    lastSelfCheck = {
      coveragePass: covPass, coverageTotal: totalCov,
      limitsPass: limPass, limitsTotal: totalLim,
      sensitivityPass: senPass, sensitivityTotal: totalSen,
      allPass: allOk
    };
    if (window.__fet) window.__fet.selfCheck = lastSelfCheck;
    return lastSelfCheck;
  }

  /* ---------- Main update and events ---------- */

  function renderAll() {
    var family = byId("family").value;
    var bias = byId("bias").value;
    setText("res-device", FAMILY_LABELS[family] + " · " + BIAS_LABELS[bias]);
    setText("res-device-short", FAMILY_LABELS[family] + " / " + BIAS_LABELS[bias]);
    setText("res-title", "Q-point · " + FAMILY_LABELS[family]);
    var params = readParams(family, bias);
    var solved = trySolve(family, bias, params);
    var q = solved.q;
    byId("circuit").innerHTML = circuitSvg(family, bias, params, q);
    if (q) {
      updateResult(family, bias, params, q);
      drawTransferGraph(family, bias, params, q);
      drawLoadLineGraph(family, bias, params, q);
    } else {
      showInvalid(solved.error);
      drawTransferGraph(family, bias, params, null);
      drawLoadLineGraph(family, bias, params, null);
    }
    window.__fet = {
      family: family, bias: bias, params: params, q: q,
      error: solved.error, selfCheck: lastSelfCheck
    };
  }

  function init() {
    var presetSelect = byId("preset");
    presetSelect.innerHTML = PRESETS.map(function (item) {
      return "<option value=\"" + item.id + "\">" + item.id + " — " + item.title + "</option>";
    }).join("") + "<option value=\"custom\">กำหนดเอง (แก้ค่าจาก preset)</option>";

    presetSelect.addEventListener("change", function () {
      if (this.value === "custom") {
        markCustom();
        renderAll();
      } else {
        loadPreset(this.value);
      }
    });
    byId("family").addEventListener("change", function () {
      var family = this.value;
      var previousBias = byId("bias").value;
      updateBiasOptions(family, previousBias);
      var spec = findPresetByCombo(family, byId("bias").value) ||
        findPresetByCombo(family, SUPPORTED_BIASES[family][0]);
      if (spec) loadPreset(spec.id);
    });
    byId("bias").addEventListener("change", function () {
      var spec = findPresetByCombo(byId("family").value, this.value);
      if (spec) loadPreset(spec.id);
    });
    byId("params").addEventListener("input", function (event) {
      var target = event.target;
      if (!target || !target.getAttribute) return;
      var key = target.getAttribute("data-key");
      if (!key) return;
      if (target.type === "range") {
        var numberInput = byId("p-" + key + "-num");
        if (numberInput) numberInput.value = target.value;
      } else {
        var rangeInput = byId("p-" + key + "-range");
        var spec = PARAM_SPECS[key];
        if (rangeInput && spec) {
          var numeric = Number(target.value);
          if (String(target.value).trim() !== "" && isFinite(numeric)) {
            rangeInput.value = Math.min(spec.max, Math.max(spec.min, numeric));
          }
        }
      }
      markCustom();
      renderAll();
    });
    byId("reset").addEventListener("click", function () {
      loadPreset(lastPresetId);
    });

    runSelfCheck();
    loadPreset("EE02");
    window.__fetApi = {
      solveQPoint: solveQPoint,
      presets: PRESETS,
      selfCheck: runSelfCheck
    };
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }

})();
"""
