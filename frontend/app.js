document.addEventListener('DOMContentLoaded', () => {
    // API Configuration
    const API_BASE = '/api';

    // DOM Elements
    const fileDropZone = document.getElementById('file-drop-zone');
    const fileUploader = document.getElementById('file-uploader');
    const fileNamePreview = document.getElementById('file-name-preview');
    const selectedFileName = document.getElementById('selected-file-name');
    const btnClearFile = document.getElementById('btn-clear-file');
    
    const ingestForm = document.getElementById('ingest-form');
    const btnIngest = document.getElementById('btn-ingest');
    const ingestStatusBox = document.getElementById('ingest-status-box');
    const statusDocId = document.getElementById('status-doc-id');
    const statParents = document.getElementById('stat-parents');
    const statChildren = document.getElementById('stat-children');

    const queryForm = document.getElementById('query-form');
    const btnQuery = document.getElementById('btn-query');
    
    const outputPlaceholder = document.getElementById('output-placeholder');
    const outputWorkspace = document.getElementById('output-workspace');
    
    const confidenceBarFill = document.getElementById('confidence-bar-fill');
    const confidenceValue = document.getElementById('confidence-value');
    const synthesizedAnswer = document.getElementById('synthesized-answer');
    
    const contradictionAlertCard = document.getElementById('contradiction-alert-card');
    const contradictionDetails = document.getElementById('contradiction-details');
    
    const timelineEventsList = document.getElementById('timeline-events-list');
    const sourcesList = document.getElementById('sources-list');

    let activeFile = null;
    const backendStatusBadge = document.getElementById('backend-status-badge');

    async function checkBackendHealth() {
        if (!backendStatusBadge) return;
        try {
            const response = await fetch(`${API_BASE}/health`);
            if (!response.ok) throw new Error('Health check failed');
            const data = await response.json();
            const qdrantLabel = data.qdrant === 'connected'
                ? 'Qdrant Connected'
                : data.qdrant === 'in-memory'
                    ? 'In-Memory Mode'
                    : 'Qdrant Offline';
            backendStatusBadge.innerHTML = `<i class="fa-solid fa-circle"></i> ${qdrantLabel}`;
            backendStatusBadge.classList.remove('badge-error');
        } catch {
            backendStatusBadge.innerHTML = '<i class="fa-solid fa-circle"></i> Backend Offline';
            backendStatusBadge.classList.add('badge-error');
        }
    }

    checkBackendHealth();

    // --- File Drag-and-Drop Event Listeners ---
    fileDropZone.addEventListener('click', () => fileUploader.click());
    
    fileDropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        fileDropZone.classList.add('dragover');
    });

    fileDropZone.addEventListener('dragleave', () => {
        fileDropZone.classList.remove('dragover');
    });

    fileDropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        fileDropZone.classList.remove('dragover');
        if (e.dataTransfer.files.length > 0) {
            handleFileSelect(e.dataTransfer.files[0]);
        }
    });

    fileUploader.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFileSelect(e.target.files[0]);
        }
    });

    btnClearFile.addEventListener('click', (e) => {
        e.stopPropagation();
        clearSelectedFile();
    });

    function handleFileSelect(file) {
        activeFile = file;
        selectedFileName.textContent = file.name;
        fileDropZone.style.display = 'none';
        fileNamePreview.style.display = 'flex';
        fileUploader.required = false;
    }

    function clearSelectedFile() {
        activeFile = null;
        fileUploader.value = '';
        selectedFileName.textContent = '';
        fileDropZone.style.display = 'flex';
        fileNamePreview.style.display = 'none';
        fileUploader.required = true;
    }

    // --- Document Ingestion Submission ---
    ingestForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        if (!activeFile) {
            alert('Please select a file to ingest first!');
            return;
        }

        const team = document.getElementById('team-input').value.trim();
        const source = document.getElementById('source-input').value.trim();

        // UI loading state
        setBtnLoading(btnIngest, true);
        ingestStatusBox.style.display = 'none';

        const formData = new FormData();
        formData.append('file', activeFile);
        formData.append('team', team);
        formData.append('source', source);

        try {
            const response = await fetch(`${API_BASE}/ingest`, {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || 'Ingestion failed');
            }

            const data = await response.json();

            // Render stats
            statusDocId.textContent = `DOC-ID: ${data.document_id.slice(0, 8)}...`;
            statParents.textContent = data.parent_chunks_created;
            statChildren.textContent = data.child_chunks_created;
            ingestStatusBox.style.display = 'flex';
            
            // Clear file form field
            clearSelectedFile();
            
        } catch (err) {
            console.error(err);
            alert(`Ingestion Error: ${err.message}`);
        } finally {
            setBtnLoading(btnIngest, false);
        }
    });

    // --- Memory Query Submission ---
    queryForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const queryText = document.getElementById('query-input').value.trim();
        const teamFilter = document.getElementById('query-team-filter').value.trim();

        // UI loading state
        setBtnLoading(btnQuery, true);

        try {
            const payload = {
                query: queryText
            };
            if (teamFilter) {
                payload.team_filter = teamFilter;
            }

            const response = await fetch(`${API_BASE}/query`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(payload)
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || 'Query execution failed');
            }

            const data = await response.json();
            renderQueryResult(data);

        } catch (err) {
            console.error(err);
            alert(`Query Error: ${err.message}`);
        } finally {
            setBtnLoading(btnQuery, false);
        }
    });

    // --- Helper to toggle button loading indicators ---
    function setBtnLoading(button, isLoading) {
        const textSpan = button.querySelector('.btn-text');
        const loaderSpan = button.querySelector('.btn-loader');
        
        if (isLoading) {
            button.disabled = true;
            textSpan.style.display = 'none';
            loaderSpan.style.display = 'flex';
        } else {
            button.disabled = false;
            textSpan.style.display = 'block';
            loaderSpan.style.display = 'none';
        }
    }

    // --- Render Query Response Results ---
    function renderQueryResult(data) {
        // Hide placeholder and show workspace
        outputPlaceholder.style.display = 'none';
        outputWorkspace.style.display = 'flex';

        // 1. Render Confidence Score
        const confidencePercentage = Math.round(data.confidence_score * 100);
        confidenceBarFill.style.width = `${confidencePercentage}%`;
        confidenceValue.textContent = `${confidencePercentage}%`;
        
        // 2. Render Synthesized Answer with inline citations highlighted
        let formattedAnswer = data.answer;
        // Simple regex replace for citations like [1] or [2]
        formattedAnswer = formattedAnswer.replace(/(\[\d+\])/g, '<mark>$1</mark>');
        synthesizedAnswer.innerHTML = formattedAnswer;

        // 3. Render Contradiction alerts
        if (data.detected_contradictions && data.detected_contradictions.is_detected) {
            contradictionDetails.textContent = data.detected_contradictions.details;
            contradictionAlertCard.style.display = 'flex';
        } else {
            contradictionAlertCard.style.display = 'none';
        }

        // 4. Render Chronological Timeline
        timelineEventsList.innerHTML = '';
        if (data.reconstructed_timeline && data.reconstructed_timeline.length > 0) {
            data.reconstructed_timeline.forEach((event, index) => {
                const item = document.createElement('div');
                item.className = 'timeline-event-item';
                item.style.animationDelay = `${index * 0.1}s`;

                item.innerHTML = `
                    <div class="timeline-dot"></div>
                    <div class="timeline-event-header">
                        <span class="timeline-date">${escapeHTML(event.date)}</span>
                        <span class="timeline-source"><i class="fa-solid fa-file-shield"></i> ${escapeHTML(event.source)}</span>
                    </div>
                    <p class="timeline-desc">${escapeHTML(event.event)}</p>
                `;
                timelineEventsList.appendChild(item);
            });
        } else {
            timelineEventsList.innerHTML = '<p class="timeline-hint">No dated timeline events extracted.</p>';
        }

        // 5. Render Sources
        sourcesList.innerHTML = '';
        if (data.sources && data.sources.length > 0) {
            data.sources.forEach((src) => {
                const item = document.createElement('div');
                item.className = 'source-item';

                item.innerHTML = `
                    <div class="source-item-meta">
                        <div class="source-title-group">
                            <i class="fa-regular fa-file-code text-blue"></i>
                            <span>${escapeHTML(src.source)}</span>
                            <span class="source-team-badge">${escapeHTML(src.team)}</span>
                        </div>
                        <span class="source-score">RRF Score: ${src.score.toFixed(4)}</span>
                    </div>
                    <p class="source-snippet">${escapeHTML(src.snippet)}</p>
                `;
                sourcesList.appendChild(item);
            });
        } else {
            sourcesList.innerHTML = '<p class="timeline-hint">No source document chunks found.</p>';
        }
    }

    // Helper to escape HTML tags to avoid XSS
    function escapeHTML(str) {
        if (!str) return '';
        return str
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#039;');
    }
});
