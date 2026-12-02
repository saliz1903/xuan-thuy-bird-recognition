/**
 * TRA CỨU CHIM - JavaScript
 * Kết nối với Backend API
 */

// ==========================================
// GLOBAL VARIABLES
// ==========================================
let currentPage = 1;
let currentView = 'grid';
let totalPages = 1;
let currentBirds = []; // Lưu data hiện tại để switch view
let currentFilters = {
    search: '',
    ready: '',
    region: '',
    season: '',
    rarity: '',
    conservation: ''
};
let searchTimeout = null;

const API_BASE_URL = window.location.origin;
const PER_PAGE = 12;

// ==========================================
// LOAD BIRDS ON PAGE LOAD
// ==========================================
document.addEventListener('DOMContentLoaded', () => {
    (async () => {
        await populateFilterOptions();
        initFiltersFromUrl();
        loadBirds();
    })();
    
    const searchInput = document.getElementById('searchInput');
    
    // Auto-search với debounce (500ms)
    searchInput.addEventListener('input', (e) => {
        clearTimeout(searchTimeout);
        searchTimeout = setTimeout(() => {
            searchBirds();
        }, 500);
    });
    
    // Enter key search
    searchInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            clearTimeout(searchTimeout);
            searchBirds();
        }
    });
    
    // Auto-apply filters khi thay đổi
    ['readyFilter', 'regionFilter', 'seasonFilter', 'rarityFilter', 'conservationFilter'].forEach(id => {
        document.getElementById(id).addEventListener('change', () => {
            applyFilters();
        });
    });
    
    // Keyboard shortcuts
    document.addEventListener('keydown', (e) => {
        // Escape: Clear search
        if (e.key === 'Escape') {
            clearFilters();
        }
        
        // Ctrl/Cmd + F: Focus search
        if ((e.ctrlKey || e.metaKey) && e.key === 'f') {
            e.preventDefault();
            searchInput.focus();
            searchInput.select();
        }
        
        // Arrow keys for pagination
        if (e.key === 'ArrowLeft' && currentPage > 1 && !isInputFocused()) {
            loadBirds(currentPage - 1);
            scrollToTop();
        }
        if (e.key === 'ArrowRight' && currentPage < totalPages && !isInputFocused()) {
            loadBirds(currentPage + 1);
            scrollToTop();
        }
    });
});

/**
 * Populate filter select options from API.
 * Falls back silently if API is unavailable.
 */
async function populateFilterOptions() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/birds/filters`);
        const data = await response.json();
        if (!data || !data.success || !data.filters) return;

        const regions = sanitizeList(data.filters.regions);
        const seasons = sanitizeList(data.filters.seasons);
        const rarities = sanitizeList(data.filters.rarities);
        const conservations = sanitizeList(data.filters.conservation_statuses);

        setSelectOptions(document.getElementById('regionFilter'), regions);
        setSelectOptions(document.getElementById('seasonFilter'), seasons);
        setSelectOptions(document.getElementById('rarityFilter'), rarities);
        setSelectOptions(document.getElementById('conservationFilter'), conservations);
    } catch {
        // Keep placeholders; user can still type search and browse.
    }
}

function sanitizeList(values) {
    return (values || [])
        .filter((v) => typeof v === 'string')
        .map((v) => v.trim())
        .filter((v) => v.length > 0);
}

function setSelectOptions(selectEl, items) {
    if (!selectEl) return;
    const firstOption = selectEl.querySelector('option');
    selectEl.innerHTML = '';
    if (firstOption) selectEl.appendChild(firstOption);

    const unique = Array.from(new Set(items));
    unique.sort((a, b) => a.localeCompare(b, 'vi'));

    unique.forEach((value) => {
        const opt = document.createElement('option');
        opt.value = value;
        opt.textContent = value;
        selectEl.appendChild(opt);
    });
}

/**
 * Initialize filters from URL query params.
 * Supported params: search, region, season, rarity, conservation
 */
function initFiltersFromUrl() {
    const params = new URLSearchParams(window.location.search);

    const search = (params.get('search') || '').trim();
    const ready = (params.get('ready') || '').trim();
    const region = (params.get('region') || '').trim();
    const season = (params.get('season') || '').trim();
    const rarity = (params.get('rarity') || '').trim();
    const conservation = (params.get('conservation') || '').trim();

    if (search) {
        const searchInput = document.getElementById('searchInput');
        if (searchInput) searchInput.value = search;
        currentFilters.search = search;
    }
    if (ready) {
        const el = document.getElementById('readyFilter');
        if (el) el.value = ready;
        currentFilters.ready = ready;
    }
    if (region) {
        const el = document.getElementById('regionFilter');
        if (el) el.value = region;
        currentFilters.region = region;
    }
    if (season) {
        const el = document.getElementById('seasonFilter');
        if (el) el.value = season;
        currentFilters.season = season;
    }
    if (rarity) {
        const el = document.getElementById('rarityFilter');
        if (el) el.value = rarity;
        currentFilters.rarity = rarity;
    }
    if (conservation) {
        const el = document.getElementById('conservationFilter');
        if (el) el.value = conservation;
        currentFilters.conservation = conservation;
    }

    // Reflect active filter count
    updateFilterBadge();
}

/**
 * Check if any input is focused
 */
function isInputFocused() {
    const active = document.activeElement;
    return active && (active.tagName === 'INPUT' || active.tagName === 'SELECT' || active.tagName === 'TEXTAREA');
}

/**
 * Scroll to top smoothly
 */
function scrollToTop() {
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// ==========================================
// API FUNCTIONS
// ==========================================

/**
 * Load birds từ API
 */
async function loadBirds(page = 1) {
    showLoading();
    
    try {
        // Build query parameters
        const params = new URLSearchParams({
            page: page,
            per_page: PER_PAGE
        });
        
        if (currentFilters.search) params.append('search', currentFilters.search);
        if (currentFilters.ready) params.append('ready', currentFilters.ready);
        if (currentFilters.region) params.append('region', currentFilters.region);
        if (currentFilters.season) params.append('season', currentFilters.season);
        if (currentFilters.rarity) params.append('rarity', currentFilters.rarity);
        if (currentFilters.conservation) params.append('conservation', currentFilters.conservation);
        
        const apiUrl = `${API_BASE_URL}/api/birds/?${params}`;
        console.log('📡 API Call:', apiUrl);
        console.log('🎯 Filters:', currentFilters);
        
        const startTime = Date.now();
        const response = await fetch(apiUrl);
        const data = await response.json();
        
        console.log('✅ API Response:', data);
        
        // Ensure minimum loading time for smooth UX (300ms)
        const elapsed = Date.now() - startTime;
        if (elapsed < 300) {
            await new Promise(resolve => setTimeout(resolve, 300 - elapsed));
        }
        
        if (data.success) {
            currentPage = page;
            totalPages = data.pages;
            displayBirds(data.birds);
            updatePagination(data.total, page, data.pages);
            hideLoading();
        } else {
            showError('Không thể tải dữ liệu');
        }
    } catch (error) {
        console.error('Error loading birds:', error);
        showError('Lỗi kết nối đến server');
    }
}

/**
 * Search birds
 */
function searchBirds() {
    const searchInput = document.getElementById('searchInput');
    const searchValue = searchInput.value.trim();
    
    console.log('🔍 Searching for:', searchValue);
    
    // Nếu search thay đổi, highlight search box
    if (searchValue !== currentFilters.search) {
        searchInput.style.borderColor = '#4CAF50';
        setTimeout(() => {
            searchInput.style.borderColor = '';
        }, 500);
    }
    
    currentFilters.search = searchValue;
    currentPage = 1;
    loadBirds(1);
}

/**
 * Apply filters
 */
function applyFilters() {
    currentFilters.ready = document.getElementById('readyFilter').value;
    currentFilters.region = document.getElementById('regionFilter').value;
    currentFilters.season = document.getElementById('seasonFilter').value;
    currentFilters.rarity = document.getElementById('rarityFilter').value;
    currentFilters.conservation = document.getElementById('conservationFilter').value;
    currentPage = 1;
    
    // Hiển thị số filter đang active
    updateFilterBadge();
    
    loadBirds(1);
}

/**
 * Update filter badge count
 */
function updateFilterBadge() {
    const activeFilters = Object.values(currentFilters).filter(v => v).length;
    const filterBadge = document.getElementById('filterBadge');
    
    if (filterBadge) {
        if (activeFilters > 0) {
            filterBadge.textContent = `${activeFilters} bộ lọc đang hoạt động`;
            filterBadge.style.display = 'inline-block';
            filterBadge.style.background = '#4CAF50';
            filterBadge.style.color = 'white';
            filterBadge.style.padding = '5px 15px';
            filterBadge.style.borderRadius = '20px';
            filterBadge.style.marginLeft = '10px';
            filterBadge.style.fontSize = '14px';
        } else {
            filterBadge.style.display = 'none';
        }
    }
}

/**
 * Clear all filters
 */
function clearFilters() {
    document.getElementById('searchInput').value = '';
    document.getElementById('readyFilter').value = '';
    document.getElementById('regionFilter').value = '';
    document.getElementById('seasonFilter').value = '';
    document.getElementById('rarityFilter').value = '';
    document.getElementById('conservationFilter').value = '';
    
    currentFilters = {
        search: '',
        ready: '',
        region: '',
        season: '',
        rarity: '',
        conservation: ''
    };
    
    // Reset filter badge
    updateFilterBadge();
    
    // Visual feedback
    const clearBtn = document.querySelector('.btn-clear');
    if (clearBtn) {
        clearBtn.textContent = '✓ Đã xóa';
        setTimeout(() => {
            clearBtn.textContent = 'Xóa';
        }, 1000);
    }
    
    currentPage = 1;
    loadBirds(1);
}

// ==========================================
// DISPLAY FUNCTIONS
// ==========================================

/**
 * Display birds in grid or list view
 */
function displayBirds(birds) {
    // Lưu birds hiện tại để có thể switch view
    currentBirds = birds || [];
    
    if (!birds || birds.length === 0) {
        showNoResults();
        return;
    }
    
    hideNoResults();
    
    if (currentView === 'grid') {
        displayGridView(birds);
    } else {
        displayListView(birds);
    }
}

/**
 * Display birds in grid view
 */
function displayGridView(birds) {
    const gridContainer = document.getElementById('birdGrid');
    const listContainer = document.getElementById('birdList');
    
    gridContainer.innerHTML = '';
    listContainer.innerHTML = '';
    
    gridContainer.classList.remove('hidden');
    listContainer.classList.remove('active');
    
    birds.forEach(bird => {
        const card = createBirdCard(bird);
        gridContainer.appendChild(card);
    });
}

/**
 * Display birds in list view
 */
function displayListView(birds) {
    const gridContainer = document.getElementById('birdGrid');
    const listContainer = document.getElementById('birdList');
    
    gridContainer.innerHTML = '';
    listContainer.innerHTML = '';
    
    gridContainer.classList.add('hidden');
    listContainer.classList.add('active');
    
    birds.forEach(bird => {
        const item = createBirdListItem(bird);
        listContainer.appendChild(item);
    });
}

/**
 * Create bird card for grid view
 */
function createBirdCard(bird) {
    const card = document.createElement('div');
    card.className = 'bird-card';
    card.onclick = () => showBirdDetail(bird.id);
    
    const rarityTag = getRarityTag(bird.rarity_level);
    const conservationTag = getConservationTag(bird.conservation_status);
    const recognitionTag = bird && bird.ready_for_recognition
        ? `<span class="bird-tag tag-ready">Ready to recognize</span>`
        : '';
    
    card.innerHTML = `
        <img src="${bird.image || '/static/images/birds/default.jpg'}" 
             alt="${bird.name_vi}"
             onerror="this.src='/static/images/birds/default.jpg'">
        <div class="info">
            <div class="name-vi">${bird.name_vi}</div>
            <div class="name-en">${bird.name_en}</div>
            <div class="name-sci">${bird.name_sci}</div>
            <div class="tags">
                ${rarityTag}
                ${conservationTag}
                ${recognitionTag}
            </div>
        </div>
    `;
    
    return card;
}

/**
 * Create bird list item for list view
 */
function createBirdListItem(bird) {
    const item = document.createElement('div');
    item.className = 'bird-list-item';
    item.onclick = () => showBirdDetail(bird.id);
    
    const rarityTag = getRarityTag(bird.rarity_level);
    const conservationTag = getConservationTag(bird.conservation_status);
    const recognitionTag = bird && bird.ready_for_recognition
        ? `<span class="bird-tag tag-ready">Ready to recognize</span>`
        : '';
    
    item.innerHTML = `
        <img src="${bird.image || '/static/images/birds/default.jpg'}" 
             alt="${bird.name_vi}"
             onerror="this.src='/static/images/birds/default.jpg'">
        <div class="info">
            <div class="name-vi">${bird.name_vi}</div>
            <div class="name-en">${bird.name_en}</div>
            <div class="name-sci">${bird.name_sci}</div>
            <p style="margin: 10px 0; color: #555;">
                ${bird.description ? bird.description.substring(0, 150) + '...' : 'Chưa có mô tả'}
            </p>
            <div class="tags">
                ${rarityTag}
                ${conservationTag}
                ${recognitionTag}
                <span class="bird-tag" style="background: #3498db; color: white;">
                    📍 ${bird.region || 'N/A'}
                </span>
            </div>
        </div>
    `;
    
    return item;
}

/**
 * Get rarity tag HTML
 */
function getRarityTag(rarity) {
    const rarityMap = {
        'common': { text: 'Phổ biến', class: 'tag-common' },
        'rare': { text: 'Hiếm', class: 'tag-rare' },
        'endangered': { text: 'Nguy cấp', class: 'tag-endangered' },
        'near_threatened': { text: 'Gần đe dọa', class: 'tag-near-threatened' }
    };
    
    const info = rarityMap[rarity] || { text: 'N/A', class: '' };
    return `<span class="bird-tag ${info.class}">${info.text}</span>`;
}

/**
 * Get conservation tag HTML
 */
function getConservationTag(status) {
    const colorMap = {
        'LC': '#2ecc71',
        'NT': '#f39c12',
        'VU': '#e67e22',
        'EN': '#e74c3c',
        'CR': '#c0392b'
    };
    
    const color = colorMap[status] || '#95a5a6';
    return `<span class="bird-tag" style="background: ${color}; color: white;">${status || 'N/A'}</span>`;
}

// ==========================================
// BIRD DETAIL MODAL
// ==========================================

/**
 * Show bird detail in modal
 */
async function showBirdDetail(birdId) {
    try {
        const response = await fetch(`${API_BASE_URL}/api/birds/${birdId}`);
        const data = await response.json();
        
        if (data.success) {
            displayBirdModal(data.bird);
        } else {
            alert('Không thể tải thông tin chi tiết');
        }
    } catch (error) {
        console.error('Error loading bird detail:', error);
        alert('Lỗi kết nối đến server');
    }
}

/**
 * Display bird detail modal
 */
function displayBirdModal(bird) {
    const modal = document.getElementById('birdModal');
    
    document.getElementById('modalImage').src = bird.image || '/static/images/birds/default.jpg';
    document.getElementById('modalTitle').textContent = bird.name_vi;
    document.getElementById('modalSubtitle').textContent = `${bird.name_en} - ${bird.name_sci}`;
    
    // Format description as bullet points
    const descriptionEl = document.getElementById('modalDescription');
    if (bird.description) {
        // Split by sentences (period followed by space or newline)
        const sentences = bird.description.split(/\.\s+/).filter(s => s.trim().length > 0);
        if (sentences.length > 1) {
            descriptionEl.innerHTML = '<ul style="margin: 0; padding-left: 20px; list-style: disc; text-align: left;">' + 
                sentences.map(s => `<li style="margin-bottom: 8px;">${s.trim()}.</li>`).join('') + 
                '</ul>';
        } else {
            descriptionEl.innerHTML = `<p style="text-align: left;">${bird.description}</p>`;
        }
    } else {
        descriptionEl.innerHTML = '<p style="text-align: left;">Chưa có mô tả</p>';
    }
    
    // Format characteristics as bullet points
    const characteristicsEl = document.getElementById('modalCharacteristics');
    if (bird.characteristics) {
        // Split by sentences (period followed by space or newline)
        const sentences = bird.characteristics.split(/\.\s+/).filter(s => s.trim().length > 0);
        if (sentences.length > 1) {
            characteristicsEl.innerHTML = '<ul style="margin: 0; padding-left: 20px; list-style: disc; text-align: left;">' + 
                sentences.map(s => `<li style="margin-bottom: 8px;">${s.trim()}.</li>`).join('') + 
                '</ul>';
        } else {
            characteristicsEl.innerHTML = `<p style="text-align: left;">${bird.characteristics}</p>`;
        }
    } else {
        characteristicsEl.innerHTML = '<p style="text-align: left;">Chưa có thông tin</p>';
    }
    document.getElementById('modalRegion').textContent = bird.region || 'N/A';
    document.getElementById('modalSeason').textContent = bird.season || 'N/A';
    document.getElementById('modalRarity').textContent = getRarityText(bird.rarity_level);
    document.getElementById('modalConservation').textContent = getConservationText(bird.conservation_status);
    
    modal.classList.add('active');
    document.body.style.overflow = 'hidden';
}

/**
 * Close modal
 */
function closeModal() {
    const modal = document.getElementById('birdModal');
    modal.classList.remove('active');
    document.body.style.overflow = 'auto';
}

// Close modal when clicking outside
document.addEventListener('click', (e) => {
    const modal = document.getElementById('birdModal');
    if (e.target === modal) {
        closeModal();
    }
});

/**
 * Get rarity text
 */
function getRarityText(rarity) {
    const map = {
        'common': 'Phổ biến',
        'rare': 'Hiếm',
        'endangered': 'Nguy cấp',
        'near_threatened': 'Gần bị đe dọa'
    };
    return map[rarity] || 'Không xác định';
}

/**
 * Get conservation status text
 */
function getConservationText(status) {
    const map = {
        'LC': 'LC - Ít quan tâm',
        'NT': 'NT - Gần bị đe dọa',
        'VU': 'VU - Sắp nguy cấp',
        'EN': 'EN - Nguy cấp',
        'CR': 'CR - Cực kỳ nguy cấp'
    };
    return map[status] || 'Không xác định';
}

// ==========================================
// PAGINATION
// ==========================================

/**
 * Update pagination
 */
function updatePagination(total, current, pages) {
    // Update results count with animation
    const resultsElement = document.getElementById('totalResults');
    const oldValue = parseInt(resultsElement.textContent) || 0;
    
    if (oldValue !== total) {
        resultsElement.style.color = '#4CAF50';
        resultsElement.style.fontWeight = 'bold';
        setTimeout(() => {
            resultsElement.style.color = '';
            resultsElement.style.fontWeight = '';
        }, 500);
    }
    
    resultsElement.textContent = total;
    
    const paginationContainer = document.getElementById('pagination');
    paginationContainer.innerHTML = '';
    
    if (pages <= 1) return;
    
    // Previous button
    const prevBtn = document.createElement('button');
    prevBtn.className = 'page-btn';
    prevBtn.textContent = '« Trước';
    prevBtn.disabled = current === 1;
    prevBtn.onclick = () => loadBirds(current - 1);
    paginationContainer.appendChild(prevBtn);
    
    // Page numbers
    const maxButtons = 7;
    let startPage = Math.max(1, current - Math.floor(maxButtons / 2));
    let endPage = Math.min(pages, startPage + maxButtons - 1);
    
    if (endPage - startPage < maxButtons - 1) {
        startPage = Math.max(1, endPage - maxButtons + 1);
    }
    
    if (startPage > 1) {
        const firstBtn = document.createElement('button');
        firstBtn.className = 'page-btn';
        firstBtn.textContent = '1';
        firstBtn.onclick = () => loadBirds(1);
        paginationContainer.appendChild(firstBtn);
        
        if (startPage > 2) {
            const dots = document.createElement('span');
            dots.textContent = '...';
            dots.style.padding = '10px';
            paginationContainer.appendChild(dots);
        }
    }
    
    for (let i = startPage; i <= endPage; i++) {
        const pageBtn = document.createElement('button');
        pageBtn.className = 'page-btn' + (i === current ? ' active' : '');
        pageBtn.textContent = i;
        pageBtn.onclick = () => loadBirds(i);
        paginationContainer.appendChild(pageBtn);
    }
    
    if (endPage < pages) {
        if (endPage < pages - 1) {
            const dots = document.createElement('span');
            dots.textContent = '...';
            dots.style.padding = '10px';
            paginationContainer.appendChild(dots);
        }
        
        const lastBtn = document.createElement('button');
        lastBtn.className = 'page-btn';
        lastBtn.textContent = pages;
        lastBtn.onclick = () => loadBirds(pages);
        paginationContainer.appendChild(lastBtn);
    }
    
    // Next button
    const nextBtn = document.createElement('button');
    nextBtn.className = 'page-btn';
    nextBtn.textContent = 'Sau »';
    nextBtn.disabled = current === pages;
    nextBtn.onclick = () => loadBirds(current + 1);
    paginationContainer.appendChild(nextBtn);
}

// ==========================================
// VIEW TOGGLE
// ==========================================

/**
 * Set view mode (grid or list)
 */
function setView(view) {
    currentView = view;
    
    // Update button states
    document.getElementById('gridViewBtn').classList.toggle('active', view === 'grid');
    document.getElementById('listViewBtn').classList.toggle('active', view === 'list');
    
    // Re-render với data hiện tại (không cần load lại từ API)
    if (currentBirds && currentBirds.length > 0) {
        if (view === 'grid') {
            displayGridView(currentBirds);
        } else {
            displayListView(currentBirds);
        }
    }
    
    // Visual feedback
    const viewBtn = view === 'grid' ? 
        document.getElementById('gridViewBtn') : 
        document.getElementById('listViewBtn');
    
    if (viewBtn) {
        viewBtn.style.transform = 'scale(1.1)';
        setTimeout(() => {
            viewBtn.style.transform = '';
        }, 200);
    }
}

// ==========================================
// UI STATE FUNCTIONS
// ==========================================

function showLoading() {
    document.getElementById('loading').style.display = 'block';
    document.getElementById('birdGrid').innerHTML = '';
    document.getElementById('birdList').innerHTML = '';
    document.getElementById('noResults').style.display = 'none';
}

function hideLoading() {
    document.getElementById('loading').style.display = 'none';
}

function showNoResults() {
    const noResults = document.getElementById('noResults');
    noResults.style.display = 'block';
    
    // Customize message based on filters
    const hasFilters = Object.values(currentFilters).some(v => v);
    if (hasFilters) {
        noResults.innerHTML = `
            <div class="icon">🔍</div>
            <h3>Không tìm thấy kết quả</h3>
            <p>Không có loài chim nào phù hợp với bộ lọc của bạn</p>
            <button onclick="clearFilters()" class="btn-primary" style="margin-top: 20px;">
                🔄 Xóa bộ lọc và xem tất cả
            </button>
        `;
    } else {
        noResults.innerHTML = `
            <div class="icon">🐦</div>
            <h3>Chưa có dữ liệu</h3>
            <p>Hệ thống chưa có dữ liệu loài chim</p>
        `;
    }
    
    document.getElementById('birdGrid').innerHTML = '';
    document.getElementById('birdList').innerHTML = '';
    document.getElementById('totalResults').textContent = '0';
    document.getElementById('pagination').innerHTML = '';
}

function hideNoResults() {
    document.getElementById('noResults').style.display = 'none';
}

function showError(message) {
    hideLoading();
    alert(message);
}
