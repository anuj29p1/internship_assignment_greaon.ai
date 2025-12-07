document.addEventListener('DOMContentLoaded', () => {
    // DOM Elements
    const videoInput = document.getElementById('videoInput');
    const processBtn = document.getElementById('processBtn');
    const statusArea = document.getElementById('statusArea');
    const statusText = document.getElementById('statusText');
    const taskIdDisplay = document.getElementById('taskIdDisplay');
    const mainContent = document.getElementById('mainContent');
    const videoPlayer = document.getElementById('videoPlayer');
    const transcriptBody = document.getElementById('transcriptBody');
    const searchInput = document.getElementById('searchInput');
    const searchBtn = document.getElementById('searchBtn');
    const downloadExcelBtn = document.getElementById('downloadExcelBtn');

    // Modal Elements
    const textModal = document.getElementById('textModal');
    const modalTextContent = document.getElementById('modalTextContent');
    const closeModalBtn = document.getElementById('closeModalBtn');
    const closeModalX = document.querySelector('.close-modal');

    // State
    let currentTaskId = null;
    let pollInterval = null;
    let segments = [];

    // Event Listeners
    processBtn.addEventListener('click', handleUpload);
    searchBtn.addEventListener('click', () => loadTranscript(currentTaskId, searchInput.value));
    searchInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') loadTranscript(currentTaskId, searchInput.value);
    });
    downloadExcelBtn.addEventListener('click', handleDownloadExcel);

    // Modal Close Events
    closeModalBtn.addEventListener('click', closeModal);
    closeModalX.addEventListener('click', closeModal);
    window.addEventListener('click', (e) => {
        if (e.target === textModal) closeModal();
    });

    // Video Time Update for Highlighting
    videoPlayer.addEventListener('timeupdate', highlightActiveRow);

    // --- Functions ---

    async function handleUpload() {
        const file = videoInput.files[0];
        if (!file) {
            alert("Please select a video file first.");
            return;
        }

        // Reset UI
        statusArea.classList.remove('hidden');
        statusText.textContent = "Uploading and Processing... (this may take a while)";
        statusText.style.color = "var(--text-color)";
        taskIdDisplay.textContent = "";
        mainContent.classList.add('hidden');
        processBtn.disabled = true;

        // Show video preview immediately
        const fileURL = URL.createObjectURL(file);
        videoPlayer.src = fileURL;

        const formData = new FormData();
        formData.append('file', file);

        try {
            const response = await fetch('/api/process', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.error || 'Upload failed');
            }

            const data = await response.json();
            currentTaskId = data.task_id;
            taskIdDisplay.textContent = `(ID: ${currentTaskId})`;

            // Start Polling
            startPolling(currentTaskId);

        } catch (error) {
            console.error(error);
            statusText.textContent = `Error: ${error.message}`;
            statusText.style.color = "red";
            processBtn.disabled = false;
        }
    }

    function startPolling(taskId) {
        if (pollInterval) clearInterval(pollInterval);

        pollInterval = setInterval(async () => {
            try {
                const response = await fetch(`/api/status/${taskId}`);
                if (!response.ok) return;

                const data = await response.json();
                const status = data.status;

                statusText.textContent = `Status: ${status.toUpperCase()}`;

                if (status === 'completed') {
                    clearInterval(pollInterval);
                    statusText.style.color = "var(--success-color)";
                    processBtn.disabled = false;

                    // Show Main Content
                    mainContent.classList.remove('hidden');

                    // Load Transcript
                    loadTranscript(taskId);
                } else if (status === 'failed' || status === 'error') {
                    clearInterval(pollInterval);
                    statusText.style.color = "red";
                    processBtn.disabled = false;
                }

            } catch (error) {
                console.error("Polling error:", error);
            }
        }, 2000);
    }

    async function loadTranscript(taskId, query = '') {
        if (!taskId) return;

        let url = `/api/transcript/${taskId}`;
        if (query) {
            url += `?q=${encodeURIComponent(query)}`;
        }

        try {
            const response = await fetch(url);
            if (!response.ok) throw new Error('Failed to load transcript');

            const data = await response.json();
            segments = data.segments;
            renderTranscript(segments);

        } catch (error) {
            console.error(error);
            transcriptBody.innerHTML = `<tr><td colspan="3" style="color:red;">Error loading transcript</td></tr>`;
        }
    }

    function renderTranscript(segmentsData) {
        transcriptBody.innerHTML = '';

        if (segmentsData.length === 0) {
            transcriptBody.innerHTML = `<tr><td colspan="3" style="text-align:center; color:var(--text-muted);">No transcript found.</td></tr>`;
            return;
        }

        segmentsData.forEach(segment => {
            const tr = document.createElement('tr');
            tr.dataset.start = segment.start_ts;
            tr.dataset.end = segment.end_ts;

            // Format Time
            const startTime = formatTime(segment.start_ts);

            // Snippet
            const snippet = segment.text.length > 80 ? segment.text.substring(0, 80) + '...' : segment.text;

            tr.innerHTML = `
                <td class="time-cell">${startTime}</td>
                <td>${escapeHtml(snippet)}</td>
                <td>
                    <button class="btn sm-btn secondary-btn view-text-btn">View Full Text</button>
                </td>
            `;

            // Row Click -> Seek Video
            tr.addEventListener('click', (e) => {
                // Don't seek if clicking the button (handled separately, but let's allow seek too?)
                // Actually, let's seek on row click, and open modal on button click.
                if (!e.target.classList.contains('view-text-btn')) {
                    seekVideo(segment.start_ts);
                }
            });

            // Button Click -> Open Modal
            const viewBtn = tr.querySelector('.view-text-btn');
            viewBtn.addEventListener('click', (e) => {
                e.stopPropagation(); // Prevent row click seek if desired, or let it happen.
                // Let's seek AND open modal so they see context.
                seekVideo(segment.start_ts);
                openModal(segment.text);
            });

            transcriptBody.appendChild(tr);
        });
    }

    function formatTime(ms) {
        const totalSeconds = Math.floor(ms / 1000);
        const minutes = Math.floor(totalSeconds / 60);
        const seconds = totalSeconds % 60;
        return `${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
    }

    function seekVideo(ms) {
        if (videoPlayer) {
            videoPlayer.currentTime = ms / 1000;
            videoPlayer.play();
        }
    }

    function highlightActiveRow() {
        if (!segments.length) return;

        const currentTimeMs = videoPlayer.currentTime * 1000;
        const rows = transcriptBody.querySelectorAll('tr');

        rows.forEach(row => {
            const start = parseInt(row.dataset.start);
            const end = parseInt(row.dataset.end);

            // Simple logic: if current time is within segment
            // Or if it's the closest previous segment?
            // Let's stick to "within segment" for now.
            if (currentTimeMs >= start && currentTimeMs <= end) {
                row.classList.add('active-row');
                // Optional: Scroll into view if needed
                // row.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
            } else {
                row.classList.remove('active-row');
            }
        });
    }

    function handleDownloadExcel() {
        if (!currentTaskId) return;
        window.location.href = `/api/report/excel?task_id=${currentTaskId}&type=transcript`;
    }

    // Modal Functions
    function openModal(text) {
        modalTextContent.textContent = text;
        textModal.classList.remove('hidden');
    }

    function closeModal() {
        textModal.classList.add('hidden');
    }

    function escapeHtml(text) {
        if (!text) return "";
        return text
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }
});
