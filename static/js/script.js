document.addEventListener("DOMContentLoaded", function () {
    // 1. 主题切换（支持 View Transitions API 丝滑过渡）+ Prism 同步
    const themeSwitch = document.getElementById("themeSwitch");
    const darkPrismTheme = document.getElementById("prism-dark-theme");
    const lightPrismTheme = document.getElementById("prism-light-theme");

    const sunSvg = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"></circle><path d="M12 2v2"></path><path d="M12 20v2"></path><path d="m4.93 4.93 1.41 1.41"></path><path d="m17.66 17.66 1.41 1.41"></path><path d="M2 12h2"></path><path d="M20 12h2"></path><path d="m6.34 17.66-1.41 1.41"></path><path d="m19.07 4.93-1.41 1.41"></path></svg>';
    const moonSvg = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"></path></svg>';

    function syncThemeUI(theme) {
        document.documentElement.setAttribute("data-theme", theme);
        if (themeSwitch) {
            themeSwitch.innerHTML = theme === "dark" ? sunSvg : moonSvg;
            themeSwitch.setAttribute(
                "title",
                theme === "dark" ? "切换至浅色模式" : "切换至深色模式"
            );
        }
        if (darkPrismTheme && lightPrismTheme) {
            darkPrismTheme.disabled = theme !== "dark";
            lightPrismTheme.disabled = theme === "dark";
        }
    }

    const currentTheme = document.documentElement.getAttribute("data-theme") || "light";
    syncThemeUI(currentTheme);

    if (themeSwitch) {
        themeSwitch.addEventListener("click", function () {
            const active = document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
            const next = active === "dark" ? "light" : "dark";
            const apply = function () {
                localStorage.setItem("blog-theme", next);
                syncThemeUI(next);
            };
            if (document.startViewTransition) {
                document.startViewTransition(apply);
            } else {
                apply();
            }
        });
    }

    // 2. 交错入场编排 (--stagger) + 鼠标跟随聚光灯卡片 (Spotlight) + 数字跳动
    document.querySelectorAll(".post-feed > .article-card, .sidebar-stack > .widget-card").forEach(function (el, idx) {
        el.style.setProperty("--stagger", Math.min(idx + 1, 8));
    });

    const spotlightEls = document.querySelectorAll("[data-spotlight], .widget-card, .stat-tile");
    spotlightEls.forEach(function (card) {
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

    document.querySelectorAll("[data-countup]").forEach(function (el) {
        const target = parseInt(el.getAttribute("data-countup") || "0", 10);
        if (!target || target <= 0) return;
        const duration = 520;
        const start = performance.now();
        function step(now) {
            const progress = Math.min(1, (now - start) / duration);
            const eased = 1 - Math.pow(1 - progress, 3);
            el.textContent = String(Math.round(target * eased));
            if (progress < 1) requestAnimationFrame(step);
        }
        requestAnimationFrame(step);
    });

    // 3. 快捷键 ⌘K / Ctrl+K 唤醒站内搜索 + ⌘S 快捷保存文章
    const searchInput = document.querySelector(".search-box-wrap .search-input");
    const searchKbd = document.getElementById("searchKbdHint");
    if (searchKbd && navigator.platform && navigator.platform.toLowerCase().indexOf("mac") === -1) {
        searchKbd.textContent = "Ctrl K";
    }

    document.addEventListener("keydown", function (e) {
        if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
            if (searchInput) {
                e.preventDefault();
                searchInput.focus();
                searchInput.select();
            }
        } else if (e.key === "Escape" && document.activeElement === searchInput) {
            searchInput.blur();
        } else if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "s") {
            const postForm = document.getElementById("frontendPostForm");
            const pubBtn = document.getElementById("primaryPublishBtn");
            if (postForm && pubBtn) {
                e.preventDefault();
                pubBtn.click();
            }
        }
    });

    // 4. 导航栏滚动毛玻璃阴影 + 右下角悬浮阅读进度环与返回顶部
    const siteNavbar = document.getElementById("siteNavbar");
    const scrollTopBtn = document.getElementById("scrollTopBtn");
    const scrollRingCircle = document.getElementById("scrollRingCircle");
    const progressBar = document.getElementById("readingProgressBar");
    const articleBody = document.querySelector(".prose-content");
    const circumference = 2 * Math.PI * 17; // r=17 => ~106.81

    function handleViewportScroll() {
        const scrollTop = window.scrollY || document.documentElement.scrollTop;
        const docHeight = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
        const docRatio = Math.min(1, Math.max(0, scrollTop / docHeight));

        if (siteNavbar) {
            siteNavbar.classList.toggle("is-scrolled", scrollTop > 12);
        }
        if (scrollTopBtn) {
            scrollTopBtn.classList.toggle("is-visible", scrollTop > 220);
        }
        if (scrollRingCircle) {
            scrollRingCircle.style.strokeDashoffset = String(circumference * (1 - docRatio));
        }
        if (progressBar && articleBody) {
            const rect = articleBody.getBoundingClientRect();
            const articleTop = rect.top + scrollTop;
            const totalScrollable = Math.max(1, articleBody.offsetHeight - window.innerHeight * 0.5);
            const scrolled = Math.min(Math.max(0, scrollTop - articleTop + 120), totalScrollable);
            progressBar.style.width = Math.round((scrolled / totalScrollable) * 100) + "%";
        }
    }

    window.addEventListener("scroll", handleViewportScroll, { passive: true });
    handleViewportScroll();

    if (scrollTopBtn) {
        scrollTopBtn.addEventListener("click", function () {
            window.scrollTo({ top: 0, behavior: "smooth" });
        });
    }

    // 5. 自动淡出右上角消息提示
    document.querySelectorAll(".toast-stack .alert").forEach(function (alertEl) {
        setTimeout(function () {
            if (typeof bootstrap !== "undefined" && bootstrap.Alert) {
                const instance = bootstrap.Alert.getOrCreateInstance(alertEl);
                instance.close();
            }
        }, 3800);
    });

    // 6. 自动生成文章目录 (TOC) + 正文图片点击灯箱放大 (Lightbox)
    const tocWidget = document.getElementById("tocWidget");
    const tocList = document.getElementById("tocList");
    if (tocWidget && tocList && articleBody) {
        const headings = articleBody.querySelectorAll("h2, h3");
        if (headings.length >= 2) {
            headings.forEach(function (heading, idx) {
                if (!heading.id) {
                    heading.id = "section-" + (idx + 1);
                }
                const li = document.createElement("li");
                li.className = heading.tagName.toLowerCase() === "h3" ? "toc-h3" : "toc-h2";
                const link = document.createElement("a");
                link.href = "#" + heading.id;
                link.textContent = heading.textContent.trim();
                li.appendChild(link);
                tocList.appendChild(li);
            });
            tocWidget.classList.remove("d-none");
        }
    }

    const lightbox = document.getElementById("ctLightbox");
    const lightboxImg = document.getElementById("ctLightboxImg");
    const lightboxClose = document.getElementById("ctLightboxClose");
    if (lightbox && lightboxImg) {
        document.querySelectorAll(".prose-content img, .article-cover-hero img").forEach(function (img) {
            img.addEventListener("click", function () {
                lightboxImg.src = img.src;
                lightboxImg.alt = img.alt || "";
                lightbox.hidden = false;
            });
        });
        function closeLightbox() {
            lightbox.hidden = true;
            lightboxImg.removeAttribute("src");
        }
        lightbox.addEventListener("click", closeLightbox);
        if (lightboxClose) lightboxClose.addEventListener("click", closeLightbox);
        document.addEventListener("keydown", function (e) {
            if (e.key === "Escape" && !lightbox.hidden) closeLightbox();
        });
    }

    // 7. 拖拽式图片上传与即时缩略图预览 ([data-ct-dropzone])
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

    // 8. 代码块头部（语言标签、一键复制、折叠）与 Prism 渲染
    if (articleBody) {
        articleBody.querySelectorAll("pre").forEach(function (pre) {
            pre.classList.add("line-numbers", "word-wrap");
        });

        if (typeof Prism !== "undefined") {
            Prism.highlightAll();
        }

        setTimeout(function () {
            const targets = articleBody.querySelectorAll("div.code-toolbar, pre[class*='language-']");
            targets.forEach(function (el) {
                const wrapper = el.classList.contains("code-toolbar") ? el : null;
                const pre = wrapper ? wrapper.querySelector("pre") : el;
                if (!pre || pre.closest(".code-block-container")) {
                    return;
                }

                const mountTarget = wrapper || pre;
                const header = document.createElement("div");
                header.className = "code-block-header";

                const langMatch = (pre.className || "").match(/language-(\S+)/);
                const langTag = document.createElement("span");
                langTag.className = "language-tag";
                langTag.textContent = langMatch ? langMatch[1] : "code";

                const controls = document.createElement("div");
                controls.className = "controls";

                const copyBtn = document.createElement("button");
                copyBtn.type = "button";
                copyBtn.textContent = "复制";
                copyBtn.addEventListener("click", function () {
                    const codeEl = pre.querySelector("code") || pre;
                    navigator.clipboard.writeText(codeEl.innerText).then(function () {
                        copyBtn.textContent = "已复制 ✓";
                        copyBtn.classList.add("copied");
                        setTimeout(function () {
                            copyBtn.textContent = "复制";
                            copyBtn.classList.remove("copied");
                        }, 1800);
                    });
                });

                const collapseBtn = document.createElement("button");
                collapseBtn.type = "button";
                collapseBtn.textContent = "折叠";
                collapseBtn.addEventListener("click", function () {
                    const box = pre.closest(".code-block-container");
                    if (!box) return;
                    box.classList.toggle("collapsed");
                    collapseBtn.textContent = box.classList.contains("collapsed") ? "展开" : "折叠";
                });

                controls.appendChild(copyBtn);
                controls.appendChild(collapseBtn);
                header.appendChild(langTag);
                header.appendChild(controls);

                const container = document.createElement("div");
                container.className = "code-block-container";
                mountTarget.parentNode.insertBefore(container, mountTarget);
                container.appendChild(header);
                container.appendChild(mountTarget);
            });
        }, 60);
    }

    // 9. 嵌套评论回复框平滑切换与取消回复
    const mainFormContainer = document.getElementById("main-comment-form-container");
    const mainFormMount = document.getElementById("main-comment-form-mount");
    const commentForm = document.getElementById("commentForm");
    const parentIdInput = document.getElementById("parentId");
    const commentFormTitle = document.getElementById("comment-form-title");
    const cancelReplyBtn = document.getElementById("cancelReplyBtn");

    function resetCommentForm() {
        if (!commentForm || !mainFormMount) return;
        document.querySelectorAll(".reply-form-container").forEach(function (box) {
            box.style.display = "none";
        });
        mainFormMount.appendChild(commentForm);
        if (parentIdInput) parentIdInput.value = "";
        if (commentFormTitle) commentFormTitle.textContent = "发表评论";
        if (cancelReplyBtn) cancelReplyBtn.classList.add("d-none");
        const textarea = commentForm.querySelector("textarea");
        if (textarea) {
            textarea.placeholder = "写下你的想法，理性交流、友善互动…";
        }
    }

    if (cancelReplyBtn) {
        cancelReplyBtn.addEventListener("click", function () {
            resetCommentForm();
        });
    }

    document.querySelectorAll(".reply-btn").forEach(function (btn) {
        btn.addEventListener("click", function (e) {
            e.preventDefault();
            const commentId = this.dataset.commentId;
            const username = this.dataset.username;
            const replyBox = document.getElementById("reply-form-container-" + commentId);
            if (!replyBox || !commentForm || !mainFormContainer) return;

            const alreadyOpen = replyBox.style.display === "block";
            resetCommentForm();

            if (!alreadyOpen) {
                replyBox.appendChild(commentForm);
                if (parentIdInput) parentIdInput.value = commentId;
                if (commentFormTitle) commentFormTitle.textContent = "回复 @" + username;
                if (cancelReplyBtn) cancelReplyBtn.classList.remove("d-none");
                const textarea = commentForm.querySelector("textarea");
                if (textarea) {
                    textarea.placeholder = "回复 @" + username + "…";
                    textarea.focus();
                }
                replyBox.style.display = "block";
            }
        });
    });

    if (commentForm) {
        commentForm.addEventListener("submit", function (e) {
            const submitBtn = commentForm.querySelector(".submit-btn");
            if (submitBtn && submitBtn.disabled) {
                e.preventDefault();
                return;
            }
            if (submitBtn) {
                submitBtn.disabled = true;
                submitBtn.textContent = "提交中…";
            }
        });
    }

    // 10. 个人中心只读/编辑视图切换 + Cropper.js 头像裁剪
    const displayView = document.getElementById("profile-display-view");
    const editView = document.getElementById("profile-edit-view");
    const editBtn = document.getElementById("edit-profile-btn");
    const cancelBtn = document.getElementById("cancel-edit-btn");

    if (displayView && editView && editBtn && cancelBtn) {
        editBtn.addEventListener("click", function () {
            displayView.classList.add("d-none");
            editView.classList.remove("d-none");
        });
        cancelBtn.addEventListener("click", function () {
            editView.classList.add("d-none");
            displayView.classList.remove("d-none");
        });
    }

    const modalElement = document.getElementById("cropImageModal");
    if (modalElement && typeof Cropper !== "undefined") {
        const imageInput = document.getElementById("id_image");
        const modal = new bootstrap.Modal(modalElement);
        const imageToCrop = document.getElementById("imageToCrop");
        const cropButton = document.getElementById("crop-button");
        const imagePreview = document.getElementById("image-preview");
        let cropper = null;

        if (imageInput) {
            imageInput.addEventListener("change", function (e) {
                const files = e.target.files;
                if (!files || !files.length) return;
                const reader = new FileReader();
                reader.onload = function (ev) {
                    imageToCrop.src = ev.target.result;
                    imageToCrop.onload = function () {
                        modal.show();
                    };
                };
                reader.readAsDataURL(files[0]);
            });
        }

        modalElement.addEventListener("shown.bs.modal", function () {
            cropButton.disabled = true;
            if (cropper) {
                cropper.destroy();
            }
            cropper = new Cropper(imageToCrop, {
                aspectRatio: 1,
                viewMode: 1,
                dragMode: "move",
                background: false,
                autoCropArea: 0.85,
                ready: function () {
                    cropButton.disabled = false;
                },
            });
        });

        modalElement.addEventListener("hidden.bs.modal", function () {
            if (cropper) {
                cropper.destroy();
                cropper = null;
            }
        });

        cropButton.addEventListener("click", function () {
            if (!cropper) return;
            const canvas = cropper.getCroppedCanvas({ width: 300, height: 300 });
            if (!canvas) return;

            if (imagePreview) {
                imagePreview.src = canvas.toDataURL("image/jpeg", 0.92);
            }
            canvas.toBlob(function (blob) {
                if (!blob || !imageInput) return;
                const newFile = new File([blob], "cropped_avatar.jpg", { type: "image/jpeg" });
                const dataTransfer = new DataTransfer();
                dataTransfer.items.add(newFile);
                imageInput.files = dataTransfer.files;
                modal.hide();
            }, "image/jpeg", 0.92);
        });
    }
});
