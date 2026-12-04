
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


// ==========================================
// Display Research Results
// ==========================================

function showResult(data) {

    // Store the research result globally for later use,
    // such as downloading the report.
    result = data;


    // --------------------------------------
    // Display Company Information
    // --------------------------------------

    $('result-title').textContent = data.company;

    $('cost').textContent =
        `Recorded Treg cost: $${Number(data.treg_cost_usd).toFixed(6)} · ${data.status}`;

    // Display the generated research report.
    $('report').textContent = data.report;


    // --------------------------------------
    // Display Warnings
    // --------------------------------------

    // Clear previously displayed warnings.
    $('warnings').replaceChildren();

    // Create and display a paragraph for every warning.
    for (const warning of data.warnings) {
        const p = document.createElement('p');

        p.className = 'warning';
        p.textContent = warning;

        $('warnings').append(p);
    }


    // --------------------------------------
    // Display Evidence and Sources
    // --------------------------------------

    // Clear previously displayed evidence.
    $('evidence').replaceChildren();

    // Loop through all evidence records.
    for (const row of data.evidence) {

        // Create a collapsible details element.
        const details = document.createElement('details');

        // Create the heading for the evidence record.
        const summary = document.createElement('summary');

        summary.textContent = `[${row.id}] ${row.source}`;

        // Create a preformatted block for the evidence data.
        const pre = document.createElement('pre');

        // Convert the evidence object into readable JSON.
        pre.textContent = JSON.stringify(row.data, null, 2);

        // Add the heading and data inside the details element.
        details.append(summary, pre);

        // Add the complete evidence record to the page.
        $('evidence').append(details);
    }


    // --------------------------------------
    // Display Treg API Call Log
    // --------------------------------------

    $('calls').textContent = JSON.stringify(data.calls, null, 2);


    // --------------------------------------
    // Update Research Agent Stages
    // --------------------------------------

    // Select all research-stage cards.
    document.querySelectorAll('[data-agent]').forEach(card => {

        // Check whether this agent is listed as completed.
        const done = data.completed.includes(card.dataset.agent);

        // Add or remove the completed CSS class.
        card.classList.toggle('done', done);

        // Update the stage status text.
        card.querySelector('span').textContent = done
            ? 'Stage finished'
            : 'Not completed';
    });


    // Make the results section visible.
    $('results').hidden = false;
}


