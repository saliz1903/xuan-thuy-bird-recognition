// Shared Recognition UI logic for both homepage and /nhandien
// Expects the page to include recognition markup with these IDs:
// login-notice, upload-area, upload-box, file-input, image-preview, preview-img,
// btn-remove, btn-identify, results, result-card, bird-detail-modal, bird-detail-content,
// report-modal, report-content, btn-report-submit, toast
// Also expects window.__SESSION_USER_ID__ (number|null) set by the template.

(function () {
    'use strict';

    // Keep last uploaded image (data URL) for modal comparison
    window._uploadedImageDataUrl = null;

    let toastTimer = null;
    function showToast(type, message) {
        const toast = document.getElementById('toast');
        if (!toast) return;
        toast.className = `toast ${type || 'info'}`;
        toast.textContent = message || '';
        toast.style.display = 'block';
        clearTimeout(toastTimer);
        toastTimer = setTimeout(() => {
            toast.style.display = 'none';
        }, 3500);
    }

    // Expose globally (used by inline onclick)
    window.showToast = showToast;

    function closeBirdDetail() {
        const modal = document.getElementById('bird-detail-modal');
        if (modal) modal.style.display = 'none';
        document.body.style.overflow = 'auto';
    }

    function showBirdDetail(birdData) {
        const modal = document.getElementById('bird-detail-modal');
        const content = document.getElementById('bird-detail-content');
        if (!modal || !content) return;

        content.innerHTML = `
            <div class="bird-detail-header">
                <div class="bird-images-comparison">
                    <div class="comparison-item">
                        <h4>Ảnh bạn tải lên</h4>
                        <div class="bird-detail-image">
                            <img src="${birdData.uploadedImage || ''}" alt="Ảnh upload">
                        </div>
                    </div>
                    <div class="comparison-arrow">➜</div>
                    <div class="comparison-item">
                        <h4>Ảnh chuẩn: ${birdData.name_vi || ''}</h4>
                        <div class="bird-detail-image">
                            <img src="${birdData.image || ''}" alt="${birdData.name_vi || ''}" onerror="this.src='/static/images/logo/logo.jpg'">
                        </div>
                    </div>
                </div>
                <div class="bird-detail-info">
                    <h2 class="bird-name">${birdData.name_vi || ''}</h2>
                    <p class="bird-names-detail">
                        <strong>English:</strong> ${birdData.name_en || ''}<br>
                        <strong>Scientific:</strong> <em>${birdData.name_sci || ''}</em>
                    </p>
                    <div class="bird-badges">
                        <span class="badge badge-rarity">📊 ${birdData.rarity_level || ''}</span>
                        <span class="badge badge-status">🛡️ ${birdData.conservation_status || ''}</span>
                    </div>
                </div>
            </div>

            <div class="bird-detail-body">
                <div class="detail-section">
                    <h3>📋 Thông tin tổng quan</h3>
                    <p>${birdData.description || ''}</p>
                </div>

                <div class="detail-section">
                    <h3>🔍 Đặc điểm nhận dạng</h3>
                    <p>${birdData.characteristics || ''}</p>
                </div>

                <div class="detail-grid">
                    <div class="detail-item">
                        <div class="detail-label">📍 Khu vực</div>
                        <div class="detail-value">${birdData.region || ''}</div>
                    </div>
                    <div class="detail-item">
                        <div class="detail-label">📅 Mùa xuất hiện</div>
                        <div class="detail-value">${birdData.season || ''}</div>
                    </div>
                </div>

                <div class="detail-section recognition-info">
                    <h3>🎯 Kết quả nhận diện</h3>
                    <div class="confidence-display">
                        <span class="confidence-text">Độ chính xác:</span>
                        <span class="confidence-percent">${birdData.confidence || 0}%</span>
                    </div>
                    <div class="progress-bar-large">
                        <div class="progress-fill-large" style="width: ${birdData.confidence || 0}%"></div>
                    </div>
                </div>
            </div>
        `;

        modal.style.display = 'flex';
        document.body.style.overflow = 'hidden';
    }

    function showBirdDetailById(birdId, confidence) {
        fetch(`/api/birds/${birdId}`)
            .then(async (res) => {
                const data = await res.json().catch(() => null);
                if (!res.ok || !data || !data.success) {
                    throw new Error((data && data.message) ? data.message : 'Không lấy được chi tiết loài chim');
                }
                return data.bird;
            })
            .then((bird) => {
                showBirdDetail({
                    ...bird,
                    uploadedImage: window._uploadedImageDataUrl,
                    confidence: confidence
                });
            })
            .catch((err) => {
                showToast('error', err.message || 'Không lấy được chi tiết loài chim');
            });
    }

    function saveRecognitionResult(resultId) {
        fetch(`/api/recognition/save/${resultId}`, { method: 'POST' })
            .then(async (res) => {
                const data = await res.json().catch(() => null);
                if (!data) throw new Error('Lưu thất bại');
                if (!res.ok) throw new Error(data.message || 'Lưu thất bại');
                showToast('success', data.message || 'Đã lưu kết quả');
            })
            .catch((err) => showToast('error', err.message || 'Lưu thất bại'));
    }

    let reportingResultId = null;

    function openReportModal(resultId) {
        reportingResultId = resultId;
        const modal = document.getElementById('report-modal');
        const textarea = document.getElementById('report-content');
        if (textarea) textarea.value = '';
        if (modal) {
            modal.style.display = 'flex';
            document.body.style.overflow = 'hidden';
        }
    }

    function closeReportModal() {
        const modal = document.getElementById('report-modal');
        if (modal) modal.style.display = 'none';
        document.body.style.overflow = 'auto';
        reportingResultId = null;
    }

    function submitReport() {
        const resultId = reportingResultId;
        const textarea = document.getElementById('report-content');
        const submitBtn = document.getElementById('btn-report-submit');

        const content = textarea ? (textarea.value || '').trim() : '';
        if (!resultId) {
            showToast('error', 'Không xác định được kết quả để báo cáo');
            return;
        }
        if (!content) {
            showToast('info', 'Vui lòng nhập nội dung báo cáo');
            return;
        }

        if (submitBtn) submitBtn.disabled = true;

        fetch('/api/recognition/report', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ result_id: resultId, report_content: content })
        })
            .then(async (res) => {
                const data = await res.json().catch(() => null);
                if (!data) throw new Error('Gửi báo cáo thất bại');
                if (!res.ok) throw new Error(data.message || 'Gửi báo cáo thất bại');
                if (!data.success) throw new Error(data.message || 'Gửi báo cáo thất bại');
                showToast('success', data.message || 'Đã gửi báo cáo');
                closeReportModal();
            })
            .catch((err) => showToast('error', err.message || 'Gửi báo cáo thất bại'))
            .finally(() => {
                if (submitBtn) submitBtn.disabled = false;
            });
    }

    // Expose globally
    window.showBirdDetail = showBirdDetail;
    window.showBirdDetailById = showBirdDetailById;
    window.closeBirdDetail = closeBirdDetail;
    window.saveRecognitionResult = saveRecognitionResult;
    window.openReportModal = openReportModal;
    window.closeReportModal = closeReportModal;
    window.submitReport = submitReport;

    function initRecognitionUI() {
        const loginNotice = document.getElementById('login-notice');
        const uploadArea = document.getElementById('upload-area');

        // If the page doesn't have recognition markup, do nothing.
        if (!loginNotice || !uploadArea) return;

        // On homepage: open auth modal instead of navigating away.
        const openLoginBtn = document.getElementById('homeRecognitionOpenLogin');
        const openRegisterBtn = document.getElementById('homeRecognitionOpenRegister');

        const triggerClick = (el) => {
            if (!el) return false;
            el.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
            return true;
        };

        if (openLoginBtn) {
            openLoginBtn.addEventListener('click', (e) => {
                e.preventDefault();
                const modal = document.getElementById('auth-modal');
                const navLogin = document.querySelector('a.login');
                if (modal && navLogin) {
                    if (!triggerClick(navLogin)) {
                        if (typeof window.openAuthModal === 'function') {
                            window.openAuthModal('login');
                        } else {
                            window.location.href = '/?auth=login';
                        }
                    }
                } else {
                    if (typeof window.openAuthModal === 'function') {
                        window.openAuthModal('login');
                    } else {
                        window.location.href = '/?auth=login';
                    }
                }
            });
        }

        if (openRegisterBtn) {
            openRegisterBtn.addEventListener('click', (e) => {
                e.preventDefault();
                const modal = document.getElementById('auth-modal');
                const navSignup = document.querySelector('a.signup');
                if (modal && navSignup) {
                    if (!triggerClick(navSignup)) window.location.href = '/auth/register';
                } else {
                    window.location.href = '/auth/register';
                }
            });
        }

        const sessionUserId = (typeof window.__SESSION_USER_ID__ !== 'undefined') ? window.__SESSION_USER_ID__ : null;
        const isUserLoggedIn = !!sessionUserId;

        if (!isUserLoggedIn) {
            loginNotice.style.display = 'flex';
            uploadArea.style.display = 'none';
            return;
        }

        loginNotice.style.display = 'none';
        uploadArea.style.display = 'block';

        const uploadBox = document.getElementById('upload-box');
        const fileInput = document.getElementById('file-input');
        const imagePreview = document.getElementById('image-preview');
        const previewImg = document.getElementById('preview-img');
        const btnRemove = document.getElementById('btn-remove');
        const btnIdentify = document.getElementById('btn-identify');
        const results = document.getElementById('results');

        if (!uploadBox || !fileInput || !imagePreview || !previewImg || !btnRemove || !btnIdentify || !results) {
            return;
        }

        uploadBox.addEventListener('click', () => fileInput.click());

        fileInput.addEventListener('change', (e) => {
            const file = e.target.files && e.target.files[0];
            if (file) handleFile(file);
        });

        uploadBox.addEventListener('dragover', (e) => {
            e.preventDefault();
            uploadBox.style.borderColor = '#38a169';
            uploadBox.style.background = '#f0fff4';
        });

        uploadBox.addEventListener('dragleave', () => {
            uploadBox.style.borderColor = '#cbd5e0';
            uploadBox.style.background = '#f7fafc';
        });

        uploadBox.addEventListener('drop', (e) => {
            e.preventDefault();
            uploadBox.style.borderColor = '#cbd5e0';
            uploadBox.style.background = '#f7fafc';

            const file = e.dataTransfer.files && e.dataTransfer.files[0];
            if (file && file.type && file.type.startsWith('image/')) {
                handleFile(file);
            }
        });

        function handleFile(file) {
            if (file.size > 5 * 1024 * 1024) {
                showToast('error', 'Kích thước file quá lớn! Vui lòng chọn ảnh dưới 5MB.');
                return;
            }

            const reader = new FileReader();
            reader.onload = (evt) => {
                const dataUrl = evt.target && evt.target.result ? evt.target.result : '';
                previewImg.src = dataUrl;
                window._uploadedImageDataUrl = dataUrl;
                uploadBox.style.display = 'none';
                imagePreview.style.display = 'block';
                btnIdentify.style.display = 'block';
                results.style.display = 'none';
            };
            reader.readAsDataURL(file);
        }

        btnRemove.addEventListener('click', () => {
            fileInput.value = '';
            uploadBox.style.display = 'flex';
            imagePreview.style.display = 'none';
            btnIdentify.style.display = 'none';
            results.style.display = 'none';
        });

        btnIdentify.addEventListener('click', () => {
            btnIdentify.innerHTML = '<span class="btn-icon">⏳</span> Đang nhận diện...';
            btnIdentify.disabled = true;

            const file = fileInput.files && fileInput.files[0];
            if (!file) {
                showToast('info', 'Vui lòng chọn ảnh trước khi nhận diện.');
                btnIdentify.innerHTML = '<span class="btn-icon">🔍</span> Nhận diện ngay';
                btnIdentify.disabled = false;
                return;
            }

            const formData = new FormData();
            formData.append('image', file);

            fetch('/api/recognition/recognize', {
                method: 'POST',
                body: formData
            })
                .then(async (res) => {
                    const data = await res.json().catch(() => null);
                    if (res.status === 401) {
                        throw new Error('Vui lòng đăng nhập tài khoản user để nhận diện.');
                    }
                    if (!res.ok) {
                        const msg = data && data.message ? data.message : 'Nhận diện thất bại.';
                        throw new Error(msg);
                    }
                    return data;
                })
                .then((data) => {
                    btnIdentify.innerHTML = '<span class="btn-icon">🔍</span> Nhận diện ngay';
                    btnIdentify.disabled = false;
                    results.style.display = 'block';

                    const card = document.getElementById('result-card');
                    const status = data.status;
                    const result = data.result;

                    if (!card) return;

                    if (!data.success) {
                        card.innerHTML = `<div class="result-info"><h5>⚠️ ${data.message || 'Không thể nhận diện'}</h5></div>`;
                        return;
                    }

                    if (status === 'recognized' && result && result.top1) {
                        const top1 = result.top1;
                        const bird = top1.bird;
                        const conf = top1.confidence;
                        const resultId = result.result_id;

                        if (bird) {
                            const safeBirdJson = JSON.stringify(bird).replace(/"/g, '&quot;');
                            card.innerHTML = `
                                <div class="result-info">
                                    <h5>🐦 ${bird.name_vi || 'Kết quả nhận diện'}</h5>
                                    <p class="result-names">
                                        <strong>Tiếng Anh:</strong> ${bird.name_en || ''}<br>
                                        <strong>Khoa học:</strong> <em>${bird.name_sci || ''}</em>
                                    </p>
                                    <div class="confidence-bar">
                                        <div class="confidence-label">Độ tin cậy:</div>
                                        <div class="confidence-value">${conf}%</div>
                                        <div class="progress-bar">
                                            <div class="progress-fill" style="width: ${conf}%"></div>
                                        </div>
                                    </div>
                                </div>
                                <div class="result-actions">
                                    <button class="btn-secondary" onclick="showBirdDetail({ ...${safeBirdJson}, uploadedImage: window._uploadedImageDataUrl, confidence: ${conf} })">📖 Xem chi tiết</button>
                                    <button class="btn-secondary" onclick="openReportModal(${resultId})">⚠️ Báo cáo sai</button>
                                    <button class="btn-secondary" onclick="saveRecognitionResult(${resultId})">💾 Lưu kết quả</button>
                                </div>
                            `;
                        } else {
                            card.innerHTML = `
                                <div class="result-info">
                                    <h5>🐦 ${top1.label || 'Kết quả nhận diện'}</h5>
                                    <div class="confidence-bar">
                                        <div class="confidence-label">Độ tin cậy:</div>
                                        <div class="confidence-value">${conf}%</div>
                                        <div class="progress-bar">
                                            <div class="progress-fill" style="width: ${conf}%"></div>
                                        </div>
                                    </div>
                                    <p class="result-names">${data.message || ''}</p>
                                </div>
                                <div class="result-actions">
                                    <button class="btn-secondary" onclick="openReportModal(${resultId})">⚠️ Báo cáo sai</button>
                                    <button class="btn-secondary" onclick="saveRecognitionResult(${resultId})">💾 Lưu kết quả</button>
                                </div>
                            `;
                        }
                        return;
                    }

                    const top5 = (result && result.top5) ? result.top5 : [];
                    const listHtml = top5.length
                        ? `<ol style="margin: 8px 0 0 18px;">${top5.map(p => {
                            const birdObj = p.bird;
                            const name = (birdObj && (birdObj.name_vi || birdObj.name_en || birdObj.name_sci))
                                ? `${birdObj.name_vi || ''}${birdObj.name_en ? ` (${birdObj.name_en})` : ''}${birdObj.name_sci ? ` — <em>${birdObj.name_sci}</em>` : ''}`
                                : (p.label || '');
                            const detailBtn = (birdObj && birdObj.id)
                                ? ` <button class=\"btn-secondary\" style=\"margin-left:8px; padding:6px 10px;\" onclick=\"showBirdDetailById(${birdObj.id}, ${p.confidence})\">📖 Xem chi tiết</button>`
                                : '';
                            return `<li>${name} — ${p.confidence}%${detailBtn}</li>`;
                        }).join('')}</ol>`
                        : '';

                    card.innerHTML = `
                        <div class="result-info">
                            <h5>⚠️ ${data.message || 'Kết quả nhận diện'}</h5>
                            ${listHtml}
                        </div>
                    `;
                })
                .catch((err) => {
                    btnIdentify.innerHTML = '<span class="btn-icon">🔍</span> Nhận diện ngay';
                    btnIdentify.disabled = false;
                    results.style.display = 'block';
                    const card = document.getElementById('result-card');
                    if (card) {
                        card.innerHTML = `<div class="result-info"><h5>⚠️ ${err.message || 'Nhận diện thất bại'}</h5></div>`;
                    }
                });
        });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initRecognitionUI);
    } else {
        initRecognitionUI();
    }
})();
