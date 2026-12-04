
// All requests use the same FastAPI server.
// No API keys are exposed to the browser.


// ==========================================
// DOM Helper
// ==========================================

// Short helper function to select an HTML element by its ID.
const $ = id => document.getElementById(id);


// ==========================================
// Global State
// ==========================================

// Stores the latest research result.
let result = null;


// ==========================================
// Backend Health Check
// ==========================================

async function checkHealth() {
    try {
        // Send a request to check whether the backend is running.
        const response = await fetch('/health');

        if (!response.ok) {
            throw new Error('Backend unavailable');
        }

        // Convert the response into JSON.
        const data = await response.json();

        // Display the current application mode.
        $('mode').textContent = data.demo
            ? 'Demo mode — fictional data, no paid API calls.'
            : 'Live mode — Treg and OpenAI charges may apply.';

        // Enable the research button once the backend is available.
        $('submit').disabled = false;

    } catch (error) {
        // Display an error if the backend cannot be reached.
        $('mode').textContent =
            'Backend unavailable. Reload after starting FastAPI.';
    }
}


