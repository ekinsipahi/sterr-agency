(function () {
  "use strict";
  var doc = document.documentElement;
  doc.classList.remove("no-js");
  doc.classList.add("js");

  /* ------------------------------------------------------------------
     Tracking — one entry point for GA4 (gtag), GTM (dataLayer) and Meta.
     Event names follow GA4 conventions (snake_case, ≤40 chars).
     ------------------------------------------------------------------ */
  var cfg = window.sterrConfig || {};
  var PIXEL_MAP = { generate_lead: "Lead", whatsapp_click: "Contact", phone_click: "Contact", email_click: "Contact" };

  function track(name, params) {
    params = Object.assign({}, window.sterrPage || {}, params || {});
    window.dataLayer = window.dataLayer || [];
    if (cfg.gtm) {
      window.dataLayer.push(Object.assign({ event: name }, params));
    } else if (cfg.ga4 && window.gtag) {
      window.gtag("event", name, params);
    }
    if (window.fbq && PIXEL_MAP[name]) {
      var fbParams = params.value !== undefined ? { value: params.value, currency: params.currency || "TRY" } : {};
      window.fbq("track", PIXEL_MAP[name], fbParams);
    }
  }
  window.sterrTrack = track;

  function locationOf(el) {
    var marked = el.closest("[data-loc]");
    if (marked) return marked.getAttribute("data-loc");
    if (el.closest(".nav")) return "nav";
    if (el.closest(".footer")) return "footer";
    if (el.closest(".wa-float")) return "floating_button";
    if (el.closest(".cta")) return "cta_band";
    if (el.closest(".plan")) return "pricing";
    if (el.closest(".hero, .page-hero")) return "hero";
    if (el.closest("form")) return "form";
    return "body";
  }

  // Click tracking: calls, WhatsApp, email, CTAs, package selection
  document.addEventListener("click", function (e) {
    var a = e.target.closest("a");
    if (!a) return;
    var href = a.getAttribute("href") || "";
    var base = { link_location: locationOf(a), link_url: href.slice(0, 100) };
    if (href.indexOf("https://wa.me/") === 0) return track("whatsapp_click", base);
    if (href.indexOf("tel:") === 0) return track("phone_click", base);
    if (href.indexOf("mailto:") === 0) return track("email_click", base);
    if (href.indexOf("/basvuru/") !== -1) {
      var pkg = /[?&]paket=([^&]+)/.exec(href);
      if (pkg) return track("package_select", Object.assign(base, { package: decodeURIComponent(pkg[1]) }));
      return track("cta_click", Object.assign(base, { cta_text: (a.textContent || "").trim().slice(0, 60) }));
    }
  });

  /* ---------- Consent banner (Consent Mode v2) ---------- */
  var bar = document.querySelector("[data-consent]");
  function setConsent(state) {
    try { localStorage.setItem("sterr_consent", state); } catch (e) { /* storage blocked */ }
    if (window.gtag) {
      var v = state === "granted" ? "granted" : "denied";
      window.gtag("consent", "update", { ad_storage: v, ad_user_data: v, ad_personalization: v, analytics_storage: v });
    }
    if (state === "granted" && window.sterrLoadPixel) window.sterrLoadPixel();
    if (bar) bar.hidden = true;
  }
  if (bar) {
    if (!window.sterrConsent) bar.hidden = false;
    bar.querySelector("[data-consent-accept]").addEventListener("click", function () { setConsent("granted"); });
    bar.querySelector("[data-consent-deny]").addEventListener("click", function () { setConsent("denied"); });
  }

  /* ---------- Nav ---------- */
  var nav = document.querySelector(".nav");
  if (nav) {
    var onScroll = function () { nav.classList.toggle("is-scrolled", window.scrollY > 8); };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    var toggle = nav.querySelector(".nav__toggle");
    if (toggle) toggle.addEventListener("click", function () {
      var open = nav.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
    document.addEventListener("keydown", function (e) {
      if (e.key !== "Escape" || !nav.classList.contains("is-open")) return;
      nav.classList.remove("is-open");
      toggle.setAttribute("aria-expanded", "false");
      toggle.focus();
    });
    // "Services" and "Pricing" lead to a place on the home page itself: the open menu would stay and cover it.
    nav.addEventListener("click", function (e) {
      if (!nav.classList.contains("is-open") || !e.target.closest(".nav__links a")) return;
      nav.classList.remove("is-open");
      toggle.setAttribute("aria-expanded", "false");
    });
  }

  /* ---------- Reveal on scroll ---------- */
  var items = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { e.target.classList.add("is-in"); io.unobserve(e.target); }
      });
    }, { rootMargin: "0px 0px -8% 0px" });
    items.forEach(function (el) { io.observe(el); });
  } else {
    items.forEach(function (el) { el.classList.add("is-in"); });
  }

  /* ---------- Thank-you page: generate_lead ---------- */
  var leadData = document.getElementById("lead-event");
  if (leadData) {
    try {
      var lead = JSON.parse(leadData.textContent);
      // Hashed email/phone (SHA-256, from the server) → enhanced conversions.
      if (lead.user_data && window.gtag) window.gtag("set", "user_data", lead.user_data);
      delete lead.user_data;
      track("generate_lead", lead);
    } catch (e) { /* malformed */ }
  }

  /* ---------- Engagement: case studies, outbound, FAQ, pricing, scroll, copy ---------- */
  document.addEventListener("click", function (e) {
    var a = e.target.closest("a[href]");
    if (!a) return;
    var href = a.getAttribute("href");
    var m = /\/calismalarimiz\/([^/?#]+)\//.exec(href);
    if (m) return track("select_content", { content_type: "case_study", content_id: m[1], link_location: locationOf(a) });
    if (a.hostname && a.hostname !== location.hostname && /^https?:/.test(a.protocol) && a.hostname !== "wa.me") {
      track("outbound_click", { link_domain: a.hostname, link_url: href.slice(0, 100), link_location: locationOf(a) });
    }
  });

  // Country codes (account page) become country names in the page's language.
  var regions = document.querySelectorAll("[data-region]");
  if (regions.length && window.Intl && Intl.DisplayNames) {
    try {
      var names = new Intl.DisplayNames([document.documentElement.lang || "en"], { type: "region" });
      regions.forEach(function (el) { var name = names.of(el.dataset.region); if (name) el.textContent = name; });
    } catch (e) {}
  }

  document.querySelectorAll(".faq details").forEach(function (d) {
    d.addEventListener("toggle", function () {
      if (!d.open) return;
      var q = d.querySelector("summary");
      track("faq_open", { faq_question: q ? q.textContent.trim().slice(0, 100) : "", link_location: locationOf(d) });
    });
  });

  // Saw the prices (first plan card scrolled into view, once per page).
  var firstPlan = document.querySelector(".plan");
  if (firstPlan && "IntersectionObserver" in window) {
    var po = new IntersectionObserver(function (entries) {
      if (!entries[0].isIntersecting) return;
      po.disconnect();
      var amount = firstPlan.querySelector(".plan__amount, .plan__price");
      track("view_pricing", { price_shown: amount ? amount.textContent.trim().replace(/\s+/g, " ").slice(0, 40) : "" });
    }, { threshold: 0.5 });
    po.observe(firstPlan);
  }

  // Scroll depth 25/50/75/100 (GA4's built-in scroll event only reports 90%).
  var depthsLeft = [25, 50, 75, 100];
  var onDepth = function () {
    var max = document.documentElement.scrollHeight - window.innerHeight;
    if (max <= 0) return;
    var pct = Math.round(window.scrollY / max * 100);
    while (depthsLeft.length && pct >= depthsLeft[0] - 2) track("scroll_depth", { percent_scrolled: depthsLeft.shift() });
    if (!depthsLeft.length) window.removeEventListener("scroll", onDepth);
  };
  window.addEventListener("scroll", onDepth, { passive: true });

  // Copied our phone number or email instead of tapping it (dials by hand).
  document.addEventListener("copy", function () {
    var text = String(window.getSelection ? window.getSelection() : "").replace(/\s/g, "");
    if (!text) return;
    var digits = text.replace(/\D/g, "");
    if (digits.length >= 9 && "905414487561".indexOf(digits.slice(-9)) !== -1) return track("contact_copy", { contact_type: "phone" });
    if (/@sterragency\.com/i.test(text)) track("contact_copy", { contact_type: "email" });
  });

  // Form abandonment: started a lead form, left the page without submitting.
  var activeForm = null;
  var lastField = "";
  var submitted = false;
  document.addEventListener("focusin", function (e) {
    var f = e.target.closest("form[data-steps], form[data-dental-form], form[data-growth-form]");
    if (!f || !e.target.name) return;
    activeForm = f;
    lastField = e.target.name;
  });
  document.addEventListener("submit", function (e) {
    var f = e.target;
    if (!f.matches("form[data-steps], form[data-dental-form], form[data-growth-form]")) return;
    submitted = true;
    if (f.hasAttribute("data-dental-form")) track("lead_form_submit", { form_id: f.dataset.formId || "dental_inquiry", language: doc.lang });
  }, true);
  window.addEventListener("pagehide", function () {
    if (!activeForm || submitted) return;
    var step = activeForm.querySelector(".fstep.is-active");
    track("form_abandon", {
      form_id: activeForm.dataset.formId || (activeForm.hasAttribute("data-steps") ? "basvuru" : "dental_inquiry"),
      last_field: lastField,
      step_number: step ? Array.prototype.indexOf.call(activeForm.querySelectorAll(".fstep"), step) + 1 : undefined,
      transport_type: "beacon"
    });
    activeForm = null;
  });

  /* ---------- Growth subscription: purchase on the success page ---------- */
  var purchaseData = document.getElementById("purchase-event");
  if (purchaseData) {
    try {
      var buy = JSON.parse(purchaseData.textContent);
      if (buy.user_data && window.gtag) window.gtag("set", "user_data", buy.user_data);
      delete buy.user_data;
      track("purchase", buy);
    } catch (e) { /* malformed */ }
  }

  /* ---------- First-touch attribution (UTM + gclid) ---------- */
  var ATTR = ["utm_source", "utm_medium", "utm_campaign", "utm_term", "gclid"];
  var params = new URLSearchParams(location.search);
  var stored = {};
  try { stored = JSON.parse(localStorage.getItem("sterr_utm") || "{}"); } catch (e) { stored = {}; }
  if (ATTR.some(function (k) { return params.get(k); }) && !stored.utm_source && !stored.gclid) {
    ATTR.forEach(function (k) { stored[k] = params.get(k) || ""; });
    if (stored.gclid && !stored.utm_source) { stored.utm_source = "google"; stored.utm_medium = "cpc"; }
    stored.landing = location.pathname;
    try { localStorage.setItem("sterr_utm", JSON.stringify(stored)); } catch (e) { /* storage blocked */ }
  }

  /* ---------- Language menu + review button ---------- */
  document.addEventListener("click", function (e) {
    document.querySelectorAll(".lang-menu[open], .nav-drop[open]").forEach(function (m) { if (!m.contains(e.target)) m.removeAttribute("open"); });
    var t = e.target.closest("[data-track]");
    if (!t) return;
    var what = t.getAttribute("data-track");
    if (what === "lang-switch") {
      track("language_switch", { language_from: doc.lang, language_to: t.getAttribute("hreflang"), link_location: locationOf(t) });
    } else if (what === "review-cta") {
      track("review_click", { link_location: locationOf(t) });
    }
  });

  /* ---------- Bot check on the forms (Cloudflare Turnstile, partials/bot_check.html) ----------
     Nothing is loaded before somebody touches a form. The check runs unseen and shows itself only when it has to ask.
     A form sent before the answer is there waits for it and then goes out with the button that was pressed.
     On login and sign-up (data-bot-show) it loads with the page and is always seen. */
  var checks = Array.prototype.map.call(document.querySelectorAll("[data-bot-check]"), function (box) {
    return { box: box, form: box.closest("form") };
  });
  if (checks.length) {
    var botApi = null;
    // Sends the form that waits; without an answer from Cloudflare the server says what is wrong.
    var letGo = function (c) {
      var button = c.held;
      clearTimeout(c.timer);
      c.held = null;
      c.form.removeAttribute("aria-busy");
      if (!button) return;
      c.go = true;
      button.click();
      c.go = false;
    };
    // Unseen, the answer takes a moment: without one after 20 seconds the form goes anyway. Whoever is asked gets the time
    // it takes and sees the question.
    var wait = function (c) {
      clearTimeout(c.timer);
      if (!c.held) return;
      if (c.box.classList.contains("is-shown")) c.box.scrollIntoView({ block: "center" });
      else c.timer = setTimeout(function () { letGo(c); }, 20000);
    };
    // The page is still here after sending, or back again: the used answer counts for nothing, ask for a new one.
    var renew = function (c) {
      c.sent = c.answered = false;
      if (c.id && window.turnstile) window.turnstile.reset(c.id);
    };
    var start = function (c) {
      c.touched = true;
      if (!window.turnstile) {
        if (botApi) return;
        botApi = document.createElement("script");
        botApi.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit&onload=sterrBotCheck";
        botApi.async = true;
        botApi.onerror = function () { botApi.remove(); botApi = null; checks.forEach(letGo); };
        document.head.appendChild(botApi);
        return;
      }
      if (c.id || !c.box.getClientRects().length) return;   // there already, or in a step that is not open yet
      try {
        c.id = window.turnstile.render(c.box, {
          sitekey: c.box.dataset.botCheck, action: c.box.dataset.action, theme: "auto",
          appearance: c.box.hasAttribute("data-bot-show") ? "always" : "interaction-only",
          size: c.box.clientWidth < 300 ? "compact" : "flexible",
          callback: function () { c.answered = true; letGo(c); },
          "expired-callback": function () { c.answered = false; },
          "before-interactive-callback": function () { c.box.classList.add("is-shown"); wait(c); },
          "after-interactive-callback": function () { c.box.classList.remove("is-shown"); wait(c); },
          "unsupported-callback": function () { letGo(c); },
          "error-callback": function () { return true; }   // it tries again by itself, c.timer ends the wait
        });
      } catch (err) { letGo(c); }
    };
    window.sterrBotCheck = function () { checks.forEach(function (c) { if (c.touched) start(c); }); };
    checks.forEach(function (c) { if (c.box.hasAttribute("data-bot-show")) start(c); });
    ["pointerdown", "focusin", "change"].forEach(function (name) {
      document.addEventListener(name, function (e) {
        checks.forEach(function (c) { if (c.form.contains(e.target)) start(c); });
      });
    });
    window.addEventListener("submit", function (e) {
      var c = checks.filter(function (x) { return x.form === e.target; })[0];
      if (!c) return;
      if (!c.sent && (c.answered || c.go)) {
        c.sent = true;
        setTimeout(function () { renew(c); }, 15000);
        return;
      }
      e.preventDefault();
      e.stopImmediatePropagation();
      if (c.sent) return;   // a second tap: an answer counts once
      c.held = e.submitter || c.form.querySelector("[type=submit]");
      c.form.setAttribute("aria-busy", "true");
      wait(c);
      start(c);
    }, true);
    window.addEventListener("pageshow", function (e) { if (e.persisted) checks.forEach(renew); });
  }

  /* ---------- Dental tourism inquiry form (16 languages) ---------- */
  var dform = document.querySelector("[data-dental-form]");
  if (dform) {
    ["utm_source", "utm_medium", "utm_campaign", "gclid"].forEach(function (k) {
      var input = dform.querySelector('[name="' + k + '"]');
      if (input && !input.value) input.value = params.get(k) || stored[k] || "";
    });
    var dsrc = dform.querySelector('[name="source_page"]');
    if (dsrc && !dsrc.value) dsrc.value = location.pathname + (stored.landing && stored.landing !== location.pathname ? " ← " + stored.landing : "");
    var dStarted = false;
    dform.addEventListener("focusin", function () {
      if (dStarted) return;
      dStarted = true;
      track("form_start", { form_id: dform.dataset.formId || "dental_inquiry", language: doc.lang });
    });
    if (dform.dataset.formErrors) {
      track("lead_form_error", { form_id: dform.dataset.formId || "dental_inquiry", error_fields: dform.dataset.formErrors.slice(0, 100) });
    }
  }

  /* ---------- Follower mix chart: a slice or its legend row, hovered or tapped, shows in the middle ---------- */
  document.querySelectorAll("[data-audience]").forEach(function (root) {
    var value = root.querySelector("[data-audience-value]"), label = root.querySelector("[data-audience-name]");
    var rows = root.querySelectorAll(".audience__legend li"), parts = root.querySelectorAll(".audience__slice");
    var pick = function (i) {
      root.classList.toggle("is-active", i !== null);
      rows.forEach(function (r, n) { r.classList.toggle("is-on", n === i); });
      parts.forEach(function (p, n) { p.classList.toggle("is-on", n === i); });
      value.textContent = i === null ? value.dataset.default : rows[i].dataset.value;
      label.textContent = i === null ? label.dataset.default : rows[i].dataset.name;
    };
    root.querySelectorAll("[data-i]").forEach(function (el) {
      var i = Number(el.dataset.i);
      el.addEventListener("pointerenter", function () { pick(i); });
      el.addEventListener("pointerleave", function () { pick(null); });
      el.addEventListener("click", function () { pick(i); });
    });
  });

  /* ---------- Influencer package form (Instagram / TikTok, 16 languages) ---------- */
  var gform = document.querySelector("[data-growth-form]");
  if (gform) {
    ["utm_source", "utm_medium", "utm_campaign", "gclid"].forEach(function (k) {
      var input = gform.querySelector('[name="' + k + '"]');
      if (input && !input.value) input.value = params.get(k) || stored[k] || "";
    });
    var gsrc = gform.querySelector('[name="source_page"]');
    if (gsrc && !gsrc.value) gsrc.value = location.pathname + (stored.landing && stored.landing !== location.pathname ? " ← " + stored.landing : "");
    var gAmounts = gform.querySelectorAll("[data-order-amount]"), gName = gform.querySelector("[data-order-name]");
    var gPick = function () { return gform.querySelector('input[name="plan"]:checked'); };
    var gItem = function (pick) {
      return { item_id: gform.dataset.formId.replace("_followers", "") + "_" + pick.value,
               item_name: gform.dataset.platform + " " + pick.dataset.name, price: Number(pick.dataset.price), quantity: 1 };
    };
    gform.addEventListener("change", function (e) {
      if (e.target.name !== "plan") return;
      gAmounts.forEach(function (el) { el.textContent = e.target.dataset.amount; });
      if (gName) gName.textContent = e.target.dataset.name;
      track("select_item", { item_list_id: gform.dataset.formId, items: [gItem(e.target)] });
    });
    document.querySelectorAll("[data-pick]").forEach(function (chip) {
      chip.addEventListener("click", function () {
        var radio = gform.querySelector('input[name="plan"][value="' + chip.dataset.pick + '"]');
        if (radio && !radio.checked) {
          radio.checked = true;
          radio.dispatchEvent(new Event("change", { bubbles: true }));
        }
      });
    });
    var gStarted = false;
    gform.addEventListener("focusin", function (e) {
      if (gStarted || e.target.name === "plan") return;
      gStarted = true;
      track("form_start", { form_id: gform.dataset.formId, language: doc.lang });
    });
    gform.addEventListener("submit", function () {
      var pick = gPick();
      if (!pick || gform.dataset.payments !== "on") return;  // request mode: generate_lead fires on the thank-you page
      track("begin_checkout", { form_id: gform.dataset.formId, language: doc.lang, value: Number(pick.dataset.price),
        currency: "USD", items: [gItem(pick)] });
    });
    if (gform.dataset.formErrors) {
      // The page came back with errors: go to the first one and put the cursor in it, no hunting for it.
      var gBad = gform.querySelector(".errorlist, .form-alert");
      if (gBad) {
        var gField = gBad.closest(".field") || gBad;
        gField.scrollIntoView({ block: "center" });
        var gInput = gField.querySelector("input:not([type=hidden])");
        if (gInput) gInput.focus({ preventScroll: true });
      }
      track("lead_form_error", { form_id: gform.dataset.formId, error_fields: gform.dataset.formErrors.slice(0, 100) });
    }
  }
  var signupData = document.getElementById("signup-event");
  if (signupData) {
    try { track("sign_up", JSON.parse(signupData.textContent)); } catch (err) { /* ignore */ }
  }

  /* ---------- Multi-step application form (funnel) ---------- */
  var form = document.querySelector("[data-steps]");
  if (!form) return;
  ATTR.forEach(function (k) {
    var input = form.querySelector('[name="' + k + '"]');
    if (input && !input.value) input.value = params.get(k) || stored[k] || "";
  });
  var src = form.querySelector('[name="source_page"]');
  if (src && !src.value) src.value = stored.landing || document.referrer || location.pathname;

  var steps = Array.prototype.slice.call(form.querySelectorAll(".fstep"));
  var STEP_NAMES = ["sektor", "hedef", "butce", "icerik_zamanlama", "iletisim"];
  var bars = form.querySelectorAll(".progress span");
  var current = 0;
  var started = false;
  var seenSteps = {};
  var firstError = form.querySelector(".fstep .errorlist");
  if (firstError) current = steps.indexOf(firstError.closest(".fstep"));
  if (form.dataset.formErrors) {
    track("lead_form_error", { form_id: "basvuru", error_fields: form.dataset.formErrors.slice(0, 100) });
  }

  function answer(name) {
    var el = form.querySelector('input[name="' + name + '"]:checked');
    return el ? el.value : undefined;
  }

  function show(i) {
    current = Math.max(0, Math.min(i, steps.length - 1));
    steps.forEach(function (s, idx) { s.classList.toggle("is-active", idx === current); });
    bars.forEach(function (b, idx) { b.classList.toggle("is-done", idx <= current); });
    var budgetWarn = form.querySelector("[data-budget-warn]");
    if (budgetWarn) budgetWarn.hidden = answer("budget") !== "lt50";
    if (current > 0 && !seenSteps[current]) {
      seenSteps[current] = true;
      track("lead_form_step", {
        form_id: "basvuru", step_number: current + 1, step_name: STEP_NAMES[current],
        lead_sector: answer("sector"), lead_goal: answer("goal"), lead_budget: answer("budget")
      });
    }
  }

  function valid(step) {
    var ok = true;
    var groups = {};
    step.querySelectorAll("input, select, textarea").forEach(function (el) {
      if (el.type === "radio") { groups[el.name] = true; return; }
      if (!el.checkValidity()) { ok = false; el.reportValidity(); }
    });
    Object.keys(groups).forEach(function (name) {
      if (!step.querySelector('input[name="' + name + '"]:checked')) {
        ok = false;
        var first = step.querySelector('input[name="' + name + '"]');
        if (first) { first.setCustomValidity("Lütfen bir seçenek belirleyin."); first.reportValidity(); first.setCustomValidity(""); }
      }
    });
    return ok;
  }

  form.addEventListener("click", function (e) {
    var next = e.target.closest("[data-next]");
    var prev = e.target.closest("[data-prev]");
    if (next) { e.preventDefault(); if (valid(steps[current])) { show(current + 1); form.scrollIntoView({ behavior: "smooth", block: "start" }); } }
    if (prev) { e.preventDefault(); show(current - 1); }
  });

  form.addEventListener("change", function (e) {
    if (!started) {
      started = true;
      track("lead_form_start", { form_id: "basvuru", package: form.querySelector('[name="package"]').value || "none" });
    }
    if (e.target.type !== "radio") return;
    show(current);
    // Auto-advance on single-question steps (not on the low-budget warning)
    var step = steps[current];
    var names = {};
    step.querySelectorAll('input[type="radio"]').forEach(function (r) { names[r.name] = true; });
    var keys = Object.keys(names);
    if (keys.length === 1 && step.querySelector('input[name="' + keys[0] + '"]:checked') && e.target.value !== "lt50") {
      setTimeout(function () { show(current + 1); }, 260);
    }
  });

  form.addEventListener("submit", function () {
    track("lead_form_submit", { form_id: "basvuru", lead_budget: answer("budget"), lead_sector: answer("sector") });
    var btn = form.querySelector('[type="submit"]');
    if (btn) { btn.disabled = true; btn.textContent = "Gönderiliyor…"; }
  });

  show(current);
})();
