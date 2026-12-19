const runDate = document.getElementById("runDate");

const totalCustomers = document.getElementById("totalCustomers");
const succeeded = document.getElementById("succeeded");
const failed = document.getElementById("failed");
const missingReadings = document.getElementById("missingReadings");

const customerTable = document.getElementById("customerTable");
const usageModal = document.getElementById("usageModal");

// Load dashboard data.
async function loadDashboard(date) {
    if (!date) {
        date = runDate.value;
    }

    if (!date) {
        return;
    }

    try {
        const response = await fetch(`/runs/${date}`);

        if (!response.ok) {
            throw new Error(
                response.status === 404
                    ? "No ingestion results found for this date."
                    : "Failed to load dashboard."
            );
        }

        const data = await response.json();

        displaySummary(data);
        displayCustomers(data.customers);

    } catch (error) {
        console.error(error);
        alert(error.message);
    }
}

// Display dashboard summary.
function displaySummary(data) {
    totalCustomers.textContent = data.total_customers;
    succeeded.textContent = data.succeeded;
    failed.textContent = data.failed;
    missingReadings.textContent = data.total_missing_readings;
}

// Display customer ingestion status.
function displayCustomers(customers) {
    customerTable.innerHTML = "";

    customers.forEach(customer => {
        const row = document.createElement("tr");

        if (!customer.succeeded) {
            row.classList.add("failed");
        }

        row.innerHTML = `
            <td>${customer.customer_id}</td>
            <td>${customer.meter_id}</td>
            <td>
                <span class="${customer.succeeded ? "status-success" : "status-failed"}">
                    ${customer.succeeded ? "Succeeded" : "Failed"}
                </span>
            </td>
            <td>${customer.missing_readings ?? "Unknown"}</td>
            <td>${customer.last_error ?? "-"}</td>
            <td>
                <button
                    class="view-usage-button"
                    ${!customer.succeeded ? "disabled" : ""}
                >
                    View Hourly Usage
                </button>
            </td>
        `;

        const usageButton = row.querySelector(".view-usage-button");
        if (customer.succeeded) {
            usageButton.addEventListener("click", () => {
                loadCustomerUsage(customer.customer_id);
            });
        }

        customerTable.appendChild(row);
    });
}

// Load available ingestion dates.
document.addEventListener("DOMContentLoaded", loadAvailableDates);

async function loadAvailableDates() {
    try {
        const response = await fetch("/runs");

        if (!response.ok) {
            throw new Error("Failed to load available dates.");
        }

        const dates = await response.json();

        runDate.innerHTML = "";

        if (dates.length === 0) {
            runDate.innerHTML = '<option value="">No dates available</option>';
            return;
        }

        dates.forEach(date => {
            const option = document.createElement("option");

            option.value = date;
            option.textContent = new Date(date + "T00:00:00")
                .toLocaleDateString("en-US", {
                    year: "numeric",
                    month: "long",
                    day: "numeric"
                });

            runDate.appendChild(option);
        });

        runDate.value = dates[0];

        await loadDashboard(dates[0]);

    } catch (error) {
        runDate.innerHTML = '<option value="">Failed to load dates</option>';
        console.error(error);
    }
}

// Load customer usage and display it in a modal.
async function loadCustomerUsage(customerId) {
    const date = runDate.value;

    if (!customerId || !date) {
        return;
    }

    try {
        const response = await fetch(
            `/customers/${customerId}/usage?date=${date}`
        );

        if (!response.ok) {
            throw new Error("Failed to load customer usage.");
        }

        const data = await response.json();

        displayUsageSummary(data);
        displayHourlyUsage(data.hourly_usage);

        usageModal.classList.add("show");

    } catch (error) {
        console.error(error);
        alert(error.message);
    }
}

// Display customer usage summary.
function displayUsageSummary(data) {
    document.getElementById("usageSummary").textContent =
        `Customer ${data.customer_id} | ` +
        `Date: ${data.date} | ` +
        `Total Consumption: ${data.total_kwh} kWh | ` +
        `Total Readings: ${data.total_readings}`;
}

// Render hourly usage bars.
function displayHourlyUsage(hours) {
    const chart = document.getElementById("usageChart");

    chart.innerHTML = "";

    if (!hours || hours.length === 0) {
        chart.textContent = "No hourly usage data available.";
        return;
    }

    const maxKwh = Math.max(
        ...hours.map(hour => hour.kwh),
        0.1
    );

    hours.forEach(hour => {
        const container = document.createElement("div");
        container.classList.add("hour-container");

        const label = document.createElement("div");
        label.classList.add("hour-label");
        label.textContent = hour.hour;

        const barWrapper = document.createElement("div");
        barWrapper.classList.add("bar-wrapper");

        const bar = document.createElement("div");
        bar.classList.add("usage-bar");

        bar.style.width = `${(hour.kwh / maxKwh) * 100}%`;

        const value = document.createElement("span");
        value.classList.add("hour-value");
        value.textContent = `${hour.kwh.toFixed(3)} kWh`;

        barWrapper.appendChild(bar);

        container.appendChild(label);
        container.appendChild(barWrapper);
        container.appendChild(value);

        // Highlight hours with missing readings.
        if (hour.missing_readings > 0) {
            container.classList.add("hour-missing");

            const warning = document.createElement("span");
            warning.classList.add("missing-warning");

            warning.textContent =
                `${hour.missing_readings} missing readings`;

            container.appendChild(warning);
        }

        chart.appendChild(container);
    });
}

// Close hourly usage modal.
document.getElementById("closeUsageModal")
    .addEventListener("click", () => {
        usageModal.classList.remove("show");
    });

// Close modal when clicking outside its content.
usageModal.addEventListener("click", event => {
    if (event.target === usageModal) {
        usageModal.classList.remove("show");
    }
});

// Close modal using Escape.
document.addEventListener("keydown", event => {
    if (event.key === "Escape") {
        usageModal.classList.remove("show");
    }
});

// Reload dashboard when the selected date changes.
runDate.addEventListener("change", () => {
    usageModal.classList.remove("show");
    loadDashboard(runDate.value);
});