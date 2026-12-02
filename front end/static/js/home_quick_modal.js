/**
 * Home quick access modal (template phụ)
 * - Opens a modal and renders either:
 *   - Birds list (from /api/birds)
 *   - Stats charts (from /api/statistics/*)
 */

(function () {
    const API_BASE_URL = window.location.origin;
    const PER_PAGE = 20;

    function byId(id) {
        return document.getElementById(id);
    }

    function escapeHtml(str) {
        return String(str)
            .replaceAll('&', '&amp;')
            .replaceAll('<', '&lt;')
            .replaceAll('>', '&gt;')
            .replaceAll('"', '&quot;')
            .replaceAll("'", '&#039;');
    }

    function setState({ loading, empty, subtitle }) {
        const loadingEl = byId('home-quick-loading');
        const emptyEl = byId('home-quick-empty');
        const subtitleEl = byId('home-quick-subtitle');

        if (loadingEl) loadingEl.style.display = loading ? 'block' : 'none';
        if (emptyEl) emptyEl.style.display = empty ? 'block' : 'none';
        if (subtitleEl && typeof subtitle === 'string') subtitleEl.textContent = subtitle;
    }

    function showView(view) {
        const birds = byId('home-quick-birds');
        const stats = byId('home-quick-stats');
        if (birds) birds.style.display = view === 'birds' ? 'block' : 'none';
        if (stats) stats.style.display = view === 'stats' ? 'block' : 'none';
    }

    function openQuickModal(title, subtitle) {
        const modal = byId('home-quick-modal');
        const titleEl = byId('home-quick-title');
        if (!modal) return;

        if (titleEl && title) titleEl.textContent = title;
        setState({ loading: false, empty: false, subtitle: subtitle || '' });

        modal.style.display = 'none';
        modal.setAttribute('aria-hidden', 'true');
    }

    function showModal(title, subtitle) {
        const modal = byId('home-quick-modal');
        const titleEl = byId('home-quick-title');

        if (!modal) return;
        if (titleEl && title) titleEl.textContent = title;
        setState({ loading: false, empty: false, subtitle: subtitle || '' });

        modal.style.display = 'block';
        modal.setAttribute('aria-hidden', 'false');
    }

    function closeQuickModal() {
        const modal = byId('home-quick-modal');
        if (!modal) return;
        modal.style.display = 'none';
        modal.setAttribute('aria-hidden', 'true');
    }

    // -------------------------
    // Birds list
    // -------------------------
    let birdsPage = 1;
    let birdsTotalPages = 1;

    function renderBirdItems(birds) {
        const resultsEl = byId('home-quick-birds-results');
        if (!resultsEl) return;

        const items = (birds || []).map((b) => {
            const nameVi = escapeHtml(b.name_vi || '');
            const nameEn = escapeHtml(b.name_en || '');
            const nameSci = escapeHtml(b.name_sci || '');
            const image = escapeHtml(b.image || '');
            const conservation = escapeHtml(b.conservation_status || '');
            const rarity = escapeHtml(b.rarity_level || '');

            return `
                <div class="home-search-item">
                    <div class="home-search-thumb">
                        ${image ? `<img src="${image}" alt="${nameVi}">` : `<div class="home-search-thumb--empty"></div>`}
                    </div>
                    <div class="home-search-meta">
                        <div class="home-search-title">${nameVi}</div>
                        <div class="home-search-sub">${nameEn}${nameSci ? ` • <em>${nameSci}</em>` : ''}</div>
                        <div class="home-search-tags">
                            ${conservation ? `<span class="tag">${conservation}</span>` : ''}
                            ${rarity ? `<span class="tag">${rarity}</span>` : ''}
                        </div>
                    </div>
                </div>
            `;
        }).join('');

        resultsEl.innerHTML = items;
    }

    function updateBirdPagination() {
        const pageEl = byId('home-quick-page');
        const prevBtn = byId('home-quick-prev');
        const nextBtn = byId('home-quick-next');

        if (pageEl) pageEl.textContent = `Trang ${birdsPage} / ${birdsTotalPages}`;
        if (prevBtn) prevBtn.disabled = birdsPage <= 1;
        if (nextBtn) nextBtn.disabled = birdsPage >= birdsTotalPages;
    }

    async function loadBirdsList(page) {
        birdsPage = page;
        showView('birds');
        showModal('Danh sách loài', `Hiển thị ${PER_PAGE} loài mỗi trang`);
        setState({ loading: true, empty: false, subtitle: `Hiển thị ${PER_PAGE} loài mỗi trang` });

        try {
            const params = new URLSearchParams({ page: String(page), per_page: String(PER_PAGE) });
            const res = await fetch(`${API_BASE_URL}/api/birds/?${params.toString()}`);
            const data = await res.json();

            const birds = data?.success ? (data.birds || []) : [];
            birdsTotalPages = data?.pages || 1;
            updateBirdPagination();

            if (!birds.length) {
                setState({ loading: false, empty: true, subtitle: `Hiển thị ${PER_PAGE} loài mỗi trang` });
                renderBirdItems([]);
                return;
            }

            setState({ loading: false, empty: false, subtitle: `Hiển thị ${PER_PAGE} loài mỗi trang` });
            renderBirdItems(birds);
        } catch {
            birdsTotalPages = 1;
            updateBirdPagination();
            setState({ loading: false, empty: true, subtitle: `Hiển thị ${PER_PAGE} loài mỗi trang` });
        }
    }

    // -------------------------
    // Stats
    // -------------------------
    let chartJsLoaded = false;
    let statsCharts = [];

    function destroyStatsCharts() {
        statsCharts.forEach((c) => {
            try { c.destroy(); } catch { /* noop */ }
        });
        statsCharts = [];
    }

    function loadChartJs() {
        return new Promise((resolve, reject) => {
            if (chartJsLoaded && window.Chart) return resolve();
            const existing = document.querySelector('script[data-chartjs="1"]');
            if (existing) {
                existing.addEventListener('load', () => resolve());
                existing.addEventListener('error', () => reject());
                return;
            }

            const s = document.createElement('script');
            s.src = 'https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js';
            s.async = true;
            s.setAttribute('data-chartjs', '1');
            s.onload = () => {
                chartJsLoaded = true;
                resolve();
            };
            s.onerror = () => reject();
            document.head.appendChild(s);
        });
    }

    function renderStatsMetrics(overview) {
        const wrap = byId('home-quick-stats-metrics');
        if (!wrap) return;

        const stats = overview?.statistics || {};
        const species = stats.total_species ?? 'N/A';
        const users = stats.total_users ?? 'N/A';
        const uploads = stats.total_recognitions ?? 'N/A';
        const endangered = stats.endangered_species ?? 'N/A';

        wrap.innerHTML = `
            <div class="stat-card"><div class="stat-label">Tổng số loài</div><div class="stat-value">${escapeHtml(species)}</div></div>
            <div class="stat-card"><div class="stat-label">Người dùng</div><div class="stat-value">${escapeHtml(users)}</div></div>
            <div class="stat-card"><div class="stat-label">Lượt nhận diện</div><div class="stat-value">${escapeHtml(uploads)}</div></div>
            <div class="stat-card"><div class="stat-label">Loài sách đỏ</div><div class="stat-value">${escapeHtml(endangered)}</div></div>
        `;
    }

    async function loadStats() {
        showView('stats');
        showModal('Thống kê', 'Tổng hợp hệ thống');
        setState({ loading: true, empty: false, subtitle: 'Tổng hợp hệ thống' });

        try {
            await loadChartJs();
            destroyStatsCharts();

            const [overviewRes, summaryRes, topRes, timeRes] = await Promise.all([
                fetch(`${API_BASE_URL}/api/statistics/overview`).then((r) => r.json()),
                fetch(`${API_BASE_URL}/api/statistics/recognition-summary`).then((r) => r.json()),
                fetch(`${API_BASE_URL}/api/statistics/recognition-by-species?limit=10`).then((r) => r.json()),
                fetch(`${API_BASE_URL}/api/statistics/recognition-by-time?days=30`).then((r) => r.json()),
            ]);

            renderStatsMetrics(overviewRes);

            const summary = summaryRes?.statistics || {};
            const confidenceCtx = byId('homeQuickChartConfidence')?.getContext('2d');
            const topCtx = byId('homeQuickChartTopSpecies')?.getContext('2d');
            const timeCtx = byId('homeQuickChartByTime')?.getContext('2d');

            if (confidenceCtx) {
                statsCharts.push(new window.Chart(confidenceCtx, {
                    type: 'doughnut',
                    data: {
                        labels: ['Nhận diện tốt', 'Độ tin cậy thấp', 'Không nhận diện'],
                        datasets: [{
                            data: [
                                summary.recognized_count || 0,
                                summary.low_confidence_count || 0,
                                summary.unrecognized_count || 0
                            ]
                        }]
                    },
                    options: { responsive: true, maintainAspectRatio: false }
                }));
                byId('homeQuickChartConfidence').parentElement.style.height = '210px';
            }

            if (topCtx) {
                const items = topRes?.data || [];
                statsCharts.push(new window.Chart(topCtx, {
                    type: 'bar',
                    data: {
                        labels: items.map((x) => x.name_vi || ''),
                        datasets: [{ label: 'Lượt nhận diện', data: items.map((x) => x.recognition_count || 0) }]
                    },
                    options: { responsive: true, maintainAspectRatio: false }
                }));
                byId('homeQuickChartTopSpecies').parentElement.style.height = '240px';
            }

            if (timeCtx) {
                const points = timeRes?.data || [];
                statsCharts.push(new window.Chart(timeCtx, {
                    type: 'line',
                    data: {
                        labels: points.map((p) => p.date),
                        datasets: [{ label: 'Lượt nhận diện', data: points.map((p) => p.count || 0), tension: 0.25 }]
                    },
                    options: { responsive: true, maintainAspectRatio: false }
                }));
                byId('homeQuickChartByTime').parentElement.style.height = '210px';
            }

            setState({ loading: false, empty: false, subtitle: 'Tổng hợp hệ thống' });
        } catch {
            setState({ loading: false, empty: true, subtitle: 'Tổng hợp hệ thống' });
        }
    }

    document.addEventListener('DOMContentLoaded', () => {
        const closeBtn = byId('home-quick-close');
        const modal = byId('home-quick-modal');

        const prevBtn = byId('home-quick-prev');
        const nextBtn = byId('home-quick-next');

        document.querySelectorAll('a.quick-open[data-quick]').forEach((a) => {
            a.addEventListener('click', (e) => {
                e.preventDefault();
                const type = a.getAttribute('data-quick');
                if (type === 'birds') loadBirdsList(1);
                if (type === 'stats') loadStats();
            });
        });

        prevBtn?.addEventListener('click', () => {
            if (birdsPage > 1) loadBirdsList(birdsPage - 1);
        });

        nextBtn?.addEventListener('click', () => {
            if (birdsPage < birdsTotalPages) loadBirdsList(birdsPage + 1);
        });

        closeBtn?.addEventListener('click', closeQuickModal);

        modal?.addEventListener('click', (e) => {
            if (e.target === modal) closeQuickModal();
        });

        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && modal?.style.display === 'block') closeQuickModal();
        });
    });
})();
