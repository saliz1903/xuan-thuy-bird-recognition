/**
 * Home page sidebar filters
 * - Toggles optional filter inputs (season/conservation/advanced)
 * - Submits to /tracuu with GET params compatible with /api/birds
 */

(function () {
    function byId(id) {
        return document.getElementById(id);
    }

    function sanitizeList(values) {
        return (values || [])
            .filter((v) => typeof v === 'string')
            .map((v) => v.trim())
            .filter((v) => v.length > 0);
    }

    function setSelectOptions(selectEl, items, options) {
        if (!selectEl) return;
        const keepFirst = options?.keepFirst ?? true;
        const sort = options?.sort ?? false;

        const firstOption = keepFirst ? selectEl.querySelector('option') : null;
        selectEl.innerHTML = '';
        if (firstOption) selectEl.appendChild(firstOption);

        const unique = Array.from(new Set(items));
        if (sort) unique.sort((a, b) => a.localeCompare(b, 'vi'));

        unique.forEach((value) => {
            const opt = document.createElement('option');
            opt.value = value;
            opt.textContent = value;
            selectEl.appendChild(opt);
        });
    }

    async function populateFilterOptions() {
        // Same origin; avoid hard-coded host.
        const url = '/api/birds/filters';
        try {
            const res = await fetch(url);
            const data = await res.json();
            if (!data || !data.success || !data.filters) return;

            const seasons = sanitizeList(data.filters.seasons);
            const rarities = sanitizeList(data.filters.rarities);
            const conservations = sanitizeList(data.filters.conservation_statuses);

            setSelectOptions(byId('homeSeason'), seasons, { keepFirst: true, sort: true });
            setSelectOptions(byId('homeRarity'), rarities, { keepFirst: true, sort: true });
            setSelectOptions(byId('homeConservation'), conservations, { keepFirst: true, sort: true });
        } catch {
            // Keep placeholders; the page still works.
        }
    }

    document.addEventListener('DOMContentLoaded', () => {
        const form = byId('homeSearchForm');
        if (!form) return;

        const toggleSeason = byId('homeToggleSeason');
        const toggleConservation = byId('homeToggleConservation');
        const toggleAdvanced = byId('homeToggleAdvanced');

        const seasonWrap = byId('homeSeasonWrap');
        const conservationWrap = byId('homeConservationWrap');
        const advancedWrap = byId('homeAdvancedWrap');

        const seasonSelect = byId('homeSeason');
        const conservationSelect = byId('homeConservation');
        const raritySelect = byId('homeRarity');

        let submitTimeout = null;

        function setVisible(el, visible) {
            if (!el) return;
            el.style.display = visible ? 'block' : 'none';
        }

        function syncToggles() {
            setVisible(seasonWrap, !!toggleSeason?.checked);
            setVisible(conservationWrap, !!toggleConservation?.checked);
            setVisible(advancedWrap, !!toggleAdvanced?.checked);

            // If a section is hidden, clear its value so it won't be submitted
            if (toggleSeason && !toggleSeason.checked && seasonSelect) seasonSelect.value = '';
            if (toggleConservation && !toggleConservation.checked && conservationSelect) conservationSelect.value = '';
            if (toggleAdvanced && !toggleAdvanced.checked && raritySelect) raritySelect.value = '';
        }

        function requestSubmitDebounced(delayMs = 350) {
            if (!form) return;
            if (submitTimeout) window.clearTimeout(submitTimeout);
            submitTimeout = window.setTimeout(() => {
                // requestSubmit is supported in modern browsers; fallback to submit
                if (typeof form.requestSubmit === 'function') form.requestSubmit();
                else form.submit();
            }, delayMs);
        }

        toggleSeason?.addEventListener('change', () => {
            syncToggles();
            // Only navigate when user actually picks a value (avoid surprise navigation)
        });
        toggleConservation?.addEventListener('change', () => {
            syncToggles();
        });
        toggleAdvanced?.addEventListener('change', () => {
            syncToggles();
        });

        // Enter on search input should submit (default form behavior), but keep it explicit
        const searchInput = byId('homeSearchInput');
        searchInput?.addEventListener('input', () => requestSubmitDebounced(650));
        searchInput?.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                // Let native submit happen immediately
                if (submitTimeout) window.clearTimeout(submitTimeout);
            }
        });

        // Auto-submit on selection changes
        byId('homeReady')?.addEventListener('change', () => requestSubmitDebounced(100));
        seasonSelect?.addEventListener('change', () => requestSubmitDebounced(100));
        conservationSelect?.addEventListener('change', () => requestSubmitDebounced(100));
        raritySelect?.addEventListener('change', () => requestSubmitDebounced(100));

        // Initial state
        syncToggles();
        populateFilterOptions();
    });
})();
