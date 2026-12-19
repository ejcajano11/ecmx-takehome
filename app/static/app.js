const runDate = document.getElementById("runDate");

const totalCustomers = document.getElementById("totalCustomers");
const succeeded = document.getElementById("succeeded");
const failed = document.getElementById("failed");
const missingReadings = document.getElementById("missingReadings");

const customerTable = document.getElementById("customerTable");
const customerSelect = document.getElementById("customerSelect");

async function loadDashboard(date) {
    if (!date) {
        date = runDate.value;
    }

    if (!date) {
        alert("Please select a date.");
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
        alert(error.message);
    }
}

function displaySummary(data) {
    totalCustomers.textContent = data.total_customers;
    succeeded.textContent = data.succeeded;
    failed.textContent = data.failed;
    missingReadings.textContent = data.total_missing_readings;
}

function displayCustomers(customers) {
    customerTable.innerHTML = "";
    customerSelect.innerHTML = '<option value="">Select a customer</option>';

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
        `;

        customerTable.appendChild(row);

        const option = document.createElement("option");
        option.value = customer.customer_id;
        option.textContent = `Customer ${customer.customer_id}`;
        customerSelect.appendChild(option);
    });
}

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

        // Select newest date and automatically load dashboard.
        runDate.value = dates[0];
        loadDashboard(dates[0]);

    } catch (error) {
        runDate.innerHTML = '<option value="">Failed to load dates</option>';
        console.error(error);
    }
}

// event listener for customer selection to filter the table
runDate.addEventListener("change", () => {
    loadDashboard(runDate.value);
});