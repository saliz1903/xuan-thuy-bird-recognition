/**
 * Home search modal (template phụ)
 * - Opens a modal overlay and renders birds from /api/birds based on search + quick filters.
 * - No redirect to /tracuu.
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

    function openModal() {
        const modal = byId('home-search-modal');
        if (!modal) return;
        modal.style.display = 'block';
        modal.setAttribute('aria-hidden', 'false');
    }

    function closeModal() {
        const modal = byId('home-search-modal');
        if (!modal) return;
        modal.style.display = 'none';
        modal.setAttribute('aria-hidden', 'true');
    }

    function buildQuery() {
        const search = (byId('homeSearchInput')?.value || '').trim();
        const readyOnly = !!byId('homeFilterReady')?.checked;
        const redbookOnly = !!byId('homeFilterRedbook')?.checked;
        const rareOnly = !!byId('homeFilterRare')?.checked;

        const params = new URLSearchParams({
            page: '1',
            per_page: String(PER_PAGE)
        });

        if (search) params.set('search', search);
        if (readyOnly) params.set('ready', '1');
        if (redbookOnly) params.set('redbook', '1');
        if (rareOnly) params.set('rare', '1');

        return { params, search, readyOnly, redbookOnly, rareOnly };
    }

    function setState({ loading, empty, subtitle }) {
        const loadingEl = byId('home-search-loading');
        const emptyEl = byId('home-search-empty');
        const subtitleEl = byId('home-search-subtitle');
        const resultsEl = byId('home-search-results');

        if (loadingEl) loadingEl.style.display = loading ? 'block' : 'none';
        if (emptyEl) emptyEl.style.display = empty ? 'block' : 'none';
        if (subtitleEl && typeof subtitle === 'string') subtitleEl.textContent = subtitle;
        if (resultsEl && (loading || empty)) resultsEl.innerHTML = '';
    }

    function renderResults(birds) {
        const resultsEl = byId('home-search-results');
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

    async function fetchAndShow() {
        const { params, search, readyOnly, redbookOnly, rareOnly } = buildQuery();
        const hasAnyInput = !!search || readyOnly || redbookOnly || rareOnly;
        if (!hasAnyInput) {
            closeModal();
            return;
        }

        openModal();

        const filterParts = [];
        if (readyOnly) filterParts.push('sẵn sàng nhận diện');
        if (redbookOnly) filterParts.push('sách đỏ');
        if (rareOnly) filterParts.push('hiếm/nguy cấp');

        const subtitle = `${search ? `Từ khóa: "${search}"` : 'Không có từ khóa'}${filterParts.length ? ` • Bộ lọc: ${filterParts.join(', ')}` : ''}`;
        setState({ loading: true, empty: false, subtitle });

        try {
            const url = `${API_BASE_URL}/api/birds/?${params.toString()}`;
            const res = await fetch(url);
            const data = await res.json();

            const birds = data?.success ? (data.birds || []) : [];
            if (!birds.length) {
                setState({ loading: false, empty: true, subtitle });
                return;
            }

            setState({ loading: false, empty: false, subtitle });
            renderResults(birds);
        } catch {
            setState({ loading: false, empty: true, subtitle });
        }
    }

    document.addEventListener('DOMContentLoaded', () => {
        const input = byId('homeSearchInput');
        const ready = byId('homeFilterReady');
        const redbook = byId('homeFilterRedbook');
        const rare = byId('homeFilterRare');

        const modal = byId('home-search-modal');
        const closeBtn = byId('home-search-close');

        let debounce = null;
        function debouncedFetch(delayMs = 500) {
            if (debounce) window.clearTimeout(debounce);
            debounce = window.setTimeout(fetchAndShow, delayMs);
        }

        input?.addEventListener('input', () => debouncedFetch(650));
        input?.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                if (debounce) window.clearTimeout(debounce);
                fetchAndShow();
            }
            if (e.key === 'Escape') {
                closeModal();
            }
        });

        ;[ready, redbook, rare].forEach((el) => {
            el?.addEventListener('change', () => {
                if (debounce) window.clearTimeout(debounce);
                fetchAndShow();
            });
        });

        closeBtn?.addEventListener('click', closeModal);

        // Click outside to close
        modal?.addEventListener('click', (e) => {
            if (e.target === modal) closeModal();
        });

        // Global ESC close when modal is open
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && modal?.style.display === 'block') closeModal();
        });
    });
})();
