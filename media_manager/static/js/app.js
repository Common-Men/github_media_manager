const toastElement = document.getElementById('toast');
let deferredPrompt = null;

function getCookie(name) {
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    return parts.length === 2 ? parts.pop().split(';').shift() : '';
}

function showToast(message) {
    if (!toastElement) return;
    toastElement.textContent = message;
    toastElement.classList.add('show');
    toastElement.classList.remove('hidden');
    setTimeout(() => {
        toastElement.classList.remove('show');
        toastElement.classList.add('hidden');
    }, 3000);
}

function apiGet(url, params = {}) {
    const query = new URLSearchParams(params).toString();
    return fetch(query ? `${url}?${query}` : url, {
        credentials: 'same-origin',
    }).then(res => res.json());
}

function apiPost(url, formData) {
    return fetch(url, {
        method: 'POST',
        credentials: 'same-origin',
        headers: {
            'X-CSRFToken': getCookie('csrftoken'),
        },
        body: formData,
    }).then(res => res.json());
}

function apiPostJson(url, payload) {
    return fetch(url, {
        method: 'POST',
        credentials: 'same-origin',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken'),
        },
        body: JSON.stringify(payload),
    }).then(res => res.json());
}

function loadTheme() {
    const stored = localStorage.getItem('theme');
    const root = document.documentElement;
    const theme = stored || 'light';
    root.setAttribute('data-theme', theme);
}

function toggleTheme() {
    const root = document.documentElement;
    const current = root.getAttribute('data-theme');
    const next = current === 'dark' ? 'light' : 'dark';
    root.setAttribute('data-theme', next);
    localStorage.setItem('theme', next);
}

function registerThemeButtons() {
    document.querySelectorAll('#theme-toggle, #theme-toggle-settings').forEach(button => {
        if (!button) return;
        button.addEventListener('click', () => {
            toggleTheme();
            showToast('Theme updated.');
        });
    });
}

function registerServiceWorker() {
    if ('serviceWorker' in navigator) {
        window.addEventListener('load', () => {
            navigator.serviceWorker.register('/static/service-worker.js').then(() => {
                console.log('Service worker registered');
            }).catch(console.error);
        });
    }
    window.addEventListener('beforeinstallprompt', event => {
        event.preventDefault();
        deferredPrompt = event;
    });
}

function installApp() {
    if (!deferredPrompt) {
        showToast('Install prompt not available.');
        return;
    }
    deferredPrompt.prompt();
    deferredPrompt.userChoice.then(choice => {
        if (choice.outcome === 'accepted') {
            showToast('App installed successfully.');
        }
        deferredPrompt = null;
    });
}

function initDashboard() {
    const repoGrid = document.getElementById('repo-grid');
    const emptyState = document.getElementById('repo-empty');
    const searchInput = document.getElementById('repo-search');
    const visibilitySelect = document.getElementById('repo-visibility');
    const sortSelect = document.getElementById('repo-sort');

    async function refresh() {
        const repos = await apiGet('/api/repos/', {
            search: searchInput.value,
            visibility: visibilitySelect.value,
            sort: sortSelect.value,
        });
        repoGrid.innerHTML = '';
        if (!repos.repos || repos.repos.length === 0) {
            emptyState.classList.remove('hidden');
            return;
        }
        emptyState.classList.add('hidden');
        repos.repos.forEach(repo => {
            const card = document.createElement('article');
            card.className = 'card';
            card.innerHTML = `
                <h3>${repo.name}</h3>
                <p>${repo.description || 'No description available.'}</p>
                <small>${repo.full_name}</small>
                <small>${repo.private ? 'Private' : 'Public'} · Updated ${new Date(repo.updated_at).toLocaleString()}</small>
                <a class="link-button" href="/explorer/?repo=${encodeURIComponent(repo.full_name)}&branch=${encodeURIComponent(repo.default_branch)}">Open Explorer</a>
            `;
            repoGrid.appendChild(card);
        });
    }

    [searchInput, visibilitySelect, sortSelect].forEach(control => {
        control.addEventListener('change', refresh);
        control.addEventListener('input', refresh);
    });
    refresh();
}

function initExplorer() {
    const repoQuery = document.getElementById('repo-query');
    const repoBranch = document.getElementById('repo-branch');
    const scanButton = document.getElementById('scan-repo');
    const status = document.getElementById('scan-status');
    const mediaContent = document.getElementById('media-content');
    const tabs = document.querySelectorAll('.tab-button');
    const uploadZone = document.createElement('div');
    uploadZone.className = 'upload-zone';
    uploadZone.innerHTML = `
        <p>Drag & drop files here or <button id="browse-files" class="secondary-button" type="button">Browse files</button></p>
        <input id="upload-input" type="file" multiple>
    `;
    mediaContent.parentElement.insertBefore(uploadZone, mediaContent);

    const fileInput = uploadZone.querySelector('#upload-input');
    const browseFiles = uploadZone.querySelector('#browse-files');
    let currentTab = 'images';
    let currentRepo = '';
    let currentBranch = '';
    let scanData = null;

    function highlightTab(selected) {
        tabs.forEach(button => {
            button.classList.toggle('active', button.dataset.tab === selected);
        });
    }

    const quoteControls = document.getElementById('quote-controls');
    const quoteFileSelect = document.getElementById('quote-file-select');
    const refreshQuotesButton = document.getElementById('refresh-quotes');
    let quoteData = [];
    let currentQuotePath = '';

    function renderQuoteEditor() {
        if (!quoteData || !currentQuotePath) {
            mediaContent.innerHTML = '<div class="section-status">Select a quotes file to start editing.</div>';
            return;
        }
        mediaContent.innerHTML = '';
        const editor = document.createElement('section');
        editor.className = 'card';
        editor.innerHTML = `
            <h3>Quotes editor</h3>
            <p>Editing <strong>${currentQuotePath}</strong></p>
            <div id="quote-items" class="quote-items"></div>
            <div class="settings-row" style="margin-top:1rem;">
                <button id="add-quote" class="secondary-button" type="button">Add Quote</button>
                <button id="save-quotes" class="primary-button" type="button">Save Quotes</button>
            </div>
        `;
        mediaContent.appendChild(editor);
        const quoteItems = editor.querySelector('#quote-items');
        quoteItems.innerHTML = '';

        quoteData.forEach((quote, index) => {
            const item = document.createElement('div');
            item.className = 'card';
            item.innerHTML = `
                <p><strong>Quote:</strong> ${quote.quote || quote.text || ''}</p>
                <p><strong>Author:</strong> ${quote.author || ''}</p>
                <div style="display:flex;gap:0.5rem;flex-wrap:wrap;">
                    <button class="secondary-button" data-edit="${index}" type="button">Edit</button>
                    <button class="danger-button" data-delete="${index}" type="button">Delete</button>
                </div>
            `;
            quoteItems.appendChild(item);
        });

        quoteItems.querySelectorAll('button[data-edit]').forEach(button => {
            button.addEventListener('click', () => {
                const index = Number(button.dataset.edit);
                const current = quoteData[index];
                const quoteText = prompt('Quote', current.quote || current.text || '');
                const quoteAuthor = prompt('Author', current.author || '');
                if (quoteText !== null) {
                    quoteData[index] = {quote: quoteText, author: quoteAuthor || 'Unknown'};
                    renderQuoteEditor();
                }
            });
        });
        quoteItems.querySelectorAll('button[data-delete]').forEach(button => {
            button.addEventListener('click', () => {
                const index = Number(button.dataset.delete);
                quoteData.splice(index, 1);
                renderQuoteEditor();
            });
        });

        editor.querySelector('#add-quote').addEventListener('click', () => {
            const quoteText = prompt('Quote text');
            if (!quoteText) return;
            const authorText = prompt('Author', 'Unknown');
            quoteData.push({quote: quoteText, author: authorText || 'Unknown'});
            renderQuoteEditor();
        });

        editor.querySelector('#save-quotes').addEventListener('click', async () => {
            if (!currentRepo || !currentQuotePath) {
                showToast('No repository or quote file selected.');
                return;
            }
            const payload = {
                repo_full_name: currentRepo,
                branch: currentBranch,
                path: currentQuotePath,
                quotes: quoteData,
            };
            const response = await apiPostJson('/api/quotes/', payload);
            if (response.success) {
                showToast('Quotes saved successfully.');
            } else {
                showToast(response.error || 'Unable to save quotes.');
            }
        });
    }

    function setQuoteFileOptions() {
        if (!scanData || !scanData.quotes?.length) {
            quoteControls?.classList.add('hidden');
            return;
        }
        quoteControls?.classList.remove('hidden');
        quoteFileSelect.innerHTML = scanData.quotes.map(item => `<option value="${item.path}">${item.path}</option>`).join('');
        if (!currentQuotePath) {
            currentQuotePath = scanData.quotes[0]?.path;
        }
        quoteFileSelect.value = currentQuotePath;
    }

    async function loadQuoteFile(path) {
        if (!currentRepo) {
            showToast('Please scan a repository first.');
            return;
        }
        currentQuotePath = path;
        const response = await apiGet('/api/quotes/', {
            repo_full_name: currentRepo,
            branch: currentBranch,
            path,
        });
        if (response.quotes) {
            quoteData = response.quotes;
            renderQuoteEditor();
        } else {
            mediaContent.innerHTML = '<div class="section-status">Failed to load quotes data.</div>';
        }
    }

    function renderItems(category) {
        quoteControls?.classList.add('hidden');
        if (!scanData) {
            mediaContent.innerHTML = '<p class="section-status">Scan a repository to see media and data files.</p>';
            return;
        }
        if (category === 'quotes') {
            setQuoteFileOptions();
            if (scanData.quotes?.length) {
                loadQuoteFile(currentQuotePath || scanData.quotes[0].path);
                return;
            }
            mediaContent.innerHTML = '<div class="section-status">No quote files were discovered in this repository.</div>';
            return;
        }
        const items = scanData[category] || [];
        if (!items.length) {
            mediaContent.innerHTML = `<div class="section-status">No ${category} found in this repository.</div>`;
            return;
        }
        mediaContent.innerHTML = '';
        items.forEach(item => {
            const card = document.createElement('article');
            card.className = 'card';
            const details = category === 'images'
                ? `<img src="${item.url}" alt="${item.name}" loading="lazy" style="width:100%;border-radius:16px;object-fit:cover;max-height:180px;">`
                : '';
            card.innerHTML = `
                ${details}
                <h3>${item.name}</h3>
                <p>Path: ${item.path}</p>
                <small>${item.size_kb} KB</small>
                <div style="display:flex;gap:0.5rem;flex-wrap:wrap;margin-top:0.75rem;">
                    <a class="link-button" href="${item.url}" target="_blank" rel="noreferrer">Open Raw</a>
                    <button class="secondary-button" type="button" data-copy="${item.url}">Copy URL</button>
                </div>
            `;
            mediaContent.appendChild(card);
        });
        mediaContent.querySelectorAll('button[data-copy]').forEach(button => {
            button.addEventListener('click', event => {
                navigator.clipboard.writeText(event.target.dataset.copy);
                showToast('URL copied to clipboard.');
            });
        });
    }

    async function scanRepository() {
        if (!repoQuery.value.trim()) {
            showToast('Please enter a repository full name.');
            return;
        }
        currentRepo = repoQuery.value.trim();
        currentBranch = repoBranch.value.trim();
        status.textContent = 'Scanning repository...';
        mediaContent.innerHTML = '';
        try {
            const data = await apiGet('/api/repository/scan/', {
                repo_full_name: currentRepo,
                branch: currentBranch,
            });
            scanData = data;
            status.textContent = `Found ${data.images.length} images, ${data.audio.length} audio items, ${data.quotes.length} quote files.`;
            renderItems(currentTab);
        } catch (err) {
            status.textContent = 'Unable to scan repository. Please check the repository name and permissions.';
        }
    }

    tabs.forEach(button => {
        button.addEventListener('click', () => {
            currentTab = button.dataset.tab;
            highlightTab(currentTab);
            renderItems(currentTab);
        });
    });

    quoteFileSelect?.addEventListener('change', event => {
        const path = event.target.value;
        if (path) {
            loadQuoteFile(path);
        }
    });

    refreshQuotesButton?.addEventListener('click', () => {
        if (currentQuotePath) {
            loadQuoteFile(currentQuotePath);
        }
    });

    scanButton.addEventListener('click', scanRepository);

    browseFiles.addEventListener('click', () => fileInput.click());
    fileInput.addEventListener('change', async () => {
        if (!fileInput.files.length) return;
        for (const file of fileInput.files) {
            await uploadFile(file);
        }
    });

    ['dragover', 'dragenter'].forEach(eventName => {
        uploadZone.addEventListener(eventName, event => {
            event.preventDefault();
            uploadZone.classList.add('dragover');
        });
    });
    ['dragleave', 'drop'].forEach(eventName => {
        uploadZone.addEventListener(eventName, event => {
            event.preventDefault();
            uploadZone.classList.remove('dragover');
        });
    });
    uploadZone.addEventListener('drop', async event => {
        const files = Array.from(event.dataTransfer.files || []);
        for (const file of files) {
            await uploadFile(file);
        }
    });

    async function uploadFile(file) {
        if (!currentRepo) {
            showToast('Scan a repository before uploading.');
            return;
        }
        const path = `${file.name}`;
        const formData = new FormData();
        formData.append('repo_full_name', currentRepo);
        formData.append('branch', currentBranch);
        formData.append('target_path', path);
        formData.append('file', file);
        const response = await apiPost('/api/upload/', formData);
        if (response.success) {
            showToast(`${file.name} uploaded successfully.`);
            scanRepository();
        } else {
            showToast(response.error || 'Upload failed.');
        }
    }

    const urlParams = new URLSearchParams(window.location.search);
    const preRepo = urlParams.get('repo');
    const preBranch = urlParams.get('branch');
    if (preRepo) {
        repoQuery.value = preRepo;
        repoBranch.value = preBranch || '';
        scanRepository();
    }
    highlightTab(currentTab);
}

function initSettings() {
    document.getElementById('clear-cache')?.addEventListener('click', async () => {
        await apiPost('/api/settings/clear-cache/', new FormData());
        showToast('Local cache cleared.');
    });
    document.getElementById('install-app')?.addEventListener('click', installApp);
}

function initPage() {
    loadTheme();
    registerThemeButtons();
    registerServiceWorker();
    const path = window.location.pathname;
    if (path.startsWith('/dashboard/')) {
        initDashboard();
    }
    if (path.startsWith('/explorer/')) {
        initExplorer();
    }
    if (path.startsWith('/settings/')) {
        initSettings();
    }
}

initPage();
