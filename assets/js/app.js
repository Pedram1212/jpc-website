/**
 * Jalali Pneumatic Company (JPC) - Interactive B2B Application Engine
 * شامل:
 * ۱. سبد استعلام قیمت چندقلمی (Multi-Item RFQ Drawer) با ذخیره‌سازی محلی
 * ۲. سیستم معادل‌یابی فنی برند JPC (Technical Cross-Reference)
 * ۳. ماشین‌حساب مهندسی محاسبه نیروی جک پنوماتیک (Cylinder Force Calculator)
 * ۴. نرمال‌ساز هوشمند جستجوی فارسی/انگلیسی و کپی تک‌کلیکی کدهای فنی
 */

(function () {
  "use strict";

  const initialCategory =
    document.body.getAttribute("data-page-category") || "all";

  // Application State
  const state = {
    category: initialCategory,
    brand: "all",
    searchQuery: "",
    visibleLimit: 24,
    selectedProduct: null,
    theme: localStorage.getItem("jpc_theme") || "light",
    rfqItems: loadRfqFromStorage(),
    rfqCustomerNote: localStorage.getItem("jpc_rfq_note") || "",
    rfqCompany: localStorage.getItem("jpc_rfq_company") || "",
    rfqContactPhone: localStorage.getItem("jpc_rfq_phone") || "",
    calc: {
      bore: 63,
      rod: 20,
      pressure: 6
    }
  };

  // Standard ISO Rod Diameter Map (Bore mm -> Standard Rod mm)
  const STANDARD_ROD_MAP = {
    12: 6,
    16: 6,
    20: 8,
    25: 10,
    32: 12,
    40: 16,
    50: 20,
    63: 20,
    80: 25,
    100: 25,
    125: 32,
    160: 40,
    200: 40
  };

  function loadRfqFromStorage() {
    try {
      const raw = localStorage.getItem("jpc_rfq_items");
      if (!raw) return [];
      const parsed = JSON.parse(raw);
      return Array.isArray(parsed) ? parsed : [];
    } catch (e) {
      return [];
    }
  }

  function saveRfqToStorage() {
    try {
      localStorage.setItem("jpc_rfq_items", JSON.stringify(state.rfqItems));
      localStorage.setItem("jpc_rfq_note", state.rfqCustomerNote || "");
      localStorage.setItem("jpc_rfq_company", state.rfqCompany || "");
      localStorage.setItem("jpc_rfq_phone", state.rfqContactPhone || "");
    } catch (e) {
      // ignore storage errors
    }
  }

  function syncOverlayOpenState() {
    const anyModalOpen = Array.from(
      document.querySelectorAll(".modal-backdrop")
    ).some((el) => el.classList.contains("open"));
    const rfqDrawer = document.getElementById("rfq-drawer");
    const mobileDrawer = document.getElementById("mobile-drawer");
    const anyDrawerOpen =
      (rfqDrawer && rfqDrawer.classList.contains("open")) ||
      (mobileDrawer && mobileDrawer.classList.contains("open"));
    document.body.classList.toggle(
      "overlay-open",
      Boolean(anyModalOpen || anyDrawerOpen)
    );
  }

  /**
   * Privacy-Conscious Modular Analytics Event Dispatcher (trackJpcEvent)
   * Fires structured CustomEvent('jpc:analytics') and pushes to window.dataLayer
   * without transmitting any personal customer text (PII such as phone, company name, or notes).
   */
  const ALLOWED_ANALYTICS_EVENTS = new Set([
    "search_submitted",
    "search_no_results",
    "product_opened",
    "product_added_to_rfq",
    "rfq_started",
    "rfq_submitted",
    "contact_clicked",
    "engineering_tool_opened",
    "cross_reference_used"
  ]);

  function trackJpcEvent(eventName, rawMeta) {
    if (!eventName || !ALLOWED_ANALYTICS_EVENTS.has(eventName)) return;
    const safeMeta = {};
    if (rawMeta && typeof rawMeta === "object") {
      const allowedKeys = [
        "sku",
        "brand",
        "category",
        "family",
        "resultCount",
        "queryLength",
        "matchTier",
        "channel",
        "toolName",
        "boreMm",
        "pressureBar",
        "itemCount",
        "totalQty"
      ];
      allowedKeys.forEach((k) => {
        if (rawMeta[k] !== undefined && rawMeta[k] !== null) {
          safeMeta[k] = rawMeta[k];
        }
      });
    }

    const payload = {
      event: eventName,
      timestamp: new Date().toISOString(),
      page: window.location.pathname || "/",
      meta: safeMeta
    };

    try {
      window.dataLayer = window.dataLayer || [];
      window.dataLayer.push(payload);
      window.dispatchEvent(new CustomEvent("jpc:analytics", { detail: payload }));
    } catch (e) {
      // ignore analytics dispatch errors
    }
  }
  window.trackJpcEvent = trackJpcEvent;

  /**
   * Smart Persian/Arabic/English Text & Digit Normalizer
   */
  function normalizeSearchText(input) {
    if (!input) return "";
    const persianDigits = "۰۱۲۳۴۵۶۷۸۹";
    const arabicDigits = "٠١٢٣٤٥٦٧٨٩";

    let out = String(input);

    for (let i = 0; i < 10; i++) {
      out = out.replace(new RegExp(persianDigits[i], "g"), String(i));
      out = out.replace(new RegExp(arabicDigits[i], "g"), String(i));
    }

    out = out
      .replace(/ي/g, "ی")
      .replace(/ى/g, "ی")
      .replace(/ك/g, "ک")
      .replace(/ة/g, "ه")
      .replace(/ؤ/g, "و")
      .replace(/[إأآ]/g, "ا")
      .replace(/\u200c/g, " ") // convert ZWNJ to space
      .toLowerCase();

    return out.replace(/\s+/g, " ").trim();
  }

  /**
   * Escape any dynamic/user-supplied string before it is interpolated into HTML markup
   * (innerHTML templates, attribute values or textarea bodies).
   */
  function escapeHtmlStr(str) {
    return String(str === null || str === undefined ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  /**
   * Safe accessor for the product dataset. Static pages (/guides/, /compare/) intentionally do NOT load
   * products-data.js, so window.PRODUCTS_DATA may be undefined — never throw in that case.
   */
  function getProductsList() {
    return Array.isArray(window.PRODUCTS_DATA) ? window.PRODUCTS_DATA : [];
  }

  function normalizeCompact(input) {
    return normalizeSearchText(input).replace(/[\s\-_/."']+/g, "");
  }

  /**
   * Show Toast Feedback ("کپی شد")
   */
  let toastTimer = null;
  function showToast(message) {
    let toast = document.getElementById("jpc-copy-toast");
    if (!toast) {
      toast = document.createElement("div");
      toast.id = "jpc-copy-toast";
      toast.className = "copy-toast";
      document.body.appendChild(toast);
    }
    toast.innerHTML = `
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#F59E0B" stroke-width="2.5">
        <polyline points="20 6 9 17 4 12"></polyline>
      </svg>
      <span></span>
    `;
    // Message is always inserted as plain text (never parsed as HTML)
    toast.querySelector("span").textContent = String(message === null || message === undefined ? "" : message);
    toast.classList.add("show");
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      toast.classList.remove("show");
    }, 2400);
  }

  /**
   * Copy text to clipboard with button state feedback
   */
  function copyTextToClipboard(text, buttonEl) {
    if (!text) return;
    const done = () => {
      showToast(String(text).length > 60 ? "متن کپی شد" : `کپی شد: ${text}`);
      if (buttonEl) {
        const originalHtml = buttonEl.getAttribute("data-orig-html") || buttonEl.innerHTML;
        if (!buttonEl.getAttribute("data-orig-html")) {
          buttonEl.setAttribute("data-orig-html", originalHtml);
        }
        buttonEl.classList.add("copied");
        buttonEl.innerHTML = `<span>کپی شد ✓</span>`;
        setTimeout(() => {
          buttonEl.classList.remove("copied");
          buttonEl.innerHTML = originalHtml;
        }, 1600);
      }
    };

    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done).catch(() => {
        fallbackCopy(text);
        done();
      });
    } else {
      fallbackCopy(text);
      done();
    }
  }

  function fallbackCopy(text) {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    try {
      document.execCommand("copy");
    } catch (e) {}
    document.body.removeChild(ta);
  }

  /**
   * Generate clean ISO-inspired SVG Pneumatic Schematics for each component type
   */
  function getSchematicSvg(schematicType) {
    switch (schematicType) {
      case "valve-5-2":
      case "valve-5-2-double":
      case "valve-5-3":
        return `
          <svg viewBox="0 0 120 64" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
            <rect x="20" y="14" width="40" height="36" rx="2" stroke="currentColor" stroke-width="2"/>
            <rect x="60" y="14" width="40" height="36" rx="2" stroke="currentColor" stroke-width="2"/>
            <rect x="6" y="22" width="14" height="20" rx="1" stroke="#F59E0B" stroke-width="2"/>
            <line x1="9" y1="38" x2="17" y2="26" stroke="#F59E0B" stroke-width="1.8"/>
            <path d="M100 26L106 20L110 32L114 20L118 26" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
            <line x1="32" y1="50" x2="32" y2="14" stroke="currentColor" stroke-width="1.8"/>
            <polygon points="32,14 29,20 35,20" fill="currentColor"/>
            <line x1="48" y1="14" x2="48" y2="50" stroke="currentColor" stroke-width="1.8"/>
            <polygon points="48,50 45,44 51,44" fill="currentColor"/>
            <line x1="72" y1="50" x2="88" y2="14" stroke="#F59E0B" stroke-width="1.8"/>
            <circle cx="32" cy="8" r="2.2" fill="currentColor"/>
            <circle cx="48" cy="8" r="2.2" fill="currentColor"/>
            <circle cx="40" cy="56" r="2.2" fill="#F59E0B"/>
          </svg>`;

      case "valve-3-2":
        return `
          <svg viewBox="0 0 120 64" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
            <rect x="24" y="14" width="36" height="36" rx="2" stroke="currentColor" stroke-width="2"/>
            <rect x="60" y="14" width="36" height="36" rx="2" stroke="currentColor" stroke-width="2"/>
            <rect x="10" y="22" width="14" height="20" rx="1" stroke="#F59E0B" stroke-width="2"/>
            <line x1="12" y1="38" x2="21" y2="26" stroke="#F59E0B" stroke-width="1.8"/>
            <line x1="42" y1="50" x2="42" y2="14" stroke="currentColor" stroke-width="1.8"/>
            <polygon points="42,14 39,20 45,20" fill="currentColor"/>
            <line x1="74" y1="38" x2="82" y2="38" stroke="#F59E0B" stroke-width="2"/>
            <line x1="78" y1="38" x2="78" y2="50" stroke="#F59E0B" stroke-width="2"/>
            <path d="M96 28L102 22L106 34L110 22L114 28" stroke="currentColor" stroke-width="1.8"/>
          </svg>`;

      case "cylinder-double":
      case "cylinder-tierod":
        return `
          <svg viewBox="0 0 120 64" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
            <rect x="14" y="14" width="72" height="36" rx="3" stroke="currentColor" stroke-width="2"/>
            <line x1="46" y1="14" x2="46" y2="50" stroke="#F59E0B" stroke-width="3"/>
            <line x1="46" y1="32" x2="112" y2="32" stroke="currentColor" stroke-width="4"/>
            <rect x="108" y="25" width="6" height="14" rx="1" fill="#F59E0B"/>
            <line x1="22" y1="14" x2="22" y2="6" stroke="currentColor" stroke-width="2"/>
            <line x1="78" y1="14" x2="78" y2="6" stroke="currentColor" stroke-width="2"/>
            <line x1="14" y1="20" x2="86" y2="20" stroke="currentColor" stroke-width="1" stroke-dasharray="3 3"/>
            <line x1="14" y1="44" x2="86" y2="44" stroke="currentColor" stroke-width="1" stroke-dasharray="3 3"/>
          </svg>`;

      case "cylinder-compact":
      case "cylinder-mini":
        return `
          <svg viewBox="0 0 120 64" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
            <rect x="24" y="12" width="52" height="40" rx="3" stroke="currentColor" stroke-width="2"/>
            <line x1="50" y1="12" x2="50" y2="52" stroke="#F59E0B" stroke-width="3"/>
            <line x1="50" y1="32" x2="104" y2="32" stroke="currentColor" stroke-width="4.5"/>
            <circle cx="34" cy="22" r="2.5" fill="currentColor"/>
            <circle cx="66" cy="22" r="2.5" fill="currentColor"/>
            <circle cx="34" cy="42" r="2.5" fill="currentColor"/>
            <circle cx="66" cy="42" r="2.5" fill="currentColor"/>
          </svg>`;

      case "cylinder-rodless":
        return `
          <svg viewBox="0 0 120 64" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
            <rect x="10" y="24" width="100" height="22" rx="2" stroke="currentColor" stroke-width="2"/>
            <rect x="44" y="12" width="32" height="12" rx="2" stroke="#F59E0B" stroke-width="2"/>
            <line x1="60" y1="24" x2="60" y2="46" stroke="#F59E0B" stroke-width="2.5"/>
            <line x1="18" y1="35" x2="102" y2="35" stroke="currentColor" stroke-width="1.2" stroke-dasharray="4 3"/>
          </svg>`;

      case "frl-unit":
      default:
        return `
          <svg viewBox="0 0 120 64" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
            <rect x="18" y="12" width="26" height="40" rx="2" stroke="currentColor" stroke-width="2"/>
            <line x1="31" y1="12" x2="31" y2="52" stroke="currentColor" stroke-width="1.5" stroke-dasharray="3 3"/>
            <circle cx="60" cy="32" r="14" stroke="#F59E0B" stroke-width="2"/>
            <line x1="60" y1="32" x2="67" y2="24" stroke="#F59E0B" stroke-width="2" stroke-linecap="round"/>
            <rect x="76" y="12" width="26" height="40" rx="2" stroke="currentColor" stroke-width="2"/>
            <line x1="8" y1="32" x2="18" y2="32" stroke="currentColor" stroke-width="2"/>
            <line x1="44" y1="32" x2="46" y2="32" stroke="currentColor" stroke-width="2"/>
            <line x1="74" y1="32" x2="76" y2="32" stroke="currentColor" stroke-width="2"/>
            <line x1="102" y1="32" x2="112" y2="32" stroke="currentColor" stroke-width="2"/>
          </svg>`;
    }
  }

  /**
   * Build WhatsApp URL using SITE_CONFIG.whatsappNumber
   */
  function buildWhatsAppUrl(product, customText) {
    const waNumber =
      (window.SITE_CONFIG &&
        (window.SITE_CONFIG.whatsappNumber ||
          (window.SITE_CONFIG.contact &&
            window.SITE_CONFIG.contact.whatsappNumber))) ||
      "989121305167";
    const base = `https://wa.me/${waNumber}`;

    let message = "";
    if (customText) {
      message = customText;
    } else if (product) {
      message =
        `سلام، جهت استعلام قیمت و موجودی تجهیز زیر از وب‌سایت شرکت جلالی پنوماتیک (JPC) پیام می‌دهم:\n` +
        `• نام محصول: ${product.nameFa}\n` +
        `• کد فنی: ${product.code}\n` +
        `• برند: ${product.brand}`;
    } else if (state.rfqItems.length > 0) {
      message = formatRfqWhatsAppMessage();
    } else {
      message =
        "سلام، جهت استعلام قیمت تجهیزات پنوماتیک و دریافت مشاوره فنی از وب‌سایت شرکت جلالی پنوماتیک (JPC) پیام می‌دهم.";
    }
    return `${base}?text=${encodeURIComponent(message)}`;
  }

  /**
   * Build Telegram URL using SITE_CONFIG.telegramUsername
   */
  function buildTelegramUrl(customText) {
    const tgUser =
      (window.SITE_CONFIG &&
        (window.SITE_CONFIG.telegramUsername ||
          (window.SITE_CONFIG.contact &&
            window.SITE_CONFIG.contact.telegramUsername))) ||
      "JalaliPneumatic_Sales";
    if (!customText) {
      return `https://t.me/${tgUser}`;
    }
    return `https://t.me/${tgUser}?text=${encodeURIComponent(customText)}`;
  }

  /**
   * Multi-Item RFQ List Management
   */
  function isProductInRfq(productId) {
    return state.rfqItems.some((item) => item.id === productId);
  }

  function addToRfqList(product, customNote, qtyToAdd) {
    if (!product) return;
    const addQty = Math.max(1, parseInt(qtyToAdd, 10) || 1);
    const existing = state.rfqItems.find((item) => item.id === product.id);
    if (existing) {
      existing.qty = (parseInt(existing.qty, 10) || 1) + addQty;
      if (customNote) existing.note = customNote;
    } else {
      state.rfqItems.push({
        id: product.id,
        code: product.code,
        nameFa: product.nameFa,
        brand: product.brand,
        brandFa: product.brandFa,
        portSize: product.portSize || "",
        qty: addQty,
        note: customNote || ""
      });
    }
    saveRfqToStorage();
    renderRfqUI();
    renderCatalog();
    showToast(`به لیست استعلام اضافه شد: ${product.code}`);
    trackJpcEvent("product_added_to_rfq", {
      sku: product.sku || product.code,
      brand: product.brand,
      category: product.category,
      family: product.family,
      itemCount: state.rfqItems.length
    });
  }
  window.jpcAddToRfq = function (product, qty, customNote) {
    addToRfqList(product, customNote || "", qty || 1);
  };

  function updateRfqItemQty(productId, newQty) {
    const qty = Math.max(1, parseInt(newQty, 10) || 1);
    const item = state.rfqItems.find((i) => i.id === productId);
    if (item) {
      item.qty = qty;
      saveRfqToStorage();
      renderRfqUI();
    }
  }

  function removeRfqItem(productId) {
    state.rfqItems = state.rfqItems.filter((i) => i.id !== productId);
    saveRfqToStorage();
    renderRfqUI();
    renderCatalog();
  }

  function clearRfqList() {
    state.rfqItems = [];
    state.rfqCustomerNote = "";
    saveRfqToStorage();
    renderRfqUI();
    renderCatalog();
    showToast("لیست استعلام پاک شد");
  }

  function formatRfqWhatsAppMessage() {
    if (state.rfqItems.length === 0) {
      return "سلام، جهت استعلام قیمت تجهیزات پنوماتیک از وب‌سایت شرکت جلالی پنوماتیک (JPC) پیام می‌دهم.";
    }
    const lines = state.rfqItems.map(
      (item, idx) =>
        `${idx + 1}. [${item.code}] — ${item.nameFa} | برند: ${item.brand} | تعداد: ${item.qty} عدد${
          item.note ? ` | مشخصه فنی: ${item.note}` : ""
        }`
    );
    const buyerInfo = [];
    if (state.rfqCompany && state.rfqCompany.trim()) {
      buyerInfo.push(`• نام شرکت/مجموعه: ${state.rfqCompany.trim()}`);
    }
    if (state.rfqContactPhone && state.rfqContactPhone.trim()) {
      buyerInfo.push(`• شماره تماس خریدار: ${state.rfqContactPhone.trim()}`);
    }
    const buyerSection =
      buyerInfo.length > 0 ? `\n\nمشخصات خریدار:\n${buyerInfo.join("\n")}` : "";
    const noteSection =
      state.rfqCustomerNote && state.rfqCustomerNote.trim()
        ? `\n\nتوضیحات تکمیلی سفارش:\n${state.rfqCustomerNote.trim()}`
        : "";
    return (
      `سلام، درخواست استعلام قیمت لیست اقلام زیر (BOM) را از وب‌سایت شرکت جلالی پنوماتیک (JPC) دارم:\n\n` +
      lines.join("\n") +
      buyerSection +
      noteSection +
      `\n\nلطفاً موجودی و پیش‌فاکتور را اعلام فرمایید.`
    );
  }

  function formatRfqForFormText() {
    const itemsText = state.rfqItems
      .map(
        (item, idx) =>
          `${idx + 1}) کد فنی: ${item.code} | شرح: ${item.nameFa} | برند: ${item.brand} | تعداد: ${item.qty} عدد${
            item.note ? ` | توضیح فنی: ${item.note}` : ""
          }`
      )
      .join("\n");
    if (state.rfqCustomerNote && state.rfqCustomerNote.trim()) {
      return `${itemsText}\n\nتوضیحات تکمیلی: ${state.rfqCustomerNote.trim()}`;
    }
    return itemsText;
  }

  const MAX_MAILTO_URL_LENGTH = 3600;
  const MAX_MAILTO_TEXT_LENGTH = 1800;

  function buildSafeMailtoPayload(emailAddr, subjectText, bodyText) {
    const encodedSubject = encodeURIComponent(subjectText);
    const encodedBody = encodeURIComponent(bodyText);
    const fullUrl = `mailto:${emailAddr}?subject=${encodedSubject}&body=${encodedBody}`;
    const isTooLong =
      fullUrl.length > MAX_MAILTO_URL_LENGTH ||
      (subjectText.length + bodyText.length) > MAX_MAILTO_TEXT_LENGTH;
    return {
      url: isTooLong ? `mailto:${emailAddr}?subject=${encodedSubject}` : fullUrl,
      fullUrl,
      isTooLong,
      bodyText,
      emailAddr
    };
  }

  function applyMailtoToLink(linkEl, emailAddr, subjectText, bodyText, noticeContainer) {
    if (!linkEl) return;
    const payload = buildSafeMailtoPayload(emailAddr, subjectText, bodyText);
    linkEl.href = payload.url;
    linkEl.dataset.mailtoTooLong = payload.isTooLong ? "1" : "0";
    linkEl.dataset.mailtoBody = bodyText;
    linkEl.dataset.mailtoAddr = emailAddr;
    if (!linkEl.dataset.mailtoGuardBound) {
      linkEl.dataset.mailtoGuardBound = "1";
      linkEl.addEventListener("click", (e) => {
        if (linkEl.dataset.mailtoTooLong === "1") {
          e.preventDefault();
          const fullText = linkEl.dataset.mailtoBody || "";
          const addr = linkEl.dataset.mailtoAddr || "info@jpciran.com";
          copyTextToClipboard(fullText, null);
          const msg = `متن لیست استعلام طولانی‌تر از محدودیت لینک ایمیل است. متن کامل زیر کپی شد (اگر کپی خودکار انجام نشد، آن را دستی کپی کنید) و سپس در ایمیلی به نشانی ${addr} ارسال نمایید.`;
          const targetNotice =
            noticeContainer ||
            document.getElementById("rfq-mailto-length-notice");
          if (targetNotice) {
            targetNotice.textContent = "";
            const label = document.createElement("div");
            label.textContent = msg;
            const box = document.createElement("textarea");
            box.readOnly = true;
            box.value = fullText;
            box.rows = 4;
            box.setAttribute("aria-label", "متن کامل لیست استعلام");
            box.style.cssText = "width:100%; margin-top:0.4rem; font-size:16px; background:#FFFFFF; color:#10243A;";
            targetNotice.appendChild(label);
            targetNotice.appendChild(box);
            targetNotice.style.display = "block";
          } else {
            showToast(msg);
          }
        }
      });
    }
    if (!payload.isTooLong) {
      const targetNotice =
        noticeContainer || document.getElementById("rfq-mailto-length-notice");
      if (targetNotice) {
        targetNotice.style.display = "none";
      }
    }
  }

  function updateRfqActionLinks() {
    const msg = formatRfqWhatsAppMessage();
    const waUrl = buildWhatsAppUrl(null, msg);
    const tgUrl = buildTelegramUrl(msg);
    const ch = getContactChannels();
    const subjectText =
      state.rfqItems.length > 0
        ? `درخواست پیش‌فاکتور تجهیزات پنوماتیک (BOM) - ${state.rfqCompany || "خریدار صنعتی"}`
        : "درخواست استعلام قیمت تجهیزات پنوماتیک - شرکت جلالی پنوماتیک";

    // Sync BOTH homepage-style drawer IDs and product-style drawer IDs
    const waIds = ["rfq-send-whatsapp-btn", "rfq-whatsapp-send-btn"];
    waIds.forEach((id) => {
      const el = document.getElementById(id);
      if (el) el.href = waUrl;
    });

    const tgSendBtn = document.getElementById("rfq-send-telegram-btn");
    if (tgSendBtn) {
      tgSendBtn.href = tgUrl;
    }

    const emailIds = ["rfq-email-summary-btn", "rfq-email-send-btn"];
    emailIds.forEach((id) => {
      const el = document.getElementById(id);
      if (el) {
        applyMailtoToLink(el, ch.email, subjectText, msg, null);
      }
    });
  }

  function renderRfqUI() {
    const totalItems = state.rfqItems.reduce((acc, i) => acc + i.qty, 0);
    const uniqueCount = state.rfqItems.length;

    // Update header & floating badges
    document.querySelectorAll(".js-rfq-count, .js-rfq-count-badge").forEach((el) => {
      el.textContent = String(uniqueCount);
    });

    const drawerBody =
      document.getElementById("rfq-items-container") ||
      document.getElementById("rfq-drawer-body");
    const formPopulateBtn = document.getElementById("rfq-populate-form-btn");
    const clearBtn = document.getElementById("rfq-clear-btn");

    updateRfqActionLinks();
    syncAutofilledInquiryForm();

    if (!drawerBody) return;

    if (state.rfqItems.length === 0) {
      drawerBody.innerHTML = `
        <div style="text-align: center; padding: 2.5rem 1rem; color: var(--text-muted);">
          <div style="font-size: 1rem; font-weight: 800; color: var(--text-primary); margin-bottom: 0.5rem;">
            لیست استعلام چندقلمی شما خالی است
          </div>
          <p style="font-size: 0.85rem; line-height: 1.7;">
            برای استعلام همزمان چند قطعه (BOM پروژه)، روی دکمه <strong>«+ افزودن به لیست استعلام»</strong> در کارت محصولات کلیک کنید.
          </p>
        </div>
      `;
      if (formPopulateBtn) formPopulateBtn.disabled = true;
      if (clearBtn) clearBtn.style.display = "none";
      updateFloatingWhatsApp(state.selectedProduct);
      return;
    }

    if (formPopulateBtn) formPopulateBtn.disabled = false;
    if (clearBtn) clearBtn.style.display = "inline-flex";

    drawerBody.innerHTML = `
      <div style="display:flex; align-items:center; justify-content:space-between; font-size:0.8rem; color:var(--text-muted); padding-bottom:0.4rem; border-bottom:1px solid var(--border-tech);">
        <span>اقلام انتخاب‌شده: <strong>${uniqueCount} ردیف کالا</strong></span>
        <span>مجموع تعداد: <strong>${totalItems} عدد</strong></span>
      </div>
      ${state.rfqItems
        .map(
          (item) => `
        <div class="rfq-item-card" data-rfq-id="${escapeHtmlStr(item.id)}">
          <div class="rfq-item-top">
            <div>
              <span class="mono" dir="ltr" style="font-size:0.78rem; font-weight:800; color:var(--steel-accent);">${escapeHtmlStr(item.code)}</span>
              <div class="rfq-item-title">${escapeHtmlStr(item.nameFa)}</div>
            </div>
            <button type="button" class="rfq-item-remove js-rfq-remove" data-id="${escapeHtmlStr(item.id)}" aria-label="حذف از لیست">
              حذف ✕
            </button>
          </div>
          <div style="margin-top:0.2rem;">
            <input
              type="text"
              class="rfq-notes-input js-rfq-item-note"
              data-id="${escapeHtmlStr(item.id)}"
              value="${escapeHtmlStr(item.note)}"
              placeholder="یادداشت فنی این ردیف (مثال: بوبین 24V DC، کورس 250mm، پایه LB)..."
              aria-label="یادداشت فنی ردیف کالا"
              style="width:100%; font-size:0.76rem; padding:0.35rem 0.55rem; border:1px solid var(--border-tech); border-radius:var(--radius-xs); background:var(--bg-secondary);"
            />
          </div>
          <div class="rfq-item-bottom">
            <span class="brand-badge ${item.brand === "JPC" ? "badge-jpc" : "badge-euro"}" style="font-size:0.7rem;">
              ${escapeHtmlStr(item.brand)}
            </span>
            <div style="display:flex; align-items:center; gap:0.45rem;">
              <span style="font-size:0.76rem; color:var(--text-muted);">تعداد:</span>
              <div class="rfq-qty-controls">
                <button type="button" class="rfq-qty-btn js-rfq-dec" data-id="${escapeHtmlStr(item.id)}" aria-label="کاهش تعداد">−</button>
                <input type="number" inputmode="numeric" min="1" class="rfq-qty-input js-rfq-qty-input" data-id="${escapeHtmlStr(item.id)}" value="${Number(item.qty) || 1}" aria-label="تعداد" />
                <button type="button" class="rfq-qty-btn js-rfq-inc" data-id="${escapeHtmlStr(item.id)}" aria-label="افزایش تعداد">+</button>
              </div>
            </div>
          </div>
        </div>
      `
        )
        .join("")}
      <div class="rfq-notes-box" style="display:flex; flex-direction:column; gap:0.5rem;">
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:0.5rem;">
          <input
            type="text"
            id="rfq-company-input"
            class="rfq-notes-input"
            value="${escapeHtmlStr(state.rfqCompany)}"
            placeholder="نام شرکت / کارگاه (اختیاری)"
            aria-label="نام شرکت یا کارگاه"
          />
          <input
            type="tel"
            id="rfq-phone-input"
            class="rfq-notes-input mono"
            dir="ltr"
            value="${escapeHtmlStr(state.rfqContactPhone)}"
            placeholder="شماره تماس / واتساپ"
            aria-label="شماره تماس خریدار"
          />
        </div>
        <label for="rfq-customer-notes">توضیحات کلی سفارش (شرایط ارسال، نحوه صدور پیش‌فاکتور):</label>
        <textarea
          id="rfq-customer-notes"
          class="rfq-notes-input"
          rows="2"
          placeholder="مثال: ارسال به شهرک صنعتی، نیازمند بررسی معادل JPC..."
        >${escapeHtmlStr(state.rfqCustomerNote)}</textarea>
        <div style="display:flex; gap:0.45rem; flex-wrap:wrap; padding-top:0.25rem;">
          <button type="button" class="btn btn-outline-tech btn-xs" id="rfq-copy-summary-btn" style="flex:1;">
            کپی متن کامل لیست استعلام
          </button>
          <a href="mailto:info@jpciran.com" class="btn btn-outline-tech btn-xs" id="rfq-email-summary-btn" style="flex:1; justify-content:center;">
            ارسال با ایمیل
          </a>
        </div>
      </div>
    `;

    updateRfqActionLinks();

    drawerBody.querySelectorAll(".js-rfq-remove").forEach((btn) => {
      btn.addEventListener("click", () =>
        removeRfqItem(btn.getAttribute("data-id"))
      );
    });

    drawerBody.querySelectorAll(".js-rfq-inc").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = btn.getAttribute("data-id");
        const found = state.rfqItems.find((i) => i.id === id);
        if (found) updateRfqItemQty(id, found.qty + 1);
      });
    });

    drawerBody.querySelectorAll(".js-rfq-dec").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = btn.getAttribute("data-id");
        const found = state.rfqItems.find((i) => i.id === id);
        if (found && found.qty > 1) updateRfqItemQty(id, found.qty - 1);
      });
    });

    drawerBody.querySelectorAll(".js-rfq-qty-input").forEach((inp) => {
      inp.addEventListener("change", () => {
        updateRfqItemQty(inp.getAttribute("data-id"), inp.value);
      });
    });

    drawerBody.querySelectorAll(".js-rfq-item-note").forEach((inp) => {
      inp.addEventListener("input", () => {
        const id = inp.getAttribute("data-id");
        const found = state.rfqItems.find((i) => i.id === id);
        if (found) {
          found.note = inp.value;
          saveRfqToStorage();
          updateRfqActionLinks();
          updateFloatingWhatsApp(state.selectedProduct);
        }
      });
    });

    const companyInp = document.getElementById("rfq-company-input");
    const staticCompanyInp = document.getElementById("rfq-customer-company");
    if (staticCompanyInp && staticCompanyInp.value !== state.rfqCompany) {
      staticCompanyInp.value = state.rfqCompany || "";
    }
    if (companyInp) {
      companyInp.addEventListener("input", () => {
        state.rfqCompany = companyInp.value;
        if (staticCompanyInp) staticCompanyInp.value = companyInp.value;
        saveRfqToStorage();
        updateRfqActionLinks();
      });
    }

    const phoneInp = document.getElementById("rfq-phone-input");
    const staticPhoneInp = document.getElementById("rfq-customer-phone");
    if (staticPhoneInp && staticPhoneInp.value !== state.rfqContactPhone) {
      staticPhoneInp.value = state.rfqContactPhone || "";
    }
    if (phoneInp) {
      phoneInp.addEventListener("input", () => {
        state.rfqContactPhone = phoneInp.value;
        if (staticPhoneInp) staticPhoneInp.value = phoneInp.value;
        saveRfqToStorage();
        updateRfqActionLinks();
      });
    }

    const notesTextarea = document.getElementById("rfq-customer-notes");
    const staticNoteInp = document.getElementById("rfq-customer-note");
    if (staticNoteInp && staticNoteInp.value !== state.rfqCustomerNote) {
      staticNoteInp.value = state.rfqCustomerNote || "";
    }
    if (notesTextarea) {
      notesTextarea.addEventListener("input", () => {
        state.rfqCustomerNote = notesTextarea.value;
        if (staticNoteInp) staticNoteInp.value = notesTextarea.value;
        saveRfqToStorage();
        updateRfqActionLinks();
        updateFloatingWhatsApp(state.selectedProduct);
      });
    }

    const copySummaryBtn = document.getElementById("rfq-copy-summary-btn");
    if (copySummaryBtn) {
      copySummaryBtn.addEventListener("click", () => {
        copyTextToClipboard(formatRfqWhatsAppMessage(), copySummaryBtn);
      });
    }

    // Ensure notice element exists in drawer footer for long mailto fallback
    const drawerFooter = document.querySelector("#rfq-drawer .rfq-drawer-footer");
    if (drawerFooter && !document.getElementById("rfq-mailto-length-notice")) {
      const notice = document.createElement("div");
      notice.id = "rfq-mailto-length-notice";
      notice.setAttribute("role", "status");
      notice.style.cssText =
        "display:none; font-size:0.76rem; line-height:1.65; padding:0.5rem 0.65rem; border-radius:6px; background:#FFFBEB; color:#92400E; border:1px solid #FDE68A;";
      drawerFooter.appendChild(notice);
    }

    updateFloatingWhatsApp(state.selectedProduct);
  }

  function toggleRfqDrawer(open) {
    const drawer = document.getElementById("rfq-drawer");
    const backdrop = document.getElementById("rfq-drawer-backdrop");
    if (!drawer || !backdrop) return;
    drawer.classList.toggle("open", open);
    backdrop.classList.toggle("open", open);
    drawer.setAttribute("aria-hidden", open ? "false" : "true");
    syncOverlayOpenState();
  }

  // Keep an already auto-filled inquiry form in step with later basket edits (never touches user-edited fields).
  function syncAutofilledInquiryForm() {
    const techCodeInput = document.getElementById("b2b-tech-code");
    if (!techCodeInput || !techCodeInput.dataset || techCodeInput.dataset.rfqAutofilled !== "1") return;
    if (state.rfqItems.length === 0) {
      ["b2b-tech-code", "b2b-quantity", "b2b-notes"].forEach((fid) => {
        const el = document.getElementById(fid);
        if (el && el.dataset.rfqAutofilled === "1" && el.dataset.userEdited !== "1") {
          el.value = "";
          delete el.dataset.rfqAutofilled;
        }
      });
      const bomBanner = document.getElementById("rfq-bom-form-banner");
      if (bomBanner) bomBanner.classList.remove("active");
      return;
    }
    applyBasketToInquiryForm({ auto: true, scroll: false });
  }

  function applyBasketToInquiryForm(options) {
    const opts = options || {};
    const auto = Boolean(opts.auto);
    const shouldScroll = Boolean(opts.scroll);

    const inquirySection = document.getElementById("inquiry");
    const reqTypeSelect = document.getElementById("b2b-request-type");
    const techCodeInput = document.getElementById("b2b-tech-code");
    const qtyInput = document.getElementById("b2b-quantity");
    const notesInput = document.getElementById("b2b-notes");
    const companyInput = document.getElementById("b2b-company-name");
    const phoneInput = document.getElementById("b2b-phone");
    const bomBanner = document.getElementById("rfq-bom-form-banner");

    if (!inquirySection || state.rfqItems.length === 0) {
      return false;
    }

    const basketCodesStr = state.rfqItems
      .map((i) => `${i.code} (×${i.qty})`)
      .join(" ، ");
    const totalQty = state.rfqItems.reduce((acc, i) => acc + (parseInt(i.qty, 10) || 1), 0);
    const basketQtyStr = `${state.rfqItems.length} ردیف کالا (مجموعاً ${totalQty} عدد)`;
    const basketNotesStr =
      `لیست اقلام انتخابی جهت پیش‌فاکتور (BOM):\n` + formatRfqForFormText();

    const canWriteField = (el) => {
      if (!el) return false;
      const cur = String(el.value || "").trim();
      if (!cur) return true;
      return el.dataset.rfqAutofilled === "1" && el.dataset.userEdited !== "1";
    };

    if (reqTypeSelect && (!auto || reqTypeSelect.dataset.userEdited !== "1")) {
      reqTypeSelect.value = "سفارش عمده / تامین لیست پروژه (B2B)";
    }

    if (techCodeInput) {
      if (canWriteField(techCodeInput)) {
        techCodeInput.value = basketCodesStr;
        techCodeInput.dataset.rfqAutofilled = "1";
      } else if (!auto) {
        // Explicit click when user already typed custom text: preserve user text, append missing codes
        const missing = state.rfqItems
          .filter((i) => !techCodeInput.value.includes(i.code))
          .map((i) => `${i.code} (×${i.qty})`);
        if (missing.length > 0) {
          techCodeInput.value = `${techCodeInput.value.trim()} ، ${missing.join(" ، ")}`;
        }
      }
    }

    if (qtyInput) {
      if (canWriteField(qtyInput)) {
        qtyInput.value = basketQtyStr;
        qtyInput.dataset.rfqAutofilled = "1";
      }
    }

    if (notesInput) {
      if (canWriteField(notesInput)) {
        notesInput.value = basketNotesStr;
        notesInput.dataset.rfqAutofilled = "1";
      } else if (!auto) {
        // Preserve user-typed notes and append basket items if not already included
        const anyMissing = state.rfqItems.some((i) => !notesInput.value.includes(i.code));
        if (anyMissing) {
          notesInput.value = `${notesInput.value.trim()}\n\n${basketNotesStr}`;
        }
      }
    }

    if (companyInput && !String(companyInput.value || "").trim() && state.rfqCompany) {
      companyInput.value = state.rfqCompany;
    }
    if (phoneInput && !String(phoneInput.value || "").trim() && state.rfqContactPhone) {
      phoneInput.value = state.rfqContactPhone;
    }

    if (bomBanner) {
      bomBanner.classList.add("active");
      bomBanner.innerHTML = `
        <div style="display:flex; align-items:center; justify-content:space-between; gap:1rem; flex-wrap:wrap;">
          <div>
            <strong style="color:var(--text-primary);">لیست استعلام چندقلمی (${state.rfqItems.length} ردیف کالا، مجموعاً ${totalQty} عدد) به فرم منتقل شد.</strong>
            <div style="font-size:0.8rem; color:var(--text-secondary);">کدهای فنی و تعداد هر ردیف در بخش شرح اقلام درج گردید.</div>
          </div>
          <button type="button" class="btn btn-outline-tech btn-xs" id="edit-bom-drawer-btn">ویرایش لیست اقلام</button>
        </div>
      `;
      const editBtn = document.getElementById("edit-bom-drawer-btn");
      if (editBtn) {
        editBtn.addEventListener("click", () => toggleRfqDrawer(true));
      }
    }

    if (shouldScroll) {
      try {
        inquirySection.scrollIntoView({ behavior: "smooth" });
      } catch (e) {}
    }
    return true;
  }

  function populateMainFormFromRfq() {
    toggleRfqDrawer(false);
    const inquirySection = document.getElementById("inquiry");

    if (!inquirySection) {
      // On subpages without #inquiry form: persist basket + transfer intent and navigate to /#inquiry
      saveRfqToStorage();
      try {
        localStorage.setItem("jpc_rfq_pending_transfer", "1");
      } catch (e) {}
      window.location.href = "/#inquiry";
      return;
    }

    try {
      localStorage.removeItem("jpc_rfq_pending_transfer");
    } catch (e) {}
    applyBasketToInquiryForm({ auto: false, scroll: true });
  }

  /**
   * Update the Floating RTL WhatsApp button & Mobile Quick-Action Bar to carry the active product code or RFQ count
   */
  function updateFloatingWhatsApp(product) {
    const waLink = document.getElementById("floating-whatsapp-btn");
    const waBadge = document.getElementById("floating-wa-code-badge");
    const waLabel = document.getElementById("floating-wa-label");
    const targetUrl = buildWhatsAppUrl(product);

    document.querySelectorAll(".js-mobile-quick-wa").forEach((el) => {
      el.href = targetUrl;
    });

    if (!waLink) return;

    waLink.href = targetUrl;
    if (product && waBadge) {
      waBadge.textContent = product.code;
      waBadge.classList.add("active");
      if (waLabel) waLabel.textContent = "استعلام واتساپ:";
    } else if (state.rfqItems.length > 0 && waBadge) {
      waBadge.textContent = `${state.rfqItems.length} قلم`;
      waBadge.classList.add("active");
      if (waLabel) waLabel.textContent = "ارسال لیست در واتساپ";
    } else if (waBadge) {
      waBadge.textContent = "";
      waBadge.classList.remove("active");
      if (waLabel) waLabel.textContent = "استعلام سریع واتساپ";
    }
  }

  /**
   * 8-Tier Technical Search Ranking & Normalization Engine
   * Priority:
   * (1) Exact normalized code
   * (2) Manufacturer article number / equivalent code
   * (3) SKU alias / partial code prefix
   * (4) Product series (4V210, DNC, DSBC, MFH, PRA, ADVU, MAL, OU-FRL, MS6, B74G)
   * (5) Technical attributes (voltage, bore, stroke, port size, configuration)
   * (6) Persian / English title
   * (7) Verified Persian synonyms & brand transliterations (فستو, نورگرن, رکسروت, فلوکنترل, شیر برقی, جک)
   * (8) Controlled multi-token / fuzzy match within verified dataset
   */
  const BRAND_TRANSLITERATION_MAP = {
    "فستو": "festo",
    "نورگرن": "norgren",
    "رکسروت": "bosch rexroth",
    "بوش": "bosch rexroth",
    "بوش رکسروت": "bosch rexroth",
    "جی پی سی": "jpc",
    "جلالی": "jpc"
  };

  function expandPersianSynonyms(normText) {
    let expanded = normText;
    Object.keys(BRAND_TRANSLITERATION_MAP).forEach((faKey) => {
      if (expanded.includes(faKey)) {
        expanded += " " + BRAND_TRANSLITERATION_MAP[faKey];
      }
    });
    return expanded;
  }

  function extractBoreStrokeFromText(text) {
    if (!text) return null;
    const s = String(text);
    // Match patterns like DSBC-32-200, DNC-63-200, SC-80x150, ADVU-40-50, MAL-25x100, PRA/182063/M/200, PRA-063-0200, CP96SDB63-200, 63×200
    let m = s.match(/(?:DSBC|DNC|ADVU|ADN|DSNU|SDA|CQ2B|CM2B|CA2B|MCQI|CP96SDB|SC|MAL)[\s\-_]*0?(\d{2,3})[\s\-_x×/]+0?(\d{2,4})/i);
    if (m) return { bore: parseInt(m[1], 10), stroke: parseInt(m[2], 10) };
    m = s.match(/PRA\/1820?(\d{2,3})\/M\/0?(\d{2,4})/i);
    if (m) return { bore: parseInt(m[1], 10), stroke: parseInt(m[2], 10) };
    m = s.match(/PRA[\-_]0?(\d{2,3})[\-_]0?(\d{2,4})/i);
    if (m) return { bore: parseInt(m[1], 10), stroke: parseInt(m[2], 10) };
    m = s.match(/RM\/80(\d{2})\/M\/0?(\d{2,4})/i);
    if (m) return { bore: parseInt(m[1], 10), stroke: parseInt(m[2], 10) };
    m = s.match(/(?:Ø|سایز\s*)(\d{2,3})\s*[x×]\s*(\d{2,4})/i);
    if (m) return { bore: parseInt(m[1], 10), stroke: parseInt(m[2], 10) };
    return null;
  }

  function getProductBoreStroke(prod) {
    if (!prod) return null;
    const ta = prod.technicalAttributes || {};
    if (ta.boreMm != null && ta.strokeMm != null) {
      return { bore: Number(ta.boreMm), stroke: Number(ta.strokeMm) };
    }
    return extractBoreStrokeFromText(prod.modelCode || prod.code || prod.sku || "");
  }

  function isSafeEquivalenceCandidate(sourceProd, targetCodeOrProd) {
    if (!sourceProd || !targetCodeOrProd) return false;
    const targetCode =
      typeof targetCodeOrProd === "string"
        ? targetCodeOrProd
        : targetCodeOrProd.code || targetCodeOrProd.sku || targetCodeOrProd.modelCode || "";
    const normTarget = normalizeCompact(targetCode);
    if (!normTarget) return false;

    // Never treat self-aliases as external equivalent codes
    const selfSet = new Set(
      [sourceProd.code, sourceProd.sku, sourceProd.modelCode, ...(sourceProd.aliases || [])]
        .filter(Boolean)
        .map((s) => normalizeCompact(s))
    );
    if (selfSet.has(normTarget)) return false;

    // Cylinder bore/stroke defensive guard
    const srcBs = getProductBoreStroke(sourceProd);
    const tgtBs =
      typeof targetCodeOrProd === "object"
        ? getProductBoreStroke(targetCodeOrProd)
        : extractBoreStrokeFromText(targetCode);
    if (srcBs && tgtBs && (srcBs.bore !== tgtBs.bore || srcBs.stroke !== tgtBs.stroke)) {
      return false;
    }

    // Port size guard if both objects expose an explicit single G-port
    if (typeof targetCodeOrProd === "object") {
      const srcPort = String((sourceProd.technicalAttributes && sourceProd.technicalAttributes.portSize) || sourceProd.portSize || "");
      const tgtPort = String((targetCodeOrProd.technicalAttributes && targetCodeOrProd.technicalAttributes.portSize) || targetCodeOrProd.portSize || "");
      const sp = srcPort.match(/\bG\s*1\/[248]|\bG\s*3\/8\b/i);
      const tp = tgtPort.match(/\bG\s*1\/[248]|\bG\s*3\/8\b/i);
      if (sp && tp && sp[0].replace(/\s+/g, "").toUpperCase() !== tp[0].replace(/\s+/g, "").toUpperCase()) {
        return false;
      }
    }

    return true;
  }

  function getSafeEquivalents(product) {
    if (!product || !Array.isArray(product.equivalentTo)) return [];
    return product.equivalentTo.filter((code) => isSafeEquivalenceCandidate(product, code));
  }

  function getSafeJpcAlternative(product) {
    if (!product || product.brand === "JPC" || !product.jpcAlternativeId) return null;
    const targetProd = findProductById(product.jpcAlternativeId);
    const checkTarget = targetProd || product.jpcAlternativeCode;
    if (!checkTarget || !isSafeEquivalenceCandidate(product, checkTarget)) {
      return null;
    }
    return {
      id: product.jpcAlternativeId,
      code: (targetProd && targetProd.code) || product.jpcAlternativeCode || "مشاهده JPC",
      product: targetProd
    };
  }

  function scoreProductMatch(item, rawQuery) {
    const normQuery = normalizeSearchText(rawQuery);
    const compactQuery = normalizeCompact(rawQuery);
    if (!normQuery) {
      return { score: 1, tier: 0, matchLabel: "", matchedCode: item.code, isExact: true };
    }

    const normCode = normalizeSearchText(item.code);
    const compactCode = normalizeCompact(item.code);
    const normSku = normalizeSearchText(item.sku || item.code);
    const compactSku = normalizeCompact(item.sku || item.code);
    const normArticle = normalizeSearchText(item.articleNumber || "");
    const compactArticle = normalizeCompact(item.articleNumber || "");
    const aliasList = item.aliases || [];
    const normAliases = aliasList.map((a) => ({
      raw: a,
      norm: normalizeSearchText(a),
      compact: normalizeCompact(a)
    }));
    const equivList = getSafeEquivalents(item);
    const normEquivs = equivList.map((e) => ({
      raw: e,
      norm: normalizeSearchText(e),
      compact: normalizeCompact(e)
    }));

    // Tier 1: Exact Normalized Code, SKU, or Self-Alias
    if (
      compactQuery.length >= 2 &&
      (compactCode === compactQuery ||
        normCode === normQuery ||
        compactSku === compactQuery ||
        normSku === normQuery ||
        normAliases.some((a) => a.compact === compactQuery || a.norm === normQuery))
    ) {
      return {
        score: 1000,
        tier: 1,
        matchLabel: "تطابق دقیق کد فنی",
        matchType: "exact",
        matchedCode: item.code,
        isExact: true
      };
    }

    // Tier 2: Exact Manufacturer Article Number / Candidate Equivalent Code
    if (
      compactArticle.length >= 3 &&
      (compactArticle === compactQuery || normArticle === normQuery)
    ) {
      return {
        score: 960,
        tier: 2,
        matchLabel: `شماره سفارش سازنده (${item.articleNumber})`,
        matchType: "exact",
        matchedCode: item.code,
        isExact: true
      };
    }

    for (let i = 0; i < normEquivs.length; i++) {
      const eq = normEquivs[i];
      if (
        compactQuery.length >= 2 &&
        (eq.compact === compactQuery || eq.norm === normQuery)
      ) {
        return {
          score: 940,
          tier: 2,
          matchLabel: `گزینه پیشنهادی بررسی فنی (${eq.raw})`,
          matchType: "xref",
          matchedCode: eq.raw,
          isExact: true
        };
      }
    }

    // Tier 3: SKU Alias / Direct Code Substring (e.g., 4V210-08 inside JPC-4V210-08-24DC)
    if (
      compactQuery.length >= 3 &&
      (compactCode.includes(compactQuery) ||
        compactSku.includes(compactQuery) ||
        normAliases.some((a) => a.compact.includes(compactQuery)) ||
        (compactArticle.length >= 4 && compactArticle.includes(compactQuery)))
    ) {
      return {
        score: 880,
        tier: 3,
        matchLabel: "تطابق کد فنی / سری",
        matchType: "exact",
        matchedCode: item.code,
        isExact: true
      };
    }

    for (let i = 0; i < normEquivs.length; i++) {
      const eq = normEquivs[i];
      if (
        compactQuery.length >= 3 &&
        (eq.compact.includes(compactQuery) || compactQuery.includes(eq.compact))
      ) {
        return {
          score: 840,
          tier: 3,
          matchLabel: `گزینه پیشنهادی بررسی فنی (${eq.raw})`,
          matchType: "xref",
          matchedCode: eq.raw,
          isExact: true
        };
      }
    }

    // Tier 4: Product Series Match (covering all 30 PIM families across JPC, Festo, Norgren & Bosch Rexroth)
    const seriesTokens = [
      "4v210", "4v220", "4v330", "3v210", "dnc", "dsbc", "sc", "mfh", "jmfh",
      "pra", "advu", "adngf", "mal", "dsnu", "ms6", "b74g", "bl72", "bl73", "bl74",
      "v60", "v61", "v63", "t40", "hf03", "qssf", "qslv", "qsl", "qsh", "qss", "qsc", "qs",
      "ac4010", "hvff", "nl2", "oufrl", "asc", "pun"
    ];
    for (let s = 0; s < seriesTokens.length; s++) {
      const ser = seriesTokens[s];
      if (compactQuery.includes(ser) && (compactCode.includes(ser) || normEquivs.some((e) => e.compact.includes(ser)))) {
        // Also check if numbers in query (bore/stroke/port) match item
        const queryNums = normQuery.match(/\d+/g) || [];
        const itemBlob = normalizeSearchText(
          [item.code, item.nameFa, item.nameEn, item.boreStrokeSpec || "", item.portSize || "", ...(item.equivalentTo || []), ...(item.supportedBores || [])].join(" ")
        );
        const numHits = queryNums.filter((n) => itemBlob.includes(n)).length;
        return {
          score: 760 + numHits * 25,
          tier: 4,
          matchLabel: "تطابق سری فنی",
          matchType: "xref",
          matchedCode: item.code,
          isExact: numHits === queryNums.length
        };
      }
    }

    // Prepare comprehensive searchable corpus for Tiers 5–8
    const attrCorpus = normalizeSearchText(
      [
        item.portSize || "",
        item.pressureRange || "",
        item.voltage || "",
        item.valveConfiguration || "",
        item.cylinderType || "",
        item.boreStrokeSpec || "",
        item.accessoryType || "",
        item.subCategory || "",
        item.family || "",
        (item.supportedBores || []).join(" ")
      ].join(" ")
    );
    const titleCorpus = normalizeSearchText(`${item.nameFa} ${item.nameEn} ${item.brand} ${item.brandDisplay || ""} ${item.brandFa} ${item.categoryTitleFa}`);
    const synonymCorpus = expandPersianSynonyms(
      normalizeSearchText([...(item.keywords || []), item.applicationsFa || "", item.brandFa || "", item.brand || ""].join(" "))
    );
    const fullCorpus = `${normCode} ${normSku} ${normArticle} ${normAliases.map((a) => a.norm).join(" ")} ${titleCorpus} ${attrCorpus} ${synonymCorpus} ${normEquivs.map((e) => e.norm).join(" ")}`;
    const fullCompact = normalizeCompact(fullCorpus);

    // Tokenize query (ignoring trivial stop words like "به", "با", "در", "از")
    const stopWords = new Set(["به", "با", "در", "از", "و", "یا", "مدل", "سری", "قطر", "کورس", "سایز", "برند"]);
    const rawTokens = expandPersianSynonyms(normQuery)
      .split(/[\s\-/,،]+/)
      .filter((t) => t.length >= 1 && !stopWords.has(t));

    // Tier 5 & 6: Direct phrase match in Title or Technical Attributes
    if (titleCorpus.includes(normQuery)) {
      return {
        score: 700,
        tier: 6,
        matchLabel: "تطابق عنوان محصول",
        matchType: "exact",
        matchedCode: item.code,
        isExact: true
      };
    }
    if (attrCorpus.includes(normQuery)) {
      return {
        score: 720,
        tier: 5,
        matchLabel: "تطابق مشخصات فنی",
        matchType: "exact",
        matchedCode: item.code,
        isExact: true
      };
    }

    // Tier 7: Verified Synonyms & Multi-token Technical Attribute Query (e.g., "شیر برقی ۲۴ ولت" or "جک پنوماتیک قطر ۶۳ کورس ۲۰۰")
    if (rawTokens.length > 0) {
      let matchedTokens = 0;
      let attrTokenHits = 0;
      let titleTokenHits = 0;

      rawTokens.forEach((tok) => {
        const cTok = normalizeCompact(tok);
        if (fullCorpus.includes(tok) || (cTok.length >= 2 && fullCompact.includes(cTok))) {
          matchedTokens++;
          if (attrCorpus.includes(tok)) attrTokenHits++;
          if (titleCorpus.includes(tok)) titleTokenHits++;
        }
      });

      const ratio = matchedTokens / rawTokens.length;
      if (ratio === 1) {
        return {
          score: 640 + attrTokenHits * 18 + titleTokenHits * 15,
          tier: attrTokenHits > 0 ? 5 : 7,
          matchLabel: attrTokenHits > 0 ? "تطابق مشخصات و ویژگی‌ها" : "تطابق کلیدواژه فنی",
          matchType: "exact",
          matchedCode: item.code,
          isExact: true
        };
      }

      // Tier 8: Controlled Approximate / Partial Token Match (at least 60% of tokens or compact match)
      if (
        (rawTokens.length >= 2 && ratio >= 0.6 && matchedTokens >= 2) ||
        (compactQuery.length >= 3 && fullCompact.includes(compactQuery))
      ) {
        return {
          score: Math.round(420 * ratio) + attrTokenHits * 10,
          tier: 8,
          matchLabel: "تطابق تقریبی مشخصات",
          matchType: "approx",
          matchedCode: item.code,
          isExact: false
        };
      }
    }

    return { score: 0, tier: 99, matchLabel: "", matchedCode: item.code, isExact: false };
  }

  function getRankedProducts(queryOverride, ignoreCategoryBrandFilters) {
    const products = getProductsList();
    const activeQuery =
      typeof queryOverride === "string" ? queryOverride : state.searchQuery;
    const hasQuery = normalizeSearchText(activeQuery).length > 0;

    const results = [];
    for (let i = 0; i < products.length; i++) {
      const item = products[i];
      if (!ignoreCategoryBrandFilters) {
        const matchCategory =
          state.category === "all" || item.category === state.category;
        const matchBrand =
          state.brand === "all" ||
          item.brand.toLowerCase() === state.brand.toLowerCase() ||
          (item.brandDisplay && item.brandDisplay.toLowerCase().includes(state.brand.toLowerCase()));
        if (!matchCategory || !matchBrand) continue;
      }

      if (!hasQuery) {
        results.push({ item, match: { score: 1, tier: 0, matchLabel: "", matchedCode: item.code, isExact: true } });
        continue;
      }

      const match = scoreProductMatch(item, activeQuery);
      if (match.score > 0) {
        results.push({ item, match });
      }
    }

    if (hasQuery) {
      results.sort((a, b) => {
        if (b.match.score !== a.match.score) return b.match.score - a.match.score;
        // Tie-breaker: prioritize JPC proprietary brand, then published flagship SKUs
        if (a.item.brand === "JPC" && b.item.brand !== "JPC") return -1;
        if (b.item.brand === "JPC" && a.item.brand !== "JPC") return 1;
        if (a.item.publicationStatus === "published" && b.item.publicationStatus !== "published") return -1;
        if (b.item.publicationStatus === "published" && a.item.publicationStatus !== "published") return 1;
        return 0;
      });
    }

    return results;
  }

  /**
   * Filter products using Smart Persian/English Normalizer & Cross-Reference matching
   */
  function getFilteredProducts() {
    return getRankedProducts().map((r) => r.item);
  }

  /**
   * Render Product Cards Grid with JPC Cross-Reference Badges, Copy Code, and Add to RFQ
   */
  function renderCatalog() {
    const grid = document.getElementById("catalog-products-grid");
    const counter = document.getElementById("catalog-result-counter");
    if (!grid) return;

    const filtered = getFilteredProducts();
    const total = getProductsList().length;
    const limit = state.visibleLimit || 24;
    const visibleItems = filtered.slice(0, limit);

    if (counter) {
      if (filtered.length > visibleItems.length) {
        counter.innerHTML = `نمایش <strong>${visibleItems.length}</strong> از <strong>${filtered.length}</strong> مدل منطبق (بانک کاتالوگ: <strong>${total}</strong> کد فنی)`;
      } else {
        counter.innerHTML = `نمایش <strong>${filtered.length}</strong> مدل از <strong>${total}</strong> تجهیز کاتالوگ`;
      }
    }

    if (filtered.length === 0) {
      grid.innerHTML = `
        <div class="catalog-empty-state">
          <div style="font-size: 1.1rem; font-weight: 800; color: var(--text-primary);">
            مدلی با فیلتر یا کد فنی جستجو شده در لیست نمونه یافت نشد
          </div>
          <p style="font-size: 0.9rem; color: var(--text-secondary); max-width: 540px;">
            شما می‌توانید کد فنی دقیق قطعه مورد نظر خود را مستقیماً در فرم استعلام قیمت ثبت نمایید تا کارشناسان جلالی پنوماتیک موجودی یا معادل ابعادی برند <strong>JPC</strong> آن را بررسی کنند.
          </p>
          <div style="display: flex; gap: 0.75rem; flex-wrap: wrap; justify-content: center;">
            <button type="button" class="btn btn-outline-tech btn-sm" id="reset-catalog-filters-btn">
              نمایش همه محصولات کاتالوگ
            </button>
            <button type="button" class="btn btn-amber btn-sm" id="empty-state-inquiry-btn">
              استعلام مستقیم این کد فنی
            </button>
          </div>
        </div>
      `;

      const resetBtn = document.getElementById("reset-catalog-filters-btn");
      if (resetBtn) {
        resetBtn.addEventListener("click", resetFilters);
      }
      const emptyInquiryBtn = document.getElementById("empty-state-inquiry-btn");
      if (emptyInquiryBtn) {
        emptyInquiryBtn.addEventListener("click", () => {
          openQuickQuoteModal({
            code: state.searchQuery.trim() || "CUSTOM-CODE",
            nameFa: `استعلام کد فنی: ${state.searchQuery.trim() || "تجهیز پنوماتیک"}`,
            brand: state.brand === "all" ? "تأمین چندبرنده / JPC" : state.brand
          });
        });
      }
      return;
    }

    const cardsHtml = visibleItems
      .map((product) => {
        const isJpc = product.brand === "JPC";
        const inRfq = isProductInRfq(product.id);
        const badgeClass = isJpc ? "badge-jpc" : "badge-euro";
        const statusClass =
          product.availabilityStatus === "available"
            ? "status-available"
            : "status-inquiry";

        const thirdSpecLabel =
          product.category === "valves"
            ? "ولتاژ بوبین / آرایش"
            : product.category === "cylinders"
            ? "مشخصات کورس و سیلندر"
            : "مشخصات فنی / دبی";

        const thirdSpecValue =
          product.category === "valves"
            ? `${product.voltage || "مطابق دیتاشیت"} | ${product.valveConfiguration || ""}`
            : product.category === "cylinders"
            ? product.boreStrokeSpec || product.cylinderType || "مطابق دیتاشیت"
            : product.accessoryType || product.flowRate || "نامشخص / از دیتاشیت سازنده";

        // JPC Candidate Cross-Reference Banner (guarded for bore/stroke & port compatibility)
        let crossRefHtml = "";
        const safeJpcAlt = getSafeJpcAlternative(product);
        const safeEquivs = getSafeEquivalents(product);
        if (!isJpc && safeJpcAlt) {
          crossRefHtml = `
            <div class="jpc-equivalent-banner">
              <span class="jpc-equivalent-text">
                گزینه پیشنهادی برای بررسی فنی در برند JPC
              </span>
              <button
                type="button"
                class="jpc-equivalent-switch-btn js-switch-to-jpc"
                data-target-id="${escapeHtmlStr(safeJpcAlt.id)}"
                title="مشاهده گزینه پیشنهادی برای بررسی فنی در برند JPC"
              >
                ${escapeHtmlStr(safeJpcAlt.code)} ←
              </button>
            </div>
          `;
        } else if (isJpc && safeEquivs.length > 0) {
          const sampleEquiv = safeEquivs.slice(0, 3).join(" · ");
          crossRefHtml = `
            <div class="equivalent-codes-strip">
              <span>گزینه‌های پیشنهادی برای بررسی فنی:</span>
              <span class="mono" style="font-weight:700; color:var(--steel-accent);">${escapeHtmlStr(sampleEquiv)}</span>
            </div>
          `;
        }

        return `
          <article class="product-card ${isJpc ? "is-jpc-brand" : ""}" id="card-${escapeHtmlStr(product.id)}" data-product-id="${escapeHtmlStr(product.id)}">
            <div>
              <div class="product-card-top">
                <span class="brand-badge ${badgeClass}">${escapeHtmlStr(product.brandFa)}</span>
                <span class="status-badge ${statusClass}">${escapeHtmlStr(product.availabilityFa)}</span>
              </div>

              <div class="product-schematic-box">
                <div class="schematic-svg-wrap">
                  ${getSchematicSvg(product.schematicType)}
                </div>
                <div class="schematic-meta">
                  <div class="product-code-row">
                    <button
                      type="button"
                      class="copy-code-btn js-copy-btn"
                      data-copy="${escapeHtmlStr(product.code)}"
                      title="کپی کد فنی"
                    >
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
                        <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
                      </svg>
                      <span>کپی</span>
                    </button>
                    <span class="product-code-pill" dir="ltr">${escapeHtmlStr(product.code)}</span>
                  </div>
                  <span class="product-cat-label">${escapeHtmlStr(product.categoryTitleFa)}</span>
                </div>
              </div>

              <div class="product-card-body">
                <h3 class="product-title-fa">${
                  product.publicationStatus === "published"
                    ? `<a href="/product/${escapeHtmlStr(
                        (product.seo && product.seo.urlSlug
                          ? product.seo.urlSlug.replace(/^\/+|\/+$/g, "").replace(/^product\//, "")
                          : product.id)
                      )}/" style="color:inherit; text-decoration:none;">${escapeHtmlStr(product.nameFa)}</a>`
                    : escapeHtmlStr(product.nameFa)
                }</h3>

                ${crossRefHtml}

                <div class="product-specs-table">
                  <div class="spec-cell">
                    <span class="spec-key">سایز پورت (Port)</span>
                    <span class="spec-val mono" dir="ltr">${escapeHtmlStr(product.portSize)}</span>
                  </div>
                  <div class="spec-cell">
                    <span class="spec-key">فشار کاری (Pressure)</span>
                    <span class="spec-val mono" dir="ltr">${escapeHtmlStr(product.pressureRange)}</span>
                  </div>
                  <div class="spec-cell spec-cell-wide">
                    <span class="spec-key">${thirdSpecLabel}</span>
                    <span class="spec-val">${escapeHtmlStr(thirdSpecValue)}</span>
                  </div>
                </div>
              </div>
            </div>

            <div class="product-card-footer">
              <div class="product-card-actions">
                <button
                  type="button"
                  class="btn btn-amber btn-sm js-quote-trigger"
                  data-id="${escapeHtmlStr(product.id)}"
                >
                  درخواست استعلام قیمت
                </button>
                <button
                  type="button"
                  class="btn btn-rfq-add btn-sm js-add-rfq-btn ${inRfq ? "in-list" : ""}"
                  data-id="${escapeHtmlStr(product.id)}"
                >
                  ${inRfq ? "✓ در لیست استعلام (+۱)" : "+ افزودن به لیست استعلام"}
                </button>
              </div>
              <div class="product-sub-links">
                <button
                  type="button"
                  class="product-pdf-link js-spec-trigger"
                  data-id="${escapeHtmlStr(product.id)}"
                >
                  مشاهده مشخصات فنی و کدهای معادل ←
                </button>
                <a
                  href="${escapeHtmlStr(product.datasheetUrl)}"
                  download
                  class="product-pdf-link"
                >
                  دانلود PDF
                </a>
              </div>
            </div>
          </article>
        `;
      })
      .join("");

    const remainingCount = filtered.length - visibleItems.length;
    const loadMoreHtml =
      remainingCount > 0
        ? `
          <div style="grid-column: 1 / -1; display: flex; flex-direction: column; align-items: center; gap: 0.65rem; padding: 1.35rem; background: var(--surface-card); border: 1px dashed var(--border-subtle); border-radius: 12px; text-align: center;">
            <div style="font-size: 0.88rem; color: var(--text-secondary);">
              در حال نمایش <strong>${visibleItems.length}</strong> مدل از <strong>${filtered.length}</strong> کد فنی منطبق در بانک ۵۰۰ قطعه‌ای JPC
            </div>
            <div style="display: flex; gap: 0.75rem; flex-wrap: wrap; justify-content: center;">
              <button type="button" class="btn btn-outline-tech btn-sm" id="catalog-load-more-btn">
                نمایش ${Math.min(48, remainingCount)} مدل بعدی (+${remainingCount} مدل باقی‌مانده)
              </button>
              <button type="button" class="btn btn-amber btn-sm" id="catalog-load-all-btn">
                نمایش تمام ${filtered.length} مدل این فیلتر
              </button>
            </div>
          </div>
        `
        : "";

    grid.innerHTML = cardsHtml + loadMoreHtml;

    const loadMoreBtn = document.getElementById("catalog-load-more-btn");
    if (loadMoreBtn) {
      loadMoreBtn.addEventListener("click", () => {
        state.visibleLimit = (state.visibleLimit || 24) + 48;
        renderCatalog();
      });
    }

    const loadAllBtn = document.getElementById("catalog-load-all-btn");
    if (loadAllBtn) {
      loadAllBtn.addEventListener("click", () => {
        state.visibleLimit = filtered.length;
        renderCatalog();
      });
    }

    // Attach listeners to newly rendered buttons
    grid.querySelectorAll(".js-quote-trigger").forEach((btn) => {
      btn.addEventListener("click", () => {
        const prod = findProductById(btn.getAttribute("data-id"));
        if (prod) openQuickQuoteModal(prod);
      });
    });

    grid.querySelectorAll(".js-add-rfq-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const prod = findProductById(btn.getAttribute("data-id"));
        if (prod) addToRfqList(prod);
      });
    });

    grid.querySelectorAll(".js-spec-trigger").forEach((btn) => {
      btn.addEventListener("click", () => {
        const prod = findProductById(btn.getAttribute("data-id"));
        if (prod) openTechDetailModal(prod);
      });
    });

    grid.querySelectorAll(".js-copy-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        copyTextToClipboard(btn.getAttribute("data-copy"), btn);
      });
    });

    grid.querySelectorAll(".js-switch-to-jpc").forEach((btn) => {
      btn.addEventListener("click", () => {
        const targetId = btn.getAttribute("data-target-id");
        switchToJpcEquivalent(targetId);
      });
    });
  }

  /**
   * Switch to / Highlight JPC Equivalent Product
   */
  function switchToJpcEquivalent(targetId) {
    const targetProduct = findProductById(targetId);
    if (!targetProduct) return;

    // Ensure filters allow showing the JPC product
    if (state.brand !== "all" && state.brand !== "JPC") {
      state.brand = "all";
    }
    if (
      state.category !== "all" &&
      state.category !== targetProduct.category
    ) {
      state.category = "all";
    }
    state.searchQuery = "";
    const searchInput = document.getElementById("catalog-search-input");
    if (searchInput) searchInput.value = "";

    syncFilterPillsUI();
    renderCatalog();

    const cardEl = document.getElementById(`card-${targetId}`);
    if (cardEl) {
      cardEl.scrollIntoView({ behavior: "smooth", block: "center" });
      cardEl.classList.add("highlight-pulse");
      setTimeout(() => cardEl.classList.remove("highlight-pulse"), 2600);
    } else {
      openTechDetailModal(targetProduct);
    }
  }

  function findProductById(id) {
    return getProductsList().find((p) => p.id === id) || null;
  }

  /**
   * Static pages (/guides/, /compare/) do NOT load the 4.4 MB products-data.js bundle. Their RFQ triggers
   * carry data-code / data-name-fa / data-brand attributes so a minimal line item can be built from the DOM.
   */
  function resolveProductFromTrigger(btn) {
    const id = btn.getAttribute("data-id");
    const found = findProductById(id);
    if (found) return found;
    const code = btn.getAttribute("data-code");
    if (!id || !code) return null;
    return {
      id,
      code,
      sku: code,
      nameFa: btn.getAttribute("data-name-fa") || code,
      brand: btn.getAttribute("data-brand") || "JPC",
      brandFa: btn.getAttribute("data-brand-fa") || btn.getAttribute("data-brand") || "JPC",
      category: btn.getAttribute("data-category") || "all",
      portSize: ""
    };
  }

  /**
   * Category-aware (or neutral) placeholder for the quick-quote modal notes field.
   */
  function getModalQtyPlaceholder(product) {
    const neutral = "تعداد، شرایط کاری، فشار یا درخواست معادل JPC";
    if (!product || !product.category) return neutral;
    if (product.category === "valves") {
      return "تعداد، ولتاژ بوبین (مثلاً 24V DC)، سایز پورت یا درخواست معادل JPC";
    }
    if (product.category === "cylinders") {
      return "تعداد، قطر پیستون، کورس، نوع پایه یا درخواست معادل JPC";
    }
    const hint = `${product.categoryId || ""} ${product.subCategoryId || ""}`.toLowerCase();
    if (/fitting|tubing|connector/.test(hint)) {
      return "تعداد، نوع و سایز رزوه، قطر خارجی شیلنگ یا درخواست معادل JPC";
    }
    return neutral;
  }

  function resetFilters() {
    state.category = initialCategory;
    state.brand = "all";
    state.searchQuery = "";

    const searchInput = document.getElementById("catalog-search-input");
    const clearBtn = document.getElementById("search-clear-btn");
    if (searchInput) searchInput.value = "";
    if (clearBtn) clearBtn.classList.remove("visible");

    syncFilterPillsUI();
    renderCatalog();
  }

  function syncFilterPillsUI() {
    document.querySelectorAll("[data-category-filter]").forEach((pill) => {
      const val = pill.getAttribute("data-category-filter");
      pill.classList.toggle("active", val === state.category);
    });

    document.querySelectorAll("[data-brand-filter]").forEach((pill) => {
      const val = pill.getAttribute("data-brand-filter");
      pill.classList.toggle("active", val === state.brand);
    });

    document.querySelectorAll(".js-featured-tab").forEach((tab) => {
      const tCat = tab.getAttribute("data-tab-cat") || "all";
      const tBrand = tab.getAttribute("data-tab-brand") || "all";
      const isMatch = tCat === state.category && tBrand === state.brand;
      tab.classList.toggle("active", isMatch);
      tab.setAttribute("aria-selected", isMatch ? "true" : "false");
    });
  }

  /**
   * Interactive Pneumatic Cylinder Force Calculator
   * Theoretical Force:
   *   F_ext_theo (N) = (pi * D^2 / 4) * P(bar) * 0.1
   *   F_ret_theo (N) = (pi * (D^2 - d^2) / 4) * P(bar) * 0.1
   * Actual / Practical Force (accounting for seal friction & line efficiency eta = 0.80):
   *   F_actual = 0.80 * F_theo
   * 1 kgf = 9.80665 N
   */
  function initCylinderCalculator() {
    const boreInput = document.getElementById("calc-bore-input");
    const rodInput = document.getElementById("calc-rod-input");
    const pressureInput = document.getElementById("calc-pressure-input");
    const pressureSlider = document.getElementById("calc-pressure-slider");
    const validationMsg = document.getElementById("calc-validation-msg");
    const presetButtons = document.querySelectorAll("[data-bore-preset]");

    if (!boreInput || !rodInput || !pressureInput) return;

    function updateCalculation() {
      const warnings = [];
      let rawD = parseFloat(boreInput.value);
      if (isNaN(rawD) || rawD < 6) {
        warnings.push("قطر پیستون در محدوده استاندارد (۶ تا ۳۲۰ میلی‌متر) تنظیم شد.");
        rawD = 63;
      } else if (rawD > 320) {
        warnings.push("حداکثر قطر محاسباتی استاندارد ۳۲۰ میلی‌متر در نظر گرفته شد.");
        rawD = 320;
      }
      const D = rawD;

      let d = Math.max(2, parseFloat(rodInput.value) || 20);
      if (d >= D * 0.85) {
        d = STANDARD_ROD_MAP[D] || Math.max(4, Math.round(D * 0.32));
        rodInput.value = String(d);
        warnings.push(`قطر شفت نمی‌تواند بزرگ‌تر یا مساوی قطر پیستون باشد؛ مقدار استاندارد Ø${d}mm لحاظ شد.`);
      }

      let rawP = parseFloat(pressureInput.value);
      if (isNaN(rawP) || rawP < 0.5) {
        rawP = 6;
      } else if (rawP > 16) {
        rawP = 16;
        warnings.push("حداکثر فشار ایمن مدار پنوماتیک ۱۶ بار لحاظ گردید.");
      }
      const P = rawP;

      if (validationMsg) {
        if (warnings.length > 0) {
          validationMsg.textContent = warnings.join(" ");
          validationMsg.style.display = "block";
        } else {
          validationMsg.textContent = "";
          validationMsg.style.display = "none";
        }
      }

      state.calc.bore = D;
      state.calc.rod = d;
      state.calc.pressure = P;

      // Highlight matching bore preset button
      presetButtons.forEach((btn) => {
        const bVal = parseFloat(btn.getAttribute("data-bore-preset"));
        btn.classList.toggle("active", bVal === D);
      });

      const areaExtMm2 = (Math.PI * D * D) / 4;
      const areaRetMm2 = (Math.PI * (D * D - d * d)) / 4;

      // Theoretical Force in Newtons (1 bar = 0.1 N/mm^2)
      const forceExtN = areaExtMm2 * P * 0.1;
      const forceRetN = areaRetMm2 * P * 0.1;

      const forceExtKgf = forceExtN / 9.80665;
      const forceRetKgf = forceRetN / 9.80665;

      // Actual Reliable Design Force (80% efficiency accounting for friction & pressure drop)
      const actualEfficiency = 0.8;
      const actualExtN = forceExtN * actualEfficiency;
      const actualRetN = forceRetN * actualEfficiency;
      const actualExtKgf = forceExtKgf * actualEfficiency;
      const actualRetKgf = forceRetKgf * actualEfficiency;

      const extNEl = document.getElementById("calc-ext-n");
      const extKgfEl = document.getElementById("calc-ext-kgf");
      const extActualEl = document.getElementById("calc-ext-actual");
      const retNEl = document.getElementById("calc-ret-n");
      const retKgfEl = document.getElementById("calc-ret-kgf");
      const retActualEl = document.getElementById("calc-ret-actual");
      const summarySpecEl = document.getElementById("calc-formula-summary");

      if (extNEl) extNEl.textContent = `${Math.round(forceExtN).toLocaleString("en-US")} N`;
      if (extKgfEl) extKgfEl.textContent = `≈ ${forceExtKgf.toFixed(1)} kgf (تئوری)`;
      if (extActualEl) {
        extActualEl.textContent = `${Math.round(actualExtN).toLocaleString("en-US")} N (≈ ${actualExtKgf.toFixed(1)} kgf)`;
      }
      if (retNEl) retNEl.textContent = `${Math.round(forceRetN).toLocaleString("en-US")} N`;
      if (retKgfEl) retKgfEl.textContent = `≈ ${forceRetKgf.toFixed(1)} kgf (تئوری)`;
      if (retActualEl) {
        retActualEl.textContent = `${Math.round(actualRetN).toLocaleString("en-US")} N (≈ ${actualRetKgf.toFixed(1)} kgf)`;
      }
      if (summarySpecEl) {
        summarySpecEl.textContent = `Ø${D}mm Bore | Ø${d}mm Rod | ${P} bar`;
      }

      renderRecommendedCylinders(D, P);
    }

    function renderRecommendedCylinders(boreMm, pressureBar) {
      const container = document.getElementById("calc-recommended-cylinders");
      if (!container) return;

      const allCylinders = getProductsList().filter(
        (p) => p.category === "cylinders"
      );

      // Match cylinders whose supportedBores includes boreMm, or closest match
      let matched = allCylinders.filter(
        (p) => Array.isArray(p.supportedBores) && p.supportedBores.includes(boreMm)
      );
      if (matched.length === 0) {
        matched = allCylinders.slice(0, 3);
      }

      container.innerHTML = matched
        .slice(0, 3)
        .map(
          (cyl) => `
          <div class="calc-rec-card">
            <div>
              <div style="display:flex; align-items:center; justify-content:space-between; gap:0.5rem; margin-bottom:0.45rem;">
                <span class="brand-badge ${cyl.brand === "JPC" ? "badge-jpc" : "badge-euro"}" style="font-size:0.7rem;">
                  ${escapeHtmlStr(cyl.brandFa)}
                </span>
                <span class="mono" style="font-size:0.76rem; font-weight:700; color:var(--steel-accent);">
                  Ø${boreMm}mm
                </span>
              </div>
              <div style="font-size:0.88rem; font-weight:800; color:var(--text-primary); margin-bottom:0.25rem;">
                ${escapeHtmlStr(cyl.nameFa)}
              </div>
              <div class="mono" style="font-size:0.74rem; color:var(--text-muted);">
                ${escapeHtmlStr(cyl.code)}
              </div>
            </div>
            <div style="display:flex; gap:0.45rem; flex-wrap:wrap;">
              <button
                type="button"
                class="btn btn-rfq-add btn-xs js-calc-add-rfq"
                data-id="${escapeHtmlStr(cyl.id)}"
                data-bore="${boreMm}"
                data-pressure="${pressureBar}"
              >
                + افزودن به لیست استعلام (Ø${boreMm}mm)
              </button>
              <button
                type="button"
                class="btn btn-outline-tech btn-xs js-calc-quote"
                data-id="${escapeHtmlStr(cyl.id)}"
              >
                استعلام فوری
              </button>
            </div>
          </div>
        `
        )
        .join("");

      container.querySelectorAll(".js-calc-add-rfq").forEach((btn) => {
        btn.addEventListener("click", () => {
          const prod = findProductById(btn.getAttribute("data-id"));
          const b = btn.getAttribute("data-bore");
          const pr = btn.getAttribute("data-pressure");
          if (prod) {
            addToRfqList(prod, `قطر پیستون Ø${b}mm | فشار کاری ${pr} bar`);
          }
        });
      });

      container.querySelectorAll(".js-calc-quote").forEach((btn) => {
        btn.addEventListener("click", () => {
          const prod = findProductById(btn.getAttribute("data-id"));
          if (prod) openQuickQuoteModal(prod);
        });
      });
    }

    presetButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        const bVal = parseInt(btn.getAttribute("data-bore-preset"), 10);
        boreInput.value = String(bVal);
        if (STANDARD_ROD_MAP[bVal]) {
          rodInput.value = String(STANDARD_ROD_MAP[bVal]);
        }
        updateCalculation();
      });
    });

    boreInput.addEventListener("input", () => {
      const bVal = parseInt(boreInput.value, 10);
      if (STANDARD_ROD_MAP[bVal]) {
        rodInput.value = String(STANDARD_ROD_MAP[bVal]);
      }
      updateCalculation();
    });

    rodInput.addEventListener("input", updateCalculation);

    pressureSlider.addEventListener("input", () => {
      pressureInput.value = pressureSlider.value;
      updateCalculation();
    });

    pressureInput.addEventListener("input", () => {
      pressureSlider.value = pressureInput.value;
      updateCalculation();
    });

    updateCalculation();
  }

  /**
   * Open Quick Quote Modal & pre-fill both Modal Form and Main B2B Inquiry Form
   */
  function openQuickQuoteModal(product) {
    state.selectedProduct = product;
    updateFloatingWhatsApp(product);
    trackJpcEvent("rfq_started", {
      sku: (product && (product.sku || product.code)) || "GENERAL",
      brand: (product && product.brand) || "JPC",
      category: (product && product.category) || "all",
      itemCount: state.rfqItems.length
    });

    const mainCodeInput = document.getElementById("b2b-tech-code");
    const mainBrandSelect = document.getElementById("b2b-brand-select");
    const mainNotesInput = document.getElementById("b2b-notes");

    if (mainCodeInput && product.code) {
      mainCodeInput.value = `${product.code} — ${product.nameFa}`;
    }
    if (mainBrandSelect && product.brand) {
      const options = Array.from(mainBrandSelect.options).map((o) => o.value);
      if (options.includes(product.brand)) {
        mainBrandSelect.value = product.brand;
      }
    }
    if (mainNotesInput && !mainNotesInput.value) {
      mainNotesInput.value = `درخواست استعلام قیمت و زمان تحویل برای مدل ${product.code} (${product.nameFa})`;
    }

    const modal = document.getElementById("quick-quote-modal");
    const prodTitleEl = document.getElementById("modal-prefill-name");
    const prodCodeEl = document.getElementById("modal-prefill-code");
    const modalCodeInput = document.getElementById("modal-tech-code-input");
    const modalWaDirectBtn = document.getElementById("modal-wa-direct-btn");
    const modalFeedback = document.getElementById("modal-form-feedback");

    if (prodTitleEl) prodTitleEl.textContent = product.nameFa;
    if (prodCodeEl) prodCodeEl.textContent = product.code;
    if (modalCodeInput) {
      modalCodeInput.value = `${product.code} | ${product.nameFa}`;
    }
    const modalQtyInput = document.getElementById("modal-qty");
    if (modalQtyInput) {
      modalQtyInput.placeholder = getModalQtyPlaceholder(product);
    }
    if (modalWaDirectBtn) {
      modalWaDirectBtn.href = buildWhatsAppUrl(product);
    }
    if (modalFeedback) {
      modalFeedback.className = "form-feedback";
      modalFeedback.textContent = "";
    }

    if (modal) {
      modal.classList.add("open");
      modal.setAttribute("aria-hidden", "false");
      syncOverlayOpenState();
    }
  }

  /**
   * Open Technical Specification Detail Modal (with Add to RFQ + Cross-Reference + Sticky Mobile Footer)
   */
  function openTechDetailModal(product) {
    state.selectedProduct = product;
    updateFloatingWhatsApp(product);
    trackJpcEvent("product_opened", {
      sku: (product && (product.sku || product.code)) || "",
      brand: (product && product.brand) || "",
      category: (product && product.category) || "",
      family: (product && product.family) || ""
    });

    const modal = document.getElementById("tech-detail-modal");
    const body =
      document.getElementById("tech-detail-modal-body") ||
      document.getElementById("tech-modal-body");
    const footer = document.getElementById("tech-detail-modal-footer");
    const title =
      document.getElementById("tech-detail-modal-title") ||
      document.getElementById("tech-modal-title");
    const codeHeader = document.getElementById("tech-modal-code");
    if (!modal || !body) return;

    if (title) {
      title.textContent = String(product.nameFa || "");
    }
    if (codeHeader) {
      codeHeader.textContent = String(product.code || "");
    }

    const highlightsHtml = (product.highlightsFa || [])
      .map((h) => `<li>${escapeHtmlStr(h)}</li>`)
      .join("");

    const safeEquivs = getSafeEquivalents(product);
    const equivHtml =
      safeEquivs.length > 0
        ? `
      <div style="background: var(--bg-tertiary); border: 1px solid var(--border-strong); padding: 0.75rem 1rem; border-radius: var(--radius-sm); margin-bottom: 1.15rem; font-size: 0.82rem;">
        <div style="font-weight: 800; color: var(--text-primary); margin-bottom: 0.3rem;">
          گزینه‌های پیشنهادی برای بررسی فنی (نیازمند تطبیق با دیتاشیت سازنده):
        </div>
        <div class="mono" style="color: var(--steel-accent); font-weight: 700;">
          ${escapeHtmlStr(safeEquivs.join(" , "))}
        </div>
      </div>`
        : "";

    const safeJpcAlt = getSafeJpcAlternative(product);
    const jpcSwitchBanner = safeJpcAlt
      ? `
      <div class="jpc-equivalent-banner" style="margin-bottom: 1.15rem; padding: 0.75rem 1rem;">
        <span class="jpc-equivalent-text">
          گزینه پیشنهادی برای بررسی فنی در برند JPC (${escapeHtmlStr(safeJpcAlt.code)})
        </span>
        <button type="button" class="jpc-equivalent-switch-btn" id="modal-switch-jpc-btn">
          مشاهده گزینه پیشنهادی JPC ←
        </button>
      </div>`
      : "";

    const flowDisplay = product.flowRate
      ? escapeHtmlStr(product.flowRate)
      : "نامشخص / از دیتاشیت سازنده";
    const tempDisplay = product.operatingTemp
      ? escapeHtmlStr(product.operatingTemp)
      : "مطابق دیتاشیت سازنده";
    const matDisplay = product.bodyMaterial
      ? escapeHtmlStr(product.bodyMaterial)
      : "مطابق دیتاشیت سازنده";

    const actionsMarkup = `
      <div style="display: flex; align-items: center; justify-content: space-between; gap: 0.65rem; flex-wrap: wrap; width: 100%;">
        <div style="display:flex; gap:0.55rem; flex-wrap:wrap; flex: 1;">
          <button type="button" class="btn btn-amber btn-sm" id="spec-modal-to-quote-btn" style="flex: 1;">
            درخواست استعلام قیمت
          </button>
          <button type="button" class="btn btn-rfq-add btn-sm" id="spec-modal-add-rfq-btn" style="flex: 1;">
            + افزودن به لیست استعلام
          </button>
        </div>
        <a href="${escapeHtmlStr(product.datasheetUrl)}" download class="btn btn-outline-tech btn-sm">
          دانلود کاتالوگ PDF
        </a>
      </div>
    `;

    body.innerHTML = `
      <div class="prefilled-product-banner">
        <div>
          <div style="font-size: 0.76rem; color: var(--text-muted);">کد فنی مدل (Technical Code)</div>
          <div style="display:flex; align-items:center; gap:0.5rem; margin-top:0.15rem;">
            <span class="mono" style="font-size: 1.02rem; font-weight: 800; color: var(--steel-accent);">${escapeHtmlStr(product.code)}</span>
            <button type="button" class="copy-code-btn" id="modal-copy-code-btn" data-copy="${escapeHtmlStr(product.code)}">
              کپی کد
            </button>
          </div>
        </div>
        <span class="brand-badge ${product.brand === "JPC" ? "badge-jpc" : "badge-euro"}">${escapeHtmlStr(product.brandFa)}</span>
      </div>

      ${jpcSwitchBanner}

      <div class="product-specs-table" style="margin-bottom: 1.15rem;">
        <div class="spec-cell">
          <span class="spec-key">دسته تجهیز</span>
          <span class="spec-val">${escapeHtmlStr(product.categoryTitleFa)}</span>
        </div>
        <div class="spec-cell">
          <span class="spec-key">سایز پورت</span>
          <span class="spec-val mono">${escapeHtmlStr(product.portSize)}</span>
        </div>
        <div class="spec-cell">
          <span class="spec-key">محدوده فشار کاری</span>
          <span class="spec-val mono">${escapeHtmlStr(product.pressureRange)}</span>
        </div>
        <div class="spec-cell">
          <span class="spec-key">دمای کاری</span>
          <span class="spec-val mono">${tempDisplay}</span>
        </div>
        <div class="spec-cell spec-cell-wide">
          <span class="spec-key">جنس بدنه و ساختار آب‌بندی</span>
          <span class="spec-val">${matDisplay}</span>
        </div>
        <div class="spec-cell spec-cell-wide">
          <span class="spec-key">دبی اسمی (Flow Rate)</span>
          <span class="spec-val">${flowDisplay}</span>
        </div>
      </div>

      ${equivHtml}

      <div style="margin-bottom: 1.15rem;">
        <h4 style="font-size: 0.88rem; font-weight: 800; margin-bottom: 0.45rem;">ویژگی‌های فنی و مهندسی:</h4>
        <ul class="pillar-feature-list" style="padding-top: 0.45rem;">
          ${highlightsHtml}
        </ul>
      </div>

      <div style="background: var(--bg-primary); border: 1px solid var(--border-tech); padding: 0.8rem 1rem; border-radius: var(--radius-sm); margin-bottom: 0.5rem; font-size: 0.83rem;">
        <strong>کاربردهای صنعتی:</strong> ${escapeHtmlStr(product.applicationsFa)}
      </div>

      ${footer ? "" : `<div style="margin-top: 1rem;">${actionsMarkup}</div>`}
    `;

    if (footer) {
      footer.innerHTML = actionsMarkup;
    }

    const copyBtn = document.getElementById("modal-copy-code-btn");
    if (copyBtn) {
      copyBtn.addEventListener("click", () =>
        copyTextToClipboard(product.code, copyBtn)
      );
    }

    const switchJpcBtn = document.getElementById("modal-switch-jpc-btn");
    if (switchJpcBtn && safeJpcAlt && safeJpcAlt.product) {
      switchJpcBtn.addEventListener("click", () => {
        openTechDetailModal(safeJpcAlt.product);
      });
    }

    const toQuoteBtn = document.getElementById("spec-modal-to-quote-btn");
    if (toQuoteBtn) {
      toQuoteBtn.addEventListener("click", () => {
        closeAllModals();
        openQuickQuoteModal(product);
      });
    }

    const addRfqBtn = document.getElementById("spec-modal-add-rfq-btn");
    if (addRfqBtn) {
      addRfqBtn.addEventListener("click", () => {
        addToRfqList(product);
      });
    }

    modal.classList.add("open");
    modal.setAttribute("aria-hidden", "false");
    syncOverlayOpenState();
  }

  function closeAllModals() {
    document.querySelectorAll(".modal-backdrop").forEach((m) => {
      m.classList.remove("open");
      m.setAttribute("aria-hidden", "true");
    });
    syncOverlayOpenState();
  }

  /**
   * Theme Management (Default Light Engineering, Toggleable Dark Slate)
   */
  function applyTheme(theme) {
    state.theme = theme;
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("jpc_theme", theme);
  }

  /**
   * Generate a LOCAL (client-side only) RFQ reference code: JPC-RFQ-XXXXXX.
   * It is NOT a server tracking number — it only labels the prepared message.
   */
  function generateRfqRefCode() {
    const alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
    let out = "";
    try {
      const buf = new Uint8Array(6);
      (window.crypto || window.msCrypto).getRandomValues(buf);
      for (let i = 0; i < 6; i++) out += alphabet[buf[i] % alphabet.length];
    } catch (e) {
      for (let i = 0; i < 6; i++) {
        out += alphabet[Math.floor(Math.random() * alphabet.length)];
      }
    }
    return `JPC-RFQ-${out}`;
  }

  function getContactChannels() {
    const cfg = (window.SITE_CONFIG && window.SITE_CONFIG.contact) || {};
    const waNumber = cfg.whatsappNumber || "989121305167";
    return {
      waBase: cfg.whatsappBaseUrl || `https://wa.me/${waNumber}`,
      email: cfg.email || "info@jpciran.com",
      phoneTel: cfg.landlineTel || "+982133110796",
      phoneDisplay: cfg.landlinePhone || "021-33110796"
    };
  }

  /**
   * Honest RFQ hand-off panel.
   * This website has NO backend that receives form data, so nothing is "registered" or "submitted".
   * We prepare the complete inquiry text (all codes, quantities and fields preserved), and the buyer
   * must send it through WhatsApp / Email / Phone. BOM PDF/Excel files must be attached there directly.
   */
  function renderRfqDispatchPanel(feedbackEl, refCode, rfqText, channel) {
    try {
      localStorage.setItem("jpc_last_rfq_text", rfqText);
      localStorage.setItem("jpc_last_rfq_ref", refCode);
    } catch (e) {
      // ignore storage errors
    }
    if (!feedbackEl) return;

    const ch = getContactChannels();
    const waUrl = `${ch.waBase}?text=${encodeURIComponent(rfqText)}`;
    const subject = `درخواست استعلام قیمت ${refCode} - شرکت جلالی پنوماتیک`;
    const mailPayload = buildSafeMailtoPayload(ch.email, subject, rfqText);
    const telUrl = `tel:${ch.phoneTel}`;

    feedbackEl.className = "form-feedback success rfq-dispatch-panel";
    feedbackEl.innerHTML = `
      <div style="display:flex; flex-direction:column; gap:0.75rem;" data-rfq-channel="${escapeHtmlStr(channel)}">
        <div style="font-weight:800;">
          متن استعلام شما آماده ارسال است؛ برای رسیدن به کارشناسان فروش باید آن را در واتساپ یا ایمیل ارسال کنید.
        </div>
        <div style="font-size:0.84rem; line-height:1.8;">
          این فرم اطلاعات را به سرور ارسال یا ذخیره نمی‌کند و تا زمانی که پیام را ارسال نکنید، استعلامی ثبت نشده است.
          کد مرجع این پیام: <span class="mono" dir="ltr">${escapeHtmlStr(refCode)}</span>
          (کد محلی برای پیگیری در گفتگو؛ نه شماره ثبت در سامانه).
        </div>
        <textarea class="form-control mono js-rfq-dispatch-text" rows="7" dir="auto" readonly aria-label="متن آماده استعلام"></textarea>
        <div style="display:flex; gap:0.6rem; flex-wrap:wrap;">
          <button type="button" class="btn btn-outline-tech btn-sm js-rfq-dispatch-copy">کپی متن استعلام</button>
          <a href="${escapeHtmlStr(waUrl)}" target="_blank" rel="noopener noreferrer" class="btn btn-amber btn-sm">ارسال در واتساپ (09121305167)</a>
          <a href="${escapeHtmlStr(mailPayload.url)}" class="btn btn-outline-tech btn-sm js-rfq-dispatch-email">ارسال با ایمیل (${escapeHtmlStr(ch.email)})</a>
          <a href="${escapeHtmlStr(telUrl)}" class="btn btn-outline-tech btn-sm" dir="ltr">تماس تلفنی ${escapeHtmlStr(ch.phoneDisplay)}</a>
        </div>
        <div class="js-rfq-dispatch-mailto-notice" role="status" style="display:none; font-size:0.8rem; line-height:1.7; padding:0.5rem 0.7rem; border-radius:6px; background:#FFFBEB; color:#92400E; border:1px solid #FDE68A;"></div>
        <div style="font-size:0.8rem; color:var(--text-secondary); line-height:1.8;">
          اگر فایل لیست اقلام (BOM) به‌صورت PDF یا Excel دارید، آن را مستقیماً در همان گفتگوی واتساپ یا ایمیل پیوست کنید؛
          این وب‌سایت فایلی دریافت یا ذخیره نمی‌کند.
        </div>
      </div>
    `;

    const ta = feedbackEl.querySelector(".js-rfq-dispatch-text");
    if (ta) ta.value = rfqText;
    const copyBtn = feedbackEl.querySelector(".js-rfq-dispatch-copy");
    if (copyBtn) {
      copyBtn.addEventListener("click", () => {
        copyTextToClipboard(rfqText, copyBtn);
      });
    }
    const emailLink = feedbackEl.querySelector(".js-rfq-dispatch-email");
    const noticeEl = feedbackEl.querySelector(".js-rfq-dispatch-mailto-notice");
    if (emailLink) {
      applyMailtoToLink(emailLink, ch.email, subject, rfqText, noticeEl);
    }
    try {
      feedbackEl.scrollIntoView({ behavior: "smooth", block: "nearest" });
    } catch (e) {
      // ignore
    }
  }

  /**
   * Handle B2B Inquiry Form & Quick Quote Modal Form Submissions
   */
  function initForms() {
    // NOTE: There is intentionally NO file-upload handling here. The site has no backend that can
    // receive/store files, so BOM PDF/Excel files must be attached directly in WhatsApp or Email
    // (see renderRfqDispatchPanel).

    const b2bForm = document.getElementById("b2b-inquiry-form");
    const b2bFeedback = document.getElementById("b2b-form-feedback");

    if (b2bForm) {
      ["b2b-tech-code", "b2b-quantity", "b2b-notes", "b2b-request-type"].forEach((fid) => {
        const el = document.getElementById(fid);
        if (el) {
          el.addEventListener("input", () => {
            el.dataset.userEdited = "1";
          });
          el.addEventListener("change", () => {
            el.dataset.userEdited = "1";
          });
        }
      });

      b2bForm.addEventListener("submit", (e) => {
        e.preventDefault();
        const formData = new FormData(b2bForm);
        let techCodesVal = String(formData.get("technicalCodes") || "").trim();
        let qtyVal = String(formData.get("quantity") || "").trim();
        let notesVal = String(formData.get("notes") || "").trim();

        // Fallback if user has items in localStorage basket and technicalCodes was left blank
        if (!techCodesVal && state.rfqItems.length > 0) {
          techCodesVal = state.rfqItems.map((i) => `${i.code} (×${i.qty})`).join(" ، ");
          if (!qtyVal) {
            const total = state.rfqItems.reduce((acc, i) => acc + (parseInt(i.qty, 10) || 1), 0);
            qtyVal = `${state.rfqItems.length} ردیف کالا (مجموعاً ${total} عدد)`;
          }
          if (!notesVal) {
            notesVal = `لیست اقلام انتخابی جهت پیش‌فاکتور (BOM):\n` + formatRfqForFormText();
          }
        }

        const payload = {
          requestType: formData.get("requestType"),
          companyName: formData.get("companyName"),
          contactPerson: formData.get("contactPerson"),
          phone: formData.get("phone"),
          brandPreference: formData.get("brandPreference"),
          technicalCodes: techCodesVal,
          quantity: qtyVal,
          notes: notesVal
        };

        trackJpcEvent("rfq_submitted", {
          brand: payload.brandPreference || "JPC",
          itemCount: state.rfqItems.length || 1,
          channel: "b2b_form"
        });

        const refCode = generateRfqRefCode();
        const rfqText =
          `درخواست استعلام B2B (${refCode}) - شرکت جلالی پنوماتیک\n` +
          `• نام شرکت/کارگاه: ${payload.companyName || "-"}\n` +
          `• نام درخواست‌کننده: ${payload.contactPerson || "-"}\n` +
          `• شماره تماس: ${payload.phone || "-"}\n` +
          `• نوع سفارش: ${payload.requestType || "-"}\n` +
          `• برند مدنظر: ${payload.brandPreference || "-"}\n` +
          `• کد فنی / شرح اقلام: ${payload.technicalCodes || "-"}\n` +
          `• تعداد: ${payload.quantity || "طبق لیست"}\n` +
          (payload.notes ? `• جزئیات:\n${payload.notes}` : "");

        renderRfqDispatchPanel(b2bFeedback, refCode, rfqText, "b2b_form");
      });
    }

    // Quick Quote Modal Form
    const modalForm = document.getElementById("quick-quote-form");
    const modalFeedback = document.getElementById("modal-form-feedback");

    if (modalForm) {
      modalForm.addEventListener("submit", (e) => {
        e.preventDefault();
        const fd = new FormData(modalForm);
        const techCode = fd.get("modalTechCode");
        const company = fd.get("modalCompany");
        const phone = fd.get("modalPhone");
        const qty = fd.get("modalQty");
        const refCode = generateRfqRefCode();

        trackJpcEvent("rfq_submitted", {
          sku: (state.selectedProduct && state.selectedProduct.code) || "QUICK_MODAL",
          itemCount: 1,
          channel: "quick_quote_modal"
        });

        const rfqText =
          `استعلام سریع محصول (${refCode}) - جلالی پنوماتیک\n` +
          `• کد فنی و محصول: ${techCode || "-"}\n` +
          `• تعداد و توضیحات: ${qty || "-"}\n` +
          `• نام مجموعه: ${company || "-"}\n` +
          `• شماره تماس/واتساپ: ${phone || "-"}`;

        renderRfqDispatchPanel(modalFeedback, refCode, rfqText, "quick_quote_modal");
      });
    }
  }

  /**
   * Interactive Cross-Reference Quick Finder in #cross-reference section
   * Explicitly states compatibility criteria, flags missing parameters (voltage, port thread, stroke, mounting),
   * never claims interchangeability solely on bore/port size, and offers direct engineering review via WhatsApp/RFQ.
   */
  function detectMissingParameters(rawQuery, matchedItem) {
    const norm = normalizeSearchText(rawQuery);
    const missing = [];
    if (!matchedItem) return missing;

    if (matchedItem.category === "valves") {
      if (!/(24|220|110|12|\bdc\b|\bac\b|ولت)/.test(norm)) {
        missing.push("ولتاژ بوبین (24V DC یا 220V AC)");
      }
      if (!/(1\/8|1\/4|3\/8|1\/2|06|08|10|15|پورت)/.test(norm)) {
        missing.push("سایز رزوه پورت (1/8\" الی 1/2\" BSPP)");
      }
      missing.push("نحوه نصب (خطی یا روی منیفولد)");
    } else if (matchedItem.category === "cylinders") {
      const nums = norm.match(/\d+/g) || [];
      if (nums.length < 2) {
        missing.push("کورس دقیق سیلندر (Stroke بر حسب میلی‌متر)");
      }
      if (nums.length < 1) {
        missing.push("قطر پیستون (Bore Ø mm)");
      }
      missing.push("نوع پایه نصبی (LB, FA, CB) و نیاز به سنسور مگنت");
    } else {
      if (!/(1\/4|3\/8|1\/2|3\/4|1|پورت|سایز)/.test(norm)) {
        missing.push("سایز رزوه پورت یا قطر خارجی شیلنگ (OD mm)");
      }
      missing.push("دبی عبوری خط و نوع تخلیه فیلتر (دستی یا اتوماتیک)");
    }
    return missing;
  }

  function initCrossReferenceFinder() {
    const input = document.getElementById("crossref-finder-input");
    const resultBox = document.getElementById("crossref-finder-result");
    if (!input || !resultBox) return;

    function runLookup(rawVal) {
      const q = normalizeSearchText(rawVal);
      if (!q || q.length < 2) {
        resultBox.style.display = "none";
        resultBox.innerHTML = "";
        return;
      }

      const ranked = getRankedProducts(rawVal, true);

      resultBox.style.display = "block";
      if (ranked.length === 0) {
        resultBox.innerHTML = `
          <div style="padding:0.85rem 1rem; background:var(--bg-primary); border:1px solid var(--border-tech); border-radius:var(--radius-sm); font-size:0.83rem; line-height:1.7;">
            <div>کد <strong class="mono" dir="ltr">${escapeHtmlStr(rawVal)}</strong> در جدول معادل‌های نمونه یافت نشد.</div>
            <div style="color:var(--text-secondary); margin-top:0.2rem;">
              توجه مهندسی: جایگزینی قطعه صرفاً بر اساس سایز ظاهری مجاز نیست. کد فنی یا تصویر پلاک را برای بررسی دقیق کارشناسان فنی ارسال نمایید:
            </div>
            <div style="margin-top:0.6rem; display:flex; gap:0.5rem; flex-wrap:wrap;">
              <a href="${buildWhatsAppUrl(null, `سلام، درخواست بررسی فنی و معادل‌یابی کد ${rawVal} را در برند JPC یا تأمین اروپایی دارم.`)}" target="_blank" rel="noopener noreferrer" class="btn btn-amber btn-xs">
                بررسی مهندسی در واتساپ (09121305167)
              </a>
              <a href="https://ai.jpciran.com" target="_blank" rel="noopener noreferrer" class="btn btn-ai-scan btn-xs">
                اسکن پلاک با هوش مصنوعی AI
              </a>
            </div>
          </div>
        `;
        return;
      }

      resultBox.innerHTML = ranked
        .slice(0, 3)
        .map((entry) => {
          const m = entry.item;
          const safeAltObj = getSafeJpcAlternative(m);
          const jpcAlt = m.brand === "JPC" ? m : safeAltObj ? safeAltObj.product : null;
          const missingParams = detectMissingParameters(rawVal, jpcAlt || m);
          const compatibilityBasis =
            m.category === "cylinders"
              ? "معیار تطابق: ابعاد نصبی و فواصل سوراخ‌کاری استاندارد ISO (صرفِ قطر پیستون بدون تطبیق کورس و پایه کافی نیست)"
              : m.category === "valves"
              ? "معیار تطابق: آرایش پورت و عملکرد اسپول (ولتاژ بوبین و استاندارد رزوه G/NPT باید تطبیق داده شود)"
              : "معیار تطابق: سایز پورت رزوه G و محدوده فشار کاری";

          return `
            <div style="padding:0.85rem 1rem; background:var(--bg-primary); border:1px solid var(--border-strong); border-radius:var(--radius-sm); margin-bottom:0.6rem; display:flex; flex-direction:column; gap:0.55rem;">
              <div style="display:flex; align-items:center; justify-content:space-between; gap:0.75rem; flex-wrap:wrap;">
                <div>
                  <div style="font-size:0.86rem; font-weight:800; color:var(--text-primary);">
                    <span class="mono" dir="ltr" style="color:var(--steel-accent);">${escapeHtmlStr(m.code)}</span> — ${escapeHtmlStr(m.nameFa)}
                  </div>
                  <div style="font-size:0.77rem; color:var(--text-secondary); margin-top:0.2rem;">
                    سایز پورت: <span class="mono" dir="ltr">${escapeHtmlStr(m.portSize)}</span> | فشار: <span class="mono" dir="ltr">${escapeHtmlStr(m.pressureRange)}</span>
                    ${
                      jpcAlt
                        ? ` | <strong style="color:var(--amber-hover);">گزینه پیشنهادی بررسی فنی JPC: <span class="mono" dir="ltr">${escapeHtmlStr(jpcAlt.code)}</span></strong>`
                        : ""
                    }
                  </div>
                </div>
                <div style="display:flex; gap:0.45rem; flex-wrap:wrap;">
                  <button type="button" class="btn btn-rfq-add btn-xs js-xref-add" data-id="${escapeHtmlStr((jpcAlt || m).id)}">
                    + افزودن ${escapeHtmlStr((jpcAlt || m).code)} به سبد استعلام
                  </button>
                  <button type="button" class="btn btn-outline-tech btn-xs js-xref-spec" data-id="${escapeHtmlStr(m.id)}">
                    مشخصات فنی
                  </button>
                  <a href="${buildWhatsAppUrl(jpcAlt || m, `سلام، جهت تأیید نهایی معادل‌یابی کد "${rawVal}" با مدل "${(jpcAlt || m).code}" و تطبیق پارامترهای فنی پیام می‌دهم.`)}" target="_blank" rel="noopener noreferrer" class="btn btn-outline-tech btn-xs">
                    تأیید مهندسی در واتساپ
                  </a>
                </div>
              </div>
              <div style="font-size:0.75rem; padding:0.45rem 0.65rem; background:var(--status-warning-bg); border-right:3px solid var(--status-warning); border-radius:3px; color:var(--text-primary);">
                <div><strong>${compatibilityBasis}</strong></div>
                ${
                  missingParams.length > 0
                    ? `<div style="margin-top:0.15rem; color:var(--text-secondary);">پارامترهای نیازمند تعیین در استعلام: <strong>${escapeHtmlStr(missingParams.join(" ، "))}</strong></div>`
                    : ""
                }
              </div>
            </div>
          `;
        })
        .join("");

      resultBox.querySelectorAll(".js-xref-add").forEach((btn) => {
        btn.addEventListener("click", () => {
          const prod = findProductById(btn.getAttribute("data-id"));
          if (prod) addToRfqList(prod, `معادل‌یابی شده برای کد: ${rawVal}`);
        });
      });

      resultBox.querySelectorAll(".js-xref-spec").forEach((btn) => {
        btn.addEventListener("click", () => {
          const prod = findProductById(btn.getAttribute("data-id"));
          if (prod) openTechDetailModal(prod);
        });
      });
    }

    input.addEventListener("input", () => runLookup(input.value));
  }

  /**
   * Initialize Event Listeners & UI Components
   */
  function init() {
    applyTheme(state.theme);

    // Theme Toggle Button
    const themeBtn = document.getElementById("theme-toggle-btn");
    if (themeBtn) {
      themeBtn.addEventListener("click", () => {
        applyTheme(state.theme === "light" ? "dark" : "light");
      });
    }

    // Mobile Drawer Menu
    const mobileMenuBtn = document.getElementById("mobile-menu-btn");
    const mobileCloseBtn = document.getElementById("mobile-drawer-close");
    const mobileBackdrop = document.getElementById("mobile-drawer-backdrop");
    const mobileDrawer = document.getElementById("mobile-drawer");

    function toggleMobileDrawer(open) {
      if (!mobileDrawer || !mobileBackdrop) return;
      mobileDrawer.classList.toggle("open", open);
      mobileBackdrop.classList.toggle("open", open);
      mobileDrawer.setAttribute("aria-hidden", open ? "false" : "true");
      syncOverlayOpenState();
    }

    if (mobileMenuBtn) {
      mobileMenuBtn.addEventListener("click", () => toggleMobileDrawer(true));
    }
    if (mobileCloseBtn) {
      mobileCloseBtn.addEventListener("click", () => toggleMobileDrawer(false));
    }
    if (mobileBackdrop) {
      mobileBackdrop.addEventListener("click", () => toggleMobileDrawer(false));
    }
    document.querySelectorAll(".mobile-nav-link").forEach((link) => {
      link.addEventListener("click", () => toggleMobileDrawer(false));
    });

    // RFQ Drawer Open/Close & Action Buttons
    document.querySelectorAll(".js-open-rfq-drawer").forEach((btn) => {
      btn.addEventListener("click", () => toggleRfqDrawer(true));
    });

    const rfqCloseBtn = document.getElementById("rfq-drawer-close");
    const rfqBackdrop = document.getElementById("rfq-drawer-backdrop");
    const rfqClearBtn = document.getElementById("rfq-clear-btn");
    const rfqPopulateBtn = document.getElementById("rfq-populate-form-btn");

    if (rfqCloseBtn) {
      rfqCloseBtn.addEventListener("click", () => toggleRfqDrawer(false));
    }
    if (rfqBackdrop) {
      rfqBackdrop.addEventListener("click", () => toggleRfqDrawer(false));
    }
    if (rfqClearBtn) {
      rfqClearBtn.addEventListener("click", clearRfqList);
    }
    if (rfqPopulateBtn) {
      rfqPopulateBtn.addEventListener("click", populateMainFormFromRfq);
    }

    // Bind static product-style drawer controls (102 subpages)
    const staticCopyListBtn = document.getElementById("rfq-copy-list-btn");
    if (staticCopyListBtn) {
      staticCopyListBtn.addEventListener("click", () => {
        copyTextToClipboard(formatRfqWhatsAppMessage(), staticCopyListBtn);
      });
    }
    const staticCompanyInp = document.getElementById("rfq-customer-company");
    if (staticCompanyInp) {
      staticCompanyInp.value = state.rfqCompany || "";
      staticCompanyInp.addEventListener("input", () => {
        state.rfqCompany = staticCompanyInp.value;
        const dynComp = document.getElementById("rfq-company-input");
        if (dynComp) dynComp.value = staticCompanyInp.value;
        saveRfqToStorage();
        updateRfqActionLinks();
      });
    }
    const staticPhoneInp = document.getElementById("rfq-customer-phone");
    if (staticPhoneInp) {
      staticPhoneInp.value = state.rfqContactPhone || "";
      staticPhoneInp.addEventListener("input", () => {
        state.rfqContactPhone = staticPhoneInp.value;
        const dynPhone = document.getElementById("rfq-phone-input");
        if (dynPhone) dynPhone.value = staticPhoneInp.value;
        saveRfqToStorage();
        updateRfqActionLinks();
      });
    }
    const staticNoteInp = document.getElementById("rfq-customer-note");
    if (staticNoteInp) {
      staticNoteInp.value = state.rfqCustomerNote || "";
      staticNoteInp.addEventListener("input", () => {
        state.rfqCustomerNote = staticNoteInp.value;
        const dynNote = document.getElementById("rfq-customer-notes");
        if (dynNote) dynNote.value = staticNoteInp.value;
        saveRfqToStorage();
        updateRfqActionLinks();
        updateFloatingWhatsApp(state.selectedProduct);
      });
    }

    // Static Copy Buttons (Phone Numbers, Contacts, etc.)
    document.querySelectorAll(".js-static-copy-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        copyTextToClipboard(btn.getAttribute("data-copy"), btn);
      });
    });

    // Category Filter Pills
    document.querySelectorAll("[data-category-filter]").forEach((pill) => {
      pill.addEventListener("click", () => {
        state.category = pill.getAttribute("data-category-filter");
        syncFilterPillsUI();
        renderCatalog();
      });
    });

    // Brand Filter Pills
    document.querySelectorAll("[data-brand-filter]").forEach((pill) => {
      pill.addEventListener("click", () => {
        state.brand = pill.getAttribute("data-brand-filter");
        syncFilterPillsUI();
        renderCatalog();
      });
    });

    // Section G Featured Product Tabs
    document.querySelectorAll(".js-featured-tab").forEach((tabBtn) => {
      tabBtn.addEventListener("click", () => {
        state.category = tabBtn.getAttribute("data-tab-cat") || "all";
        state.brand = tabBtn.getAttribute("data-tab-brand") || "all";
        state.searchQuery = "";
        const sInp = document.getElementById("catalog-search-input");
        const sClr = document.getElementById("search-clear-btn");
        if (sInp) sInp.value = "";
        if (sClr) sClr.classList.remove("visible");
        syncFilterPillsUI();
        renderCatalog();
      });
    });

    // Section E Category Discovery Quick Filter Buttons
    document.querySelectorAll(".js-cat-quick-filter").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.category = btn.getAttribute("data-cat") || "all";
        state.brand = "all";
        const q = btn.getAttribute("data-query") || "";
        state.searchQuery = q;
        const sInp = document.getElementById("catalog-search-input");
        const sClr = document.getElementById("search-clear-btn");
        if (sInp) sInp.value = q;
        if (sClr) sClr.classList.toggle("visible", q.length > 0);
        syncFilterPillsUI();
        renderCatalog();
        const catalogSection = document.getElementById("catalog");
        if (catalogSection) {
          catalogSection.scrollIntoView({ behavior: "smooth" });
        }
      });
    });

    // Brand Discovery interactive cards (scroll + filter catalog by brand)
    document.querySelectorAll("[data-select-brand]").forEach((card) => {
      card.addEventListener("click", () => {
        const brandVal = card.getAttribute("data-select-brand");
        state.brand = brandVal;
        state.category = "all";
        syncFilterPillsUI();
        renderCatalog();
        const catalogSection = document.getElementById("catalog");
        if (catalogSection) {
          catalogSection.scrollIntoView({ behavior: "smooth" });
        }
      });
    });

    // Live Search Input
    const searchInput = document.getElementById("catalog-search-input");
    const clearBtn = document.getElementById("search-clear-btn");

    if (searchInput) {
      searchInput.addEventListener("input", () => {
        state.searchQuery = searchInput.value;
        if (clearBtn) {
          clearBtn.classList.toggle(
            "visible",
            state.searchQuery.trim().length > 0
          );
        }
        renderCatalog();
      });
    }

    if (clearBtn && searchInput) {
      clearBtn.addEventListener("click", () => {
        searchInput.value = "";
        state.searchQuery = "";
        clearBtn.classList.remove("visible");
        renderCatalog();
        searchInput.focus();
      });
    }

    // Primary Technical Search Hub & Accessible Keyboard-Navigable Autocomplete
    const heroSearchForm = document.getElementById("hero-quick-search-form");
    const heroSearchInput = document.getElementById("hero-quick-search-input");
    const heroSearchClear = document.getElementById("hero-quick-search-clear");
    const acPanel = document.getElementById("hero-tech-autocomplete");
    let acActiveIndex = -1;
    let acCurrentMatches = [];

    function highlightCodeText(text, query) {
      const safeText = escapeHtmlStr(text);
      const normQ = normalizeSearchText(query);
      if (!normQ || normQ.length < 2) return safeText;
      const tokens = normQ.split(/[\s\-/]+/).filter((t) => t.length >= 2);
      if (tokens.length === 0) return safeText;
      const escapedTokens = tokens.map((t) =>
        t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")
      );
      try {
        const rx = new RegExp(`(${escapedTokens.join("|")})`, "gi");
        return safeText.replace(rx, "<mark>$1</mark>");
      } catch (e) {
        return safeText;
      }
    }

    function closeAutocomplete() {
      if (!acPanel || !heroSearchInput) return;
      acPanel.classList.remove("open");
      heroSearchInput.setAttribute("aria-expanded", "false");
      heroSearchInput.removeAttribute("aria-activedescendant");
      acActiveIndex = -1;
    }

    function updateAcActiveOption() {
      if (!acPanel || !heroSearchInput) return;
      const items = acPanel.querySelectorAll(".tech-ac-item");
      items.forEach((el, idx) => {
        const isCurrent = idx === acActiveIndex;
        el.classList.toggle("active", isCurrent);
        el.setAttribute("aria-selected", isCurrent ? "true" : "false");
        if (isCurrent) {
          heroSearchInput.setAttribute("aria-activedescendant", el.id);
          el.scrollIntoView({ block: "nearest" });
        }
      });
    }

    function renderAutocomplete(rawVal) {
      if (!acPanel || !heroSearchInput) return;
      const q = String(rawVal || "").trim();
      if (heroSearchClear) {
        heroSearchClear.classList.toggle("visible", q.length > 0);
      }

      if (q.length < 1) {
        closeAutocomplete();
        return;
      }

      const ranked = getRankedProducts(q, true);
      acCurrentMatches = ranked.slice(0, 6);
      acActiveIndex = -1;

      if (acCurrentMatches.length === 0) {
        const safeQ = escapeHtmlStr(q);
        acPanel.innerHTML = `
          <div class="tech-ac-header">
            <span>نتایج جستجو در دیتاست رسمی JPC</span>
            <span>۰ مورد</span>
          </div>
          <div class="tech-ac-empty">
            <div>کد فنی یا مشخصه <strong class="mono" dir="ltr">${safeQ}</strong> در دیتاست نمونه کاتالوگ یافت نشد.</div>
            <div style="font-size:0.78rem; color:#64748B; margin-top:0.25rem;">
              ما خارج از دیتاست تأییدشده محصولی پیشنهاد نمی‌دهیم؛ اما می‌توانید همین کد را مستقیماً استعلام کنید یا با دستیار هوش مصنوعی پلاک قطعه را اسکن نمایید:
            </div>
            <div style="display:flex; gap:0.5rem; flex-wrap:wrap; margin-top:0.65rem;">
              <button type="button" class="btn btn-amber btn-xs" id="ac-empty-quote-btn">
                ثبت استعلام کد ${safeQ}
              </button>
              <a href="https://ai.jpciran.com" target="_blank" rel="noopener noreferrer" class="btn btn-ai-scan btn-xs">
                دستیار هوشمند تشخیص پلاک AI
              </a>
            </div>
          </div>
        `;
        acPanel.classList.add("open");
        heroSearchInput.setAttribute("aria-expanded", "true");

        const emptyQuoteBtn = document.getElementById("ac-empty-quote-btn");
        if (emptyQuoteBtn) {
          emptyQuoteBtn.addEventListener("click", () => {
            closeAutocomplete();
            openQuickQuoteModal({
              code: q,
              nameFa: `استعلام کد فنی درخواستی: ${q}`,
              brand: "تأمین JPC / برندهای صنعتی"
            });
          });
        }
        return;
      }

      const exactCount = ranked.filter((r) => r.match.isExact).length;
      const headerLabel =
        exactCount > 0
          ? `${ranked.length} تجهیز منطبق در دیتاست تأییدشده JPC`
          : `${ranked.length} نتیجه با تطابق تقریبی مشخصات`;

      acPanel.innerHTML = `
        <div class="tech-ac-header">
          <span>${headerLabel}</span>
          <span>کلیدهای ↑↓ برای انتخاب · Enter برای مشاهده</span>
        </div>
        ${acCurrentMatches
          .map((entry, idx) => {
            const p = entry.item;
            const m = entry.match;
            const badgeTypeClass =
              m.matchType === "exact"
                ? "tech-ac-match-exact"
                : m.matchType === "xref"
                ? "tech-ac-match-xref"
                : "tech-ac-match-approx";
            const safeAltAc = getSafeJpcAlternative(p);
            const jpcEquivNote = safeAltAc
              ? ` · گزینه پیشنهادی JPC: <span class="mono" dir="ltr" style="color:#087F8C; font-weight:700;">${escapeHtmlStr(safeAltAc.code)}</span>`
              : "";

            return `
              <div
                class="tech-ac-item"
                id="tech-ac-opt-${idx}"
                role="option"
                aria-selected="false"
                data-idx="${idx}"
                data-product-id="${escapeHtmlStr(p.id)}"
              >
                <div class="tech-ac-main">
                  <div class="tech-ac-top-line">
                    <span class="tech-ac-code" dir="ltr">${highlightCodeText(p.code, q)}</span>
                    <span class="brand-badge ${p.brand === "JPC" ? "badge-jpc" : "badge-euro"}" style="font-size:0.68rem;">${escapeHtmlStr(p.brand)}</span>
                    <span class="tech-ac-match-badge ${badgeTypeClass}">${escapeHtmlStr(m.matchLabel)}</span>
                  </div>
                  <div class="tech-ac-title">${highlightCodeText(p.nameFa, q)}</div>
                  <div class="tech-ac-specs">
                    پورت: <span class="mono" dir="ltr">${escapeHtmlStr(p.portSize)}</span> · فشار: <span class="mono" dir="ltr">${escapeHtmlStr(p.pressureRange)}</span>${jpcEquivNote}
                  </div>
                </div>
                <div class="tech-ac-actions">
                  <button type="button" class="btn btn-rfq-add btn-xs js-ac-add-rfq" data-id="${escapeHtmlStr(p.id)}" title="افزودن به سبد استعلام">
                    + استعلام
                  </button>
                  <button type="button" class="btn btn-outline-tech btn-xs js-ac-open-spec" data-id="${escapeHtmlStr(p.id)}">
                    مشخصات
                  </button>
                </div>
              </div>
            `;
          })
          .join("")}
      `;

      acPanel.classList.add("open");
      heroSearchInput.setAttribute("aria-expanded", "true");

      acPanel.querySelectorAll(".tech-ac-item").forEach((row) => {
        row.addEventListener("click", (ev) => {
          if (ev.target.closest("button")) return;
          const pid = row.getAttribute("data-product-id");
          const prod = findProductById(pid);
          closeAutocomplete();
          if (prod) {
            openTechDetailModal(prod);
          }
        });
      });

      acPanel.querySelectorAll(".js-ac-add-rfq").forEach((btn) => {
        btn.addEventListener("click", (ev) => {
          ev.stopPropagation();
          const prod = findProductById(btn.getAttribute("data-id"));
          if (prod) addToRfqList(prod);
        });
      });

      acPanel.querySelectorAll(".js-ac-open-spec").forEach((btn) => {
        btn.addEventListener("click", (ev) => {
          ev.stopPropagation();
          const prod = findProductById(btn.getAttribute("data-id"));
          closeAutocomplete();
          if (prod) openTechDetailModal(prod);
        });
      });
    }

    function executePrimarySearch(qVal, shouldScroll) {
      const q = String(qVal || "").trim();
      state.searchQuery = q;
      state.category = "all";
      state.brand = "all";
      syncFilterPillsUI();
      if (searchInput) searchInput.value = q;
      if (heroSearchInput) heroSearchInput.value = q;
      if (clearBtn) clearBtn.classList.toggle("visible", q.length > 0);
      if (heroSearchClear) heroSearchClear.classList.toggle("visible", q.length > 0);
      renderCatalog();
      if (q.length > 0) {
        const matches = getRankedProducts(q, true);
        trackJpcEvent("search_submitted", {
          queryLength: q.length,
          resultCount: matches.length,
          matchTier: matches.length > 0 ? matches[0].match.tier : 0
        });
        if (matches.length === 0) {
          trackJpcEvent("search_no_results", {
            queryLength: q.length,
            resultCount: 0
          });
        }
      }
      if (shouldScroll) {
        const catalogSection = document.getElementById("catalog");
        if (catalogSection) {
          catalogSection.scrollIntoView({ behavior: "smooth" });
        }
      }
    }

    if (heroSearchInput) {
      heroSearchInput.addEventListener("input", () => {
        const q = heroSearchInput.value;
        state.searchQuery = q;
        if (searchInput) searchInput.value = q;
        if (clearBtn) clearBtn.classList.toggle("visible", q.trim().length > 0);
        renderCatalog();
        renderAutocomplete(q);
      });

      heroSearchInput.addEventListener("focus", () => {
        if (heroSearchInput.value.trim().length > 0) {
          renderAutocomplete(heroSearchInput.value);
        }
      });

      heroSearchInput.addEventListener("keydown", (e) => {
        if (!acPanel || !acPanel.classList.contains("open")) return;
        const count = acCurrentMatches.length;
        if (e.key === "ArrowDown") {
          if (count === 0) return;
          e.preventDefault();
          acActiveIndex = (acActiveIndex + 1) % count;
          updateAcActiveOption();
        } else if (e.key === "ArrowUp") {
          if (count === 0) return;
          e.preventDefault();
          acActiveIndex = (acActiveIndex - 1 + count) % count;
          updateAcActiveOption();
        } else if (e.key === "Enter" && acActiveIndex >= 0 && acCurrentMatches[acActiveIndex]) {
          e.preventDefault();
          const chosen = acCurrentMatches[acActiveIndex].item;
          closeAutocomplete();
          openTechDetailModal(chosen);
        } else if (e.key === "Escape") {
          closeAutocomplete();
        }
      });
    }

    if (heroSearchClear && heroSearchInput) {
      heroSearchClear.addEventListener("click", () => {
        executePrimarySearch("", false);
        closeAutocomplete();
        heroSearchInput.focus();
      });
    }

    if (heroSearchForm && heroSearchInput) {
      heroSearchForm.addEventListener("submit", (e) => {
        e.preventDefault();
        closeAutocomplete();
        executePrimarySearch(heroSearchInput.value, true);
      });
    }

    // Quick Part-Number & Specification Chips
    document.querySelectorAll(".js-quick-search-tag").forEach((tagBtn) => {
      tagBtn.addEventListener("click", () => {
        const q = tagBtn.getAttribute("data-query") || "";
        if (heroSearchInput) {
          heroSearchInput.value = q;
          heroSearchInput.focus();
        }
        executePrimarySearch(q, false);
        renderAutocomplete(q);
      });
    });

    // Header Search Trigger Button
    document.querySelectorAll(".js-focus-tech-search").forEach((btn) => {
      btn.addEventListener("click", () => {
        const targetInput = heroSearchInput || searchInput;
        if (targetInput) {
          targetInput.scrollIntoView({ behavior: "smooth", block: "center" });
          setTimeout(() => targetInput.focus(), 220);
        }
      });
    });

    // Close autocomplete when clicking outside
    document.addEventListener("click", (e) => {
      const hub = document.getElementById("primary-tech-search-hub");
      if (hub && !hub.contains(e.target)) {
        closeAutocomplete();
      }
    });

    // Modal close triggers
    document.querySelectorAll("[data-close-modal]").forEach((btn) => {
      btn.addEventListener("click", closeAllModals);
    });

    document.querySelectorAll(".modal-backdrop").forEach((backdrop) => {
      backdrop.addEventListener("click", (e) => {
        if (e.target === backdrop) {
          closeAllModals();
        }
      });
    });

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        closeAllModals();
        toggleMobileDrawer(false);
        toggleRfqDrawer(false);
      }
    });

    // Hero & Header Quick Inquiry Triggers
    document.querySelectorAll(".js-open-general-inquiry").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        const targetId = btn.getAttribute("href");
        if (!targetId || targetId === "#") {
          e.preventDefault();
          openQuickQuoteModal({
            code: "JPC / MULTI-BRAND",
            nameFa: "استعلام قیمت و مشاوره فنی تجهیزات پنوماتیک",
            brand: "JPC"
          });
        }
      });
    });

    // Support ?q= query parameter from JSON-LD SearchAction
    try {
      const urlParams = new URLSearchParams(window.location.search);
      const qParam = urlParams.get("q");
      if (qParam && qParam.trim()) {
        state.searchQuery = qParam.trim();
        if (searchInput) {
          searchInput.value = state.searchQuery;
        }
        if (clearBtn) {
          clearBtn.classList.add("visible");
        }
      }
    } catch (e) {
      // ignore URLSearchParams errors on older browsers
    }

    // Comparison Table quick-view / inquiry triggers
    document.querySelectorAll(".js-table-product-trigger").forEach((btn) => {
      btn.addEventListener("click", () => {
        const pid = btn.getAttribute("data-id");
        const prod = findProductById(pid);
        if (prod) {
          trackJpcEvent("cross_reference_used", {
            sku: prod.sku || prod.code,
            brand: prod.brand,
            category: prod.category
          });
          openTechDetailModal(prod);
        }
      });
    });

    // Standalone RFQ / Quote triggers (e.g., on SEO guide & cross-reference pages)
    document.querySelectorAll(".js-add-rfq-btn").forEach((btn) => {
      if (!btn.closest("#catalog-products-grid")) {
        btn.addEventListener("click", () => {
          const prod = resolveProductFromTrigger(btn);
          if (prod) {
            addToRfqList(prod);
          }
        });
      }
    });

    document.querySelectorAll(".js-quote-trigger").forEach((btn) => {
      if (!btn.closest("#catalog-products-grid")) {
        btn.addEventListener("click", () => {
          const pid = btn.getAttribute("data-id");
          const bomContext = btn.getAttribute("data-bom-context");
          if (bomContext) {
            const bomCode = btn.getAttribute("data-bom-code") || "FACTORY-BOM-LIST";
            openQuickQuoteModal({
              id: pid || "factory-bom",
              code: bomCode,
              nameFa: bomContext,
              brand: "JPC",
              category: "all"
            });
            return;
          }
          const prod = resolveProductFromTrigger(btn);
          if (prod) {
            openQuickQuoteModal(prod);
          }
        });
      }
    });

    // Privacy-Conscious Contact, Tool & RFQ Analytics Hooks
    document.addEventListener("click", (e) => {
      const link = e.target.closest("a[href]");
      if (!link) return;
      const href = link.getAttribute("href") || "";
      if (href.includes("wa.me/")) {
        trackJpcEvent("contact_clicked", { channel: "whatsapp" });
      } else if (href.startsWith("tel:")) {
        trackJpcEvent("contact_clicked", { channel: "phone" });
      } else if (href.includes("t.me/")) {
        trackJpcEvent("contact_clicked", { channel: "telegram" });
      } else if (href.includes("ai.jpciran.com")) {
        trackJpcEvent("engineering_tool_opened", { toolName: "ai_nameplate_assistant" });
      } else if (href === "#calculator") {
        trackJpcEvent("engineering_tool_opened", { toolName: "cylinder_force_calculator" });
      } else if (href === "#cross-reference" || href.includes("festo-cross-reference.html")) {
        trackJpcEvent("engineering_tool_opened", { toolName: "cross_reference_tool" });
      }
    });

    // Keep floating bottom-left quick RFQ/WhatsApp pills hidden when scrollY < 320
    const floatingStacks = document.querySelectorAll(".floating-actions-stack");
    if (floatingStacks.length > 0) {
      const syncFloatingVisibility = () => {
        const shouldShow = (window.scrollY || window.pageYOffset || 0) >= 320;
        floatingStacks.forEach((el) => {
          el.classList.toggle("is-scrolled-visible", shouldShow);
        });
      };
      window.addEventListener("scroll", syncFloatingVisibility, { passive: true });
      syncFloatingVisibility();
    }

    // Standalone spec quick-view triggers outside #catalog-products-grid (series/product pages)
    document.querySelectorAll(".js-spec-trigger").forEach((btn) => {
      if (!btn.closest("#catalog-products-grid")) {
        btn.addEventListener("click", () => {
          const prod = findProductById(btn.getAttribute("data-id"));
          if (prod) {
            openTechDetailModal(prod);
          }
        });
      }
    });

    // Initialize Views
    syncFilterPillsUI();
    renderCatalog();
    renderRfqUI();
    initCylinderCalculator();
    initCrossReferenceFinder();
    updateFloatingWhatsApp(null);
    initForms();

    // Auto-populate homepage B2B inquiry form when arriving at /#inquiry (or after cross-page transfer)
    const maybeAutoPopulateInquiryForm = () => {
      if (!document.getElementById("b2b-inquiry-form")) return;
      state.rfqItems = loadRfqFromStorage();
      if (state.rfqItems.length === 0) return;
      const hash = String(window.location.hash || "").toLowerCase();
      let pending = false;
      try {
        pending = localStorage.getItem("jpc_rfq_pending_transfer") === "1";
      } catch (e) {}
      if (pending || hash === "#inquiry" || hash === "#rfq") {
        try {
          localStorage.removeItem("jpc_rfq_pending_transfer");
        } catch (e) {}
        applyBasketToInquiryForm({ auto: true, scroll: false });
      }
    };
    maybeAutoPopulateInquiryForm();
    window.addEventListener("hashchange", maybeAutoPopulateInquiryForm);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
