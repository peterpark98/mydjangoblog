(function () {
    document.addEventListener("DOMContentLoaded", function () {
        const isMac = navigator.platform && navigator.platform.toLowerCase().indexOf("mac") !== -1;

        // 1. Update platform-aware shortcut hints
        document.querySelectorAll("[data-adm-save-kbd]").forEach(function (el) {
            el.textContent = (isMac ? "⌘S" : "Ctrl+S") + " 保存";
        });
        document.querySelectorAll("[data-adm-search-kbd]").forEach(function (el) {
            el.textContent = isMac ? "⌘K" : "Ctrl K";
        });

        // 2. Staggered spring entrance choreography
        document.querySelectorAll(".adm-kpi-card, .adm-panel, .adm-editor-main > fieldset, .adm-editor-aside > fieldset").forEach(function (el, idx) {
            el.style.setProperty("--stagger", Math.min(idx + 1, 8));
        });

        // 3. Cursor-tracking spotlight reflection on cards & panels
        const spotlightCards = document.querySelectorAll(".adm-hero-banner, .adm-kpi-card, .adm-panel, .adm-changelist-card");
        spotlightCards.forEach(function (card) {
            let rafId = null;
            card.addEventListener("mousemove", function (e) {
                if (rafId) return;
                rafId = requestAnimationFrame(function () {
                    const rect = card.getBoundingClientRect();
                    card.style.setProperty("--mouse-x", Math.round(e.clientX - rect.left) + "px");
                    card.style.setProperty("--mouse-y", Math.round(e.clientY - rect.top) + "px");
                    rafId = null;
                });
            }, { passive: true });
        });

        // 4. Smooth KPI count-up on Admin Dashboard
        document.querySelectorAll(".adm-kpi-value").forEach(function (el) {
            const raw = (el.textContent || "").trim();
            const target = parseInt(raw, 10);
            if (isNaN(target) || target <= 0) return;
            const duration = 520;
            const start = performance.now();
            function tick(now) {
                const progress = Math.min(1, (now - start) / duration);
                const eased = 1 - Math.pow(1 - progress, 3);
                el.textContent = String(Math.round(target * eased));
                if (progress < 1) requestAnimationFrame(tick);
            }
            requestAnimationFrame(tick);
        });

        // 5. Interactive Drag-and-Drop + Live Image Thumbnail Preview ([data-ct-dropzone])
        document.querySelectorAll("[data-ct-dropzone]").forEach(function (zone) {
            const area = zone.querySelector("[data-ct-drop-area]");
            const input = zone.querySelector('input[type="file"]');
            const liveWrap = zone.querySelector("[data-ct-live-preview]");
            const liveImg = zone.querySelector("[data-ct-live-img]");
            const filenameEl = zone.querySelector("[data-ct-filename]");
            if (!area || !input) return;

            function renderPreview(file) {
                if (!file || !liveWrap || !filenameEl) return;
                filenameEl.textContent = file.name + " (" + Math.max(1, Math.round(file.size / 1024)) + " KB)";
                if (liveImg && file.type && file.type.startsWith("image/")) {
                    const reader = new FileReader();
                    reader.onload = function (ev) {
                        liveImg.src = ev.target.result;
                        liveImg.style.display = "block";
                    };
                    reader.readAsDataURL(file);
                } else if (liveImg) {
                    liveImg.style.display = "none";
                }
                liveWrap.hidden = false;
            }

            input.addEventListener("change", function () {
                if (input.files && input.files[0]) {
                    renderPreview(input.files[0]);
                }
            });

            ["dragenter", "dragover"].forEach(function (evt) {
                area.addEventListener(evt, function (e) {
                    e.preventDefault();
                    e.stopPropagation();
                    area.classList.add("is-dragover");
                });
            });

            ["dragleave", "drop"].forEach(function (evt) {
                area.addEventListener(evt, function (e) {
                    e.preventDefault();
                    e.stopPropagation();
                    area.classList.remove("is-dragover");
                });
            });

            area.addEventListener("drop", function (e) {
                const files = e.dataTransfer && e.dataTransfer.files;
                if (files && files.length) {
                    try {
                        const dt = new DataTransfer();
                        dt.items.add(files[0]);
                        input.files = dt.files;
                        renderPreview(files[0]);
                    } catch (err) {}
                }
            });
        });

        // 6. Global Admin Shortcuts: ⌘S / Ctrl+S Save & ⌘K / Ctrl+K Search
        document.addEventListener("keydown", function (e) {
            if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "s") {
                const saveBtn =
                    document.querySelector('.submit-row button[name="_continue"]') ||
                    document.querySelector('.submit-row button[name="_save"]') ||
                    document.querySelector('.submit-row input[name="_save"]');
                if (saveBtn) {
                    e.preventDefault();
                    saveBtn.click();
                }
            } else if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
                const targetInput = document.getElementById("searchbar") || document.getElementById("nav-filter");
                if (targetInput) {
                    e.preventDefault();
                    targetInput.focus();
                    targetInput.select();
                }
            }
        });

        // 7. Scroll-aware top header shadow
        const headerEl = document.getElementById("header");
        if (headerEl) {
            window.addEventListener("scroll", function () {
                headerEl.classList.toggle("is-scrolled", (window.scrollY || 0) > 8);
            }, { passive: true });
        }
    });
})();
