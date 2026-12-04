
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


// ==========================================
// Research Form Submission
// ==========================================

$('research-form').addEventListener('submit', async event => {

    // Prevent the browser's default form submission behavior.
    event.preventDefault();


    // --------------------------------------
    // Reset the Previous Research State
    // --------------------------------------

    // Disable the button to prevent duplicate requests.
    $('submit').disabled = true;

    // Hide previous results.
    $('results').hidden = true;

    // Clear the previous research result.
    result = null;

    // Reset the status message.
    $('status').className = '';

    $('status').textContent =
        'Research in progress… please wait.';


    // Reset all research-stage cards.
    document.querySelectorAll('[data-agent]').forEach(card => {
        card.classList.remove('done');

        card.querySelector('span').textContent =
            'Queued / running';
    });


    // --------------------------------------
    // Send Research Request to FastAPI
    // --------------------------------------

    try {

        // Send the company name to the backend.
        const response = await fetch('/research', {
            method: 'POST',

            headers: {
                'Content-Type': 'application/json'
            },

            body: JSON.stringify({
                company_name: $('company').value.trim()
            })
        });


        // Convert the backend response into JSON.
        const data = await response.json();


        // ----------------------------------
        // Handle Backend Errors
        // ----------------------------------

        if (!response.ok) {
            throw new Error(
                typeof data.detail === 'string'
                    ? data.detail
                    : 'Research request failed. Check company name and server logs.'
            );
        }


        // ----------------------------------
        // Display Successful Research Results
        // ----------------------------------

        showResult(data);


        // Update the final status message.
        $('status').textContent = data.status === 'partial'
            ? 'Research finished with warnings. Review the evidence below.'
            : 'Research finished.';


    } catch (error) {

        // Display the error message.
        $('status').className = 'error';

        $('status').textContent = error.message;


        // Mark all agent statuses as unavailable.
        document.querySelectorAll('[data-agent] span').forEach(span => {
            span.textContent = 'Status unavailable';
        });

    } finally {

        // Re-enable the research button regardless of success or failure.
        $('submit').disabled = false;
    }
});


// ==========================================
// Download Research Report
// ==========================================

$('download').addEventListener('click', () => {

    // Stop if no research result is available.
    if (!result) return;


    // --------------------------------------
    // Prepare Markdown Content
    // --------------------------------------

    // Combine the research report and evidence into one Markdown file.
    const content =
        result.report +
        '\n\n## Evidence\n' +
        result.evidence
            .map(row =>
                `[${row.id}] ${row.source}\n${JSON.stringify(row.data, null, 2)}`
            )
            .join('\n\n');


    // --------------------------------------
    // Generate Downloadable File
    // --------------------------------------

    // Create a temporary URL for the Markdown content.
    const url = URL.createObjectURL(
        new Blob([content], {
            type: 'text/markdown'
        })
    );


    // Create a temporary download link.
    const link = document.createElement('a');

    link.href = url;
    link.download = 'sales-research.md';


    // Trigger the file download.
    link.click();


    // Release the temporary URL.
    URL.revokeObjectURL(url);
});


// ==========================================
// Initialize Application
// ==========================================

// Check backend availability when the page loads.
checkHealth();
