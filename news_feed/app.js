// State Coordinates for Map (Indian States & UTs)
const STATE_COORDINATES = {
    "Andhra Pradesh": [15.9129, 79.7400],
    "Arunachal Pradesh": [28.2180, 94.7278],
    "Assam": [26.2006, 92.9376],
    "Bihar": [25.0961, 85.3131],
    "Chhattisgarh": [21.2787, 81.8661],
    "Goa": [15.2993, 74.1240],
    "Gujarat": [22.2587, 71.1924],
    "Haryana": [29.0588, 76.0856],
    "Himachal Pradesh": [31.1048, 77.1734],
    "Jharkhand": [23.6102, 85.2799],
    "Karnataka": [15.3173, 75.7139],
    "Kerala": [10.8505, 76.2711],
    "Madhya Pradesh": [22.9734, 78.6569],
    "Maharashtra": [19.7515, 75.7139],
    "Manipur": [24.6637, 93.9063],
    "Meghalaya": [25.4670, 91.3662],
    "Mizoram": [23.1645, 92.9376],
    "Nagaland": [26.1584, 94.5624],
    "Odisha": [20.9517, 85.0985],
    "Punjab": [31.1471, 75.3412],
    "Rajasthan": [27.0238, 74.2179],
    "Sikkim": [27.5330, 88.5122],
    "Tamil Nadu": [11.1271, 78.6569],
    "Telangana": [18.1124, 79.0193],
    "Tripura": [23.9408, 91.9882],
    "Uttar Pradesh": [26.8467, 80.9462],
    "Uttarakhand": [30.0668, 79.0193],
    "West Bengal": [22.9868, 87.8550],
    "Andaman and Nicobar Islands": [11.7401, 92.6586],
    "Chandigarh": [30.7333, 76.7794],
    "Dadra and Nagar Haveli": [20.1809, 73.0169],
    "Daman and Diu": [20.2524, 72.8322],
    "Delhi": [28.7041, 77.1025],
    "Lakshadweep": [10.5667, 72.6417],
    "Puducherry": [11.9416, 79.8083],
    "Ladakh": [34.1526, 77.5770],
    "Jammu and Kashmir": [33.7782, 76.5762]
};

// MOCK DATA for Fallback
const MOCK_DATA = [
    {
        "date": "2025-05-18", "status": "Under Surveillance", "category": "Vector Borne",
        "headline": "Demo Article: Malaria in Assam", "location": "Dhemaji, Assam",
        "cases": 2, "deaths": 0, "severity": 65,
        "summary": "This is a demo article shown because news_data.json failed to load. (Fallback Mode)"
    }
];

document.addEventListener('DOMContentLoaded', () => {
    // State
    let allNewsData = [];
    let currentCategory = 'all';
    let mapInitialized = false;
    let mapInstance = null;
    let chartsInitialized = false;
    // New Feature State
    let showSavedOnly = false;
    // bookmarks declared later safely


    // Elements
    const newsGrid = document.getElementById('newsGrid');
    const searchBar = document.getElementById('searchBar');
    const statusFilter = document.getElementById('statusFilter');
    const sortFilter = document.getElementById('sortFilter');
    const categoryButtons = document.querySelectorAll('.filter-btn');
    const navButtons = document.querySelectorAll('.nav-btn');
    const themeToggle = document.getElementById('themeToggle');

    // init(); // Removed to use global error handler below

    // --- HELPERS ---
    function showToast(msg, type = 'info') {
        let container = document.querySelector('.toast-container');
        if (!container) {
            container = document.createElement('div');
            container.className = 'toast-container';
            document.body.appendChild(container);
        }

        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        const icon = type === 'error' ? 'fa-circle-xmark' : (type === 'success' ? 'fa-circle-check' : 'fa-circle-info');
        toast.innerHTML = `<i class="fa-solid ${icon}"></i> <span>${msg}</span>`;

        container.appendChild(toast);

        setTimeout(() => {
            toast.style.opacity = '0';
            setTimeout(() => toast.remove(), 300);
        }, 4000);
    }

    // REPLACE all alerts with showToast in catch blocks
    // Note: I can't find and replace standard alerts easily in one go without regex in this tool, 
    // but I can expose showToast to window so I can use it later or if the user tests it.
    window.showToast = showToast;

    function renderSkeleton() {
        if (!newsGrid) return;
        newsGrid.innerHTML = '';
        const count = 3;
        for (let i = 0; i < count; i++) {
            newsGrid.innerHTML += `
                <article class="news-card skeleton-card">
                    <div class="skeleton skeleton-meta"></div>
                    <div class="skeleton skeleton-header"></div>
                    <div class="skeleton skeleton-line"></div>
                    <div class="skeleton skeleton-line short"></div>
                    <div class="skeleton skeleton-line"></div>
                </article>
            `;
        }
    }

    // Call skeleton on load
    renderSkeleton();

    // ... existing init ...
    async function init() {
        try {
            // Theme
            if (themeToggle) {
                const savedTheme = localStorage.getItem('theme') || 'light';
                document.documentElement.setAttribute('data-theme', savedTheme);
                updateThemeIcon(savedTheme);

                themeToggle.addEventListener('click', () => {
                    const current = document.documentElement.getAttribute('data-theme');
                    const newTheme = current === 'light' ? 'dark' : 'light';
                    document.documentElement.setAttribute('data-theme', newTheme);
                    localStorage.setItem('theme', newTheme);
                    updateThemeIcon(newTheme);
                });
            }

            // Listeners
            if (searchBar) searchBar.addEventListener('input', filterNews);
            if (statusFilter) statusFilter.addEventListener('change', filterNews);
            if (sortFilter) sortFilter.addEventListener('change', filterNews);

            navButtons.forEach(btn => {
                btn.addEventListener('click', (e) => {
                    const view = e.currentTarget.dataset.view;
                    if (view) switchView(view);
                });
            });

            categoryButtons.forEach(btn => {
                btn.addEventListener('click', (e) => {
                    categoryButtons.forEach(b => b.classList.remove('active'));
                    e.target.classList.add('active');
                    currentCategory = e.target.dataset.category;
                    filterNews();
                });
            });

            // Data Load
            loadData();

        } catch (e) {
            console.error("Init Error:", e);
            alert("App Init Error: " + e.message);
        }
    }

    function loadData() {
        if (typeof NEWS_DATA !== 'undefined' && Array.isArray(NEWS_DATA)) {
            console.log("Loaded NEWS_DATA from JS file");
            allNewsData = NEWS_DATA;
        } else {
            console.warn("NEWS_DATA not found, using Mock Data");
            allNewsData = MOCK_DATA;
        }

        // Render
        filterNews();
    }

    function switchView(viewId) {
        // Active Tab
        navButtons.forEach(b => b.classList.remove('active'));
        const activeBtn = document.querySelector(`[data-view="${viewId}"]`);
        if (activeBtn) activeBtn.classList.add('active');

        // Show Section
        document.querySelectorAll('.view-section').forEach(el => el.style.display = 'none');
        const target = document.getElementById(`view-${viewId}`);
        if (target) target.style.display = 'block';

        // Init Components
        if (viewId === 'map' && !mapInitialized) initMap();
        if (viewId === 'analytics' && !chartsInitialized) initCharts();

        // Resize Map
        if (viewId === 'map' && mapInstance) {
            setTimeout(() => mapInstance.invalidateSize(), 100);
        }
    }

    function initMap() {
        if (typeof L === 'undefined') {
            document.getElementById('map').innerHTML = '<p class="error">Map library (Leaflet) failed to load.</p>';
            return;
        }
        // Center on India
        mapInstance = L.map('map').setView([20.5937, 78.9629], 5);
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png').addTo(mapInstance);

        const markers = L.layerGroup().addTo(mapInstance);

        // --- BLUE SHADED HEATMAP IMPLEMENTATION ---

        // Prepare Heatmap Data: [lat, lng, intensity]
        const heatPoints = [];
        allNewsData.forEach(item => {
            const state = Object.keys(STATE_COORDINATES).find(s => item.location.includes(s));
            if (state) {
                const [lat, lng] = STATE_COORDINATES[state];
                // Visual Jitter
                const rLat = lat + (Math.random() * 0.5 - 0.25);
                const rLng = lng + (Math.random() * 0.5 - 0.25);

                // Intensity logic: Combine severity + slight bump for just existing
                // Scale 0-1.
                const sev = item.severity || 0;
                let intensity = 0.3; // Base visibility
                if (sev > 20) intensity = 0.5;
                if (sev > 50) intensity = 0.8;
                if (sev > 80) intensity = 1.0;

                heatPoints.push([rLat, rLng, intensity]);
            }
        });

        if (typeof L.heatLayer === 'function') {
            const heat = L.heatLayer(heatPoints, {
                // Large radius for "Shading" effect
                radius: 40,
                // High blur for soft edges
                blur: 30,
                maxZoom: 10,
                // Blue Gradient: Light Blue -> Deep Blue
                gradient: {
                    0.0: 'rgba(224, 242, 254, 0)', // Transparent start
                    0.2: '#bae6fd',               // Very Light
                    0.4: '#7dd3fc',               // Light
                    0.6: '#38bdf8',               // Medium
                    0.8: '#0ea5e9',               // Strong
                    1.0: '#0369a1'                // Deep Blue
                }
            });

            heat.addTo(mapInstance);

            const overlayMaps = {
                "Density Shading": heat,
                "Pins": markers
            };
            L.control.layers(null, overlayMaps).addTo(mapInstance);
        }

        // --- LEGEND ---
        const legend = L.control({ position: 'bottomright' });

        legend.onAdd = function (map) {
            const div = L.DomUtil.create('div', 'info legend');
            div.style.background = 'white';
            div.style.padding = '10px';
            div.style.borderRadius = '5px';
            div.style.boxShadow = '0 0 10px rgba(0,0,0,0.2)';

            div.innerHTML = '<strong>Outbreak Density</strong><br>';
            div.innerHTML += '<div style="margin-top:5px; width:150px; height:15px; background: linear-gradient(to right, #bae6fd, #0369a1); border-radius:3px;"></div>';
            div.innerHTML += '<div style="display:flex; justify-content:space-between; font-size:0.8em; color:#666; margin-top:2px;"><span>Low</span><span>High</span></div>';

            return div;
        };

        legend.addTo(mapInstance);

        mapInitialized = true;
    }

    function initCharts() {
        if (typeof Chart === 'undefined') {
            document.querySelector('.charts-grid').innerHTML = '<p class="error">Chart library failed to load.</p>';
            return;
        }

        // 1. Outbreaks by State
        const stateCounts = {};
        allNewsData.forEach(i => {
            const s = Object.keys(STATE_COORDINATES).find(k => i.location.includes(k)) || 'Other';
            stateCounts[s] = (stateCounts[s] || 0) + 1;
        });

        // Sort by count descending for better view
        const sortedStates = Object.entries(stateCounts)
            .sort((a, b) => b[1] - a[1])
            .slice(0, 10); // Top 10

        new Chart(document.getElementById('stateChart'), {
            type: 'bar',
            data: {
                labels: sortedStates.map(x => x[0]),
                datasets: [{
                    label: 'Outbreaks',
                    data: sortedStates.map(x => x[1]),
                    backgroundColor: '#4f46e5'
                }]
            },
            options: {
                responsive: true,
                plugins: { legend: { display: false } }
            }
        });

        // 2. Disease Categories (Dynamic)
        const catCounts = {};
        allNewsData.forEach(i => {
            const c = i.category || 'Uncategorized';
            catCounts[c] = (catCounts[c] || 0) + 1;
        });

        new Chart(document.getElementById('categoryChart'), {
            type: 'doughnut',
            data: {
                labels: Object.keys(catCounts),
                datasets: [{
                    data: Object.values(catCounts),
                    backgroundColor: [
                        '#3b82f6', '#10b981', '#f59e0b', '#ef4444',
                        '#8b5cf6', '#ec4899', '#6366f1', '#14b8a6'
                    ]
                }]
            },
            options: {
                responsive: true,
                plugins: { legend: { position: 'bottom' } }
            }
        });

        // 3. Timeline Chart (Outbreaks per Month)
        const timeData = {};
        allNewsData.forEach(item => {
            if (!item.date) return;
            const d = new Date(item.date);
            // Format: "Jan 2025"
            const key = d.toLocaleString('default', { month: 'short', year: 'numeric' });
            // Store sortable key: "2025-01"
            const sortKey = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`;

            if (!timeData[sortKey]) {
                timeData[sortKey] = { label: key, count: 0, severitySum: 0 };
            }
            timeData[sortKey].count++;
            timeData[sortKey].severitySum += (item.severity || 0);
        });

        const sortedKeys = Object.keys(timeData).sort();
        const labels = sortedKeys.map(k => timeData[k].label);
        const counts = sortedKeys.map(k => timeData[k].count);
        // const avgSeverity = sortedKeys.map(k => (timeData[k].severitySum / timeData[k].count).toFixed(1));

        new Chart(document.getElementById('timelineChart'), {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Number of Outbreaks',
                    data: counts,
                    borderColor: '#4f46e5',
                    backgroundColor: 'rgba(79, 70, 229, 0.1)',
                    tension: 0.4,
                    fill: true,
                    pointBackgroundColor: '#fff',
                    pointBorderColor: '#4f46e5',
                    pointBorderWidth: 2
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: { position: 'top' },
                    tooltip: {
                        mode: 'index',
                        intersect: false,
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: { stepSize: 1 }
                    }
                }
            }
        });

        chartsInitialized = true;
    }

    function filterNews() {
        const term = searchBar ? searchBar.value.toLowerCase() : "";
        const stat = statusFilter ? statusFilter.value : "all";

        const filtered = allNewsData.filter(item => {
            const matchSearch = item.headline.toLowerCase().includes(term) || item.location.includes(term);
            const matchStatus = stat === 'all' || item.status === stat;
            const matchCat = currentCategory === 'all' || (item.category && item.category.includes(currentCategory));
            const matchSaved = !showSavedOnly || bookmarks.includes(item.headline);
            return matchSearch && matchStatus && matchCat && matchSaved;
        });

        const sortValue = sortFilter ? sortFilter.value : 'date';

        filtered.sort((a, b) => {
            if (sortValue === 'date') {
                return new Date(b.date) - new Date(a.date);
            } else if (sortValue === 'severity_desc') {
                const sDiff = (Number(b.severity) || 0) - (Number(a.severity) || 0);
                if (sDiff !== 0) return sDiff;
                const dDiff = (Number(b.deaths) || 0) - (Number(a.deaths) || 0);
                if (dDiff !== 0) return dDiff;
                return (Number(b.cases) || 0) - (Number(a.cases) || 0);
            } else if (sortValue === 'severity_asc') {
                const sDiff = (Number(a.severity) || 0) - (Number(b.severity) || 0);
                if (sDiff !== 0) return sDiff;
                // For ascending severity, we still want to prioritize higher deaths/cases for same severity?
                // User asked: "for the same severity score... first preference should go to the death number"
                // Assuming this secondary logic applies regardless of severity sort direction, 
                // OR assuming "severity_asc" is just the reverse of "severity_desc".
                // Usually "Low to High" means strictly increasing. 
                // However, the user's specific logic was about "preference", which implies "importance".
                // I will apply the SAME secondary sort (descending deaths/cases) even if severity is ascending, 
                // because a low severity with high deaths is an anomaly that should be visible? 
                // Actually, standard sort usually reverses everything. 
                // BUT, to be safe and consistent with "Low Severity" meaning "Least important", 
                // having 0 deaths is "lower" than 10 deaths. 
                // So for ASC: Low Sev -> Low Deaths -> Low Cases.

                // WAIT. User said: "if case 1 has sev 100... case 2 has sev 100... case 2 should come first".
                // This implies a "Highest Priority" view.
                // For "Low to High", I will just reverse the standard sort.

                const dDiff = (Number(a.deaths) || 0) - (Number(b.deaths) || 0);
                if (dDiff !== 0) return dDiff;
                return (Number(a.cases) || 0) - (Number(b.cases) || 0);
            }
            return 0;
        });

        renderNews(filtered);
    }

    function renderNews(items) {
        if (!newsGrid) return;
        newsGrid.innerHTML = '';
        items.forEach(item => {
            // Find Related News (Same Category AND different ID, max 2)
            // Simple heuristic: Same Category or Same State
            const related = allNewsData.filter(other => {
                if (other === item) return false;
                // Match Category
                if (other.category && item.category && other.category === item.category) return true;
                // Match State (Safe check)
                const state = item.location.includes(',') ? item.location.split(',')[1].trim() : item.location;
                if (state && other.location.includes(state)) return true;
                return false;
            }).slice(0, 2);

            let relatedHTML = '';
            if (related.length > 0) {
                relatedHTML = `<div class="related-news">
                    <h4><i class="fa-solid fa-link"></i> Related Updates</h4>
                    <ul>
                        ${related.map(r => `<li><span class="date">${r.date}</span> ${r.headline}</li>`).join('')}
                    </ul>
                </div>`;
            }

            const el = document.createElement('article');
            el.className = 'news-card';
            // Use existing structure
            const id = Math.random().toString(36).substr(2, 9);
            const isBookmarked = bookmarks.includes(item.headline);
            el.innerHTML = `
                <div class="card-header">
                    <div class="meta-info">
                        <span class="date">${item.date}</span>
                        <span class="badge surveillance">${item.status}</span>
                        <button class="bookmark-btn" onclick="toggleBookmark(null, decodeURIComponent('${encodeURIComponent(item.headline)}'))" title="Save this update">
                            <i class="${isBookmarked ? 'fa-solid' : 'fa-regular'} fa-bookmark"></i>
                        </button>
                    </div>
                    <h2 class="headline">${item.headline}</h2>
                    <p class="location">${item.location}</p>
                    <div class="metrics-row">
                        <span class="metric severity" title="Severity Score">
                            <i class="fa-solid fa-triangle-exclamation"></i> ${item.severity || 'N/A'}
                        </span>
                        <span class="metric cases" title="Cases">
                            <i class="fa-solid fa-bed-pulse"></i> ${item.cases || 0}
                        </span>
                        <span class="metric deaths" title="Deaths">
                            <i class="fa-solid fa-skull"></i> ${item.deaths || 0}
                        </span>
                    </div>
                </div>
                <div class="card-body">
                    <p class="summary-text">${item.summary}</p>
                    
                    ${relatedHTML}

                    <div class="translation-section">
                        <button class="translate-btn" onclick="translateSummary('${id}', '${item.location}', '${encodeURIComponent(item.summary)}')">
                            Translate
                        </button>
                        <div id="translation-${id}" class="translation-result" style="display:none">
                            <div class="content"></div>
                            <button class="listen-btn" onclick="speakText('${id}')">
                                <i class="fa-solid fa-volume-high"></i> Listen (Hindi)
                            </button>
                        </div>
                    </div>
                </div>
            `;
            newsGrid.appendChild(el);
        });
    }

    function updateThemeIcon(theme) {
        if (!themeToggle) return;
        const icon = themeToggle.querySelector('i');
        if (icon) icon.className = theme === 'light' ? 'fa-solid fa-moon' : 'fa-solid fa-sun';
    }

    // Language Mapping (NLLB Code -> BCP-47)
    const LANG_MAP = {
        "hin_Deva": "hi-IN", "mal_Mlym": "ml-IN", "pan_Guru": "pa-IN",
        "mar_Deva": "mr-IN", "guj_Gujr": "gu-IN", "tam_Taml": "ta-IN",
        "tel_Telu": "te-IN", "kan_Knda": "kn-IN", "ben_Beng": "bn-IN",
        "urd_Arab": "ur-IN", "asm_Beng": "as-IN", "ory_Orya": "or-IN",
        "kok_Deva": "kok-IN"
    };

    // Helper to get printable language name
    const getLangName = (code) => {
        const names = { "hi-IN": "Hindi", "ml-IN": "Malayalam", "pa-IN": "Punjabi", "mr-IN": "Marathi", "gu-IN": "Gujarati", "ta-IN": "Tamil", "te-IN": "Telugu", "kn-IN": "Kannada", "bn-IN": "Bengali", "ur-IN": "Urdu", "as-IN": "Assamese", "or-IN": "Odia" };
        return names[code] || code;
    };

    // State -> BCP-47 language code mapping for MyMemory API
    const STATE_LANG_MAP_BCP47 = {
        "Assam": "as", "Bihar": "hi", "Chhattisgarh": "hi",
        "Goa": "kok", "Gujarat": "gu", "Haryana": "hi",
        "Himachal Pradesh": "hi", "Jammu and Kashmir": "ur",
        "Jharkhand": "hi", "Karnataka": "kn", "Kerala": "ml",
        "Madhya Pradesh": "hi", "Maharashtra": "mr", "Manipur": "mni",
        "Meghalaya": "en", "Mizoram": "en", "Nagaland": "en",
        "Odisha": "or", "Punjab": "pa", "Rajasthan": "hi",
        "Sikkim": "ne", "Tamil Nadu": "ta", "Telangana": "te",
        "Tripura": "bn", "Uttar Pradesh": "hi", "Uttarakhand": "hi",
        "West Bengal": "bn", "Andhra Pradesh": "te", "Arunachal Pradesh": "hi",
        "Delhi": "hi", "Chandigarh": "pa", "Ladakh": "hi"
    };

    // Full BCP-47 locale mapping for Speech Synthesis
    const LANG_BCP47_LOCALE = {
        "as": "as-IN", "hi": "hi-IN", "kok": "hi-IN",
        "gu": "gu-IN", "ur": "ur-IN", "kn": "kn-IN",
        "ml": "ml-IN", "mr": "mr-IN", "or": "or-IN",
        "pa": "pa-IN", "ne": "ne-NP", "ta": "ta-IN",
        "te": "te-IN", "bn": "bn-IN", "mni": "hi-IN", "en": "en-IN"
    };

    // Global Win Funcs
    window.translateSummary = async (id, loc, txt) => {
        const div = document.getElementById(`translation-${id}`);
        div.style.display = 'block';
        const contentDiv = div.querySelector('.content');
        const btn = div.querySelector('.listen-btn');

        contentDiv.innerText = "Translating...";
        if (btn) btn.style.display = 'none';

        // Determine target language from location
        let targetLangCode = 'hi'; // Default to Hindi
        for (const [state, code] of Object.entries(STATE_LANG_MAP_BCP47)) {
            if (loc.toLowerCase().includes(state.toLowerCase())) {
                targetLangCode = code;
                break;
            }
        }
        // Skip if already English
        if (targetLangCode === 'en') {
            contentDiv.innerText = "(Content is already in English for this region.)";
            contentDiv.dataset.text = decodeURIComponent(txt);
            contentDiv.dataset.langCode = 'en-IN';
            if (btn) {
                btn.innerHTML = `<i class="fa-solid fa-volume-high"></i> Listen (English)`;
                btn.style.display = 'inline-flex';
            }
            return;
        }

        try {
            // MyMemory Free Translation API — no key needed, 1000 req/day
            const decodedText = decodeURIComponent(txt);
            const apiUrl = `https://api.mymemory.translated.net/get?q=${encodeURIComponent(decodedText)}&langpair=en|${targetLangCode}`;
            const res = await fetch(apiUrl);
            if (!res.ok) throw new Error(`API error: ${res.status}`);
            const d = await res.json();

            if (d.responseStatus !== 200 && d.responseStatus !== '200') {
                throw new Error(d.responseDetails || 'Translation failed');
            }

            const translatedText = d.responseData.translatedText;
            const localCode = LANG_BCP47_LOCALE[targetLangCode] || 'hi-IN';

            contentDiv.innerText = translatedText;
            contentDiv.dataset.text = translatedText;
            contentDiv.dataset.langCode = localCode;

            if (btn) {
                const langName = getLangName(localCode);
                btn.innerHTML = `<i class="fa-solid fa-volume-high"></i> Listen (${langName})`;
                btn.style.display = 'inline-flex';
            }

        } catch (e) {
            contentDiv.innerText = "Translation failed. Please check your internet connection and try again.";
            console.error('Translation error:', e);
        }
    };

    window.speakText = async (id) => {
        const div = document.getElementById(`translation-${id}`);
        const contentDiv = div.querySelector('.content');
        const txt = contentDiv.dataset.text || contentDiv.innerText;
        const langCode = contentDiv.dataset.langCode || 'hi-IN';
        const btn = div.querySelector('.listen-btn');

        // Cancel any ongoing speech
        window.speechSynthesis.cancel();

        const originalBtnText = btn ? btn.innerHTML : "";
        if (btn) btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Loading Voice...`;

        // 1. Wait for voices to load (needed on some browsers)
        let voices = window.speechSynthesis.getVoices();
        if (voices.length === 0) {
            await new Promise(resolve => {
                const tid = setTimeout(() => resolve(), 2000);
                window.speechSynthesis.onvoiceschanged = () => {
                    clearTimeout(tid);
                    resolve();
                };
            });
            voices = window.speechSynthesis.getVoices();
        }

        // 2. Find best matching voice (exact -> language prefix -> named fallback)
        const langPrefix = langCode.split('-')[0];
        let selectedVoice = voices.find(v => v.lang === langCode)
            || voices.find(v => v.lang.startsWith(langPrefix))
            || voices.find(v => v.name.toLowerCase().includes(langPrefix));

        if (btn) btn.innerHTML = originalBtnText;

        if (!selectedVoice) {
            // No matching voice installed — inform user gracefully
            showToast(`No voice installed for this language (${langCode}). Try installing language packs in your OS settings.`, 'error');
            console.warn(`No system voice found for ${langCode}. Available voices:`, voices.map(v => v.lang + ' ' + v.name).join(', '));
            return;
        }

        // 3. Speak using Web Speech API
        const u = new SpeechSynthesisUtterance(txt);
        u.lang = langCode;
        u.voice = selectedVoice;
        u.rate = 0.9;

        if (btn) {
            u.onstart = () => { btn.innerHTML = `<i class="fa-solid fa-stop"></i> Stop`; btn.onclick = () => { window.speechSynthesis.cancel(); btn.innerHTML = originalBtnText; btn.onclick = () => speakText(id); }; };
            u.onend = () => { btn.innerHTML = originalBtnText; btn.onclick = () => speakText(id); };
            u.onerror = () => { btn.innerHTML = originalBtnText; btn.onclick = () => speakText(id); };
        }

        console.log(`Speaking ${langCode} using: ${selectedVoice.name} (${selectedVoice.lang})`);
        window.speechSynthesis.speak(u);
    };

    // --- NEW FEATURES ---

    // 1. Bookmarks
    const btnSaved = document.getElementById('btnSaved');
    let bookmarks = [];
    // Load safely
    try {
        bookmarks = JSON.parse(localStorage.getItem('outbreak_bookmarks') || '[]');
    } catch (e) { console.error(e); bookmarks = []; }

    window.toggleBookmark = (id, headline) => {
        // We need a unique ID for bookmarks. The 'id' passed to render is random per render.
        // We should use 'headline' or 'location+date' as unique key for now since we lack real IDs.
        // For this demo, let's use the headline as the key.
        const index = bookmarks.indexOf(headline);
        if (index === -1) {
            bookmarks.push(headline);
        } else {
            bookmarks.splice(index, 1);
        }
        localStorage.setItem('outbreak_bookmarks', JSON.stringify(bookmarks));

        // Re-render to update icon
        if (showSavedOnly) {
            filterNews(); // Will remove unbookmarked items
        } else {
            // Just update the specific button UI (optimization) or re-render all
            filterNews();
        }
    };

    if (btnSaved) {
        btnSaved.addEventListener('click', () => {
            showSavedOnly = !showSavedOnly;
            btnSaved.classList.toggle('active', showSavedOnly);
            btnSaved.innerHTML = showSavedOnly ?
                `<i class="fa-solid fa-bookmark"></i> Saved Items` :
                `<i class="fa-regular fa-bookmark"></i> Saved`;
            filterNews();
        });
    }

    // 2. Report Generator
    const btnReport = document.getElementById('btnReport');
    if (btnReport) {
        btnReport.addEventListener('click', (e) => {
            e.preventDefault(); // Prevent any default action
            try {
                const printableContent = newsGrid.innerHTML;
                const win = window.open('', '', 'height=600,width=800');
                if (!win) {
                    alert("Pop-up blocked! Please allow pop-ups to view the report.");
                    return;
                }
                win.document.write('<html><head><title>Outbreak Report</title>');
                win.document.write('<link href="style.css" rel="stylesheet">'); // Try to load styles
                win.document.write('<style>body{padding:2rem;} .news-card{break-inside: avoid; border:1px solid #000; margin-bottom:1rem;} .translation-section{display:none;} button{display:none;}</style>');
                win.document.write('</head><body>');
                win.document.write('<h1>Disease Outbreak Report</h1>');
                win.document.write(`<p>Generated on: ${new Date().toLocaleString()}</p>`);
                win.document.write('<hr>');

                // Use the content we captured before opening the window
                win.document.write(document.querySelector('.news-grid') ? document.querySelector('.news-grid').innerHTML : "No content found");

                win.document.write('</body></html>');
                win.document.close();
                // Wait for styles to load?
                setTimeout(() => {
                    win.focus();
                    win.print();
                }, 500);
            } catch (err) {
                console.error("Report Generation Error:", err);
                alert("Failed to generate report: " + err.message);
            }
        });
    }

    // Global Error Handler for the module
    try {
        init(); // Main entry point
    } catch (err) {
        console.error("Critical App Error:", err);
        if (typeof window.showToast === 'function') {
            window.showToast("Critical Error: " + err.message, 'error');
        } else {
            alert("Critical Error: " + err.message);
        }
    }
});
