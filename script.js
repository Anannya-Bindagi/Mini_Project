// ==========================================================
// TRANSACTION-BASED LEDGER AND BALANCE SYSTEM
// FRONTEND JAVASCRIPT
// ==========================================================


// ==========================================================
// 1. GLOBAL DATA
// ==========================================================

let vehicles = [];
let customers = [];
let transactions = [];
let availability = [];
let currentReport = {};


// ==========================================================
// 2. API REQUEST FUNCTION
// ==========================================================

async function apiRequest(url, options = {}) {

    const response = await fetch(url, {
        headers: {
            "Content-Type": "application/json"
        },
        ...options
    });

    let result = {};

    try {
        result = await response.json();
    } catch {
        result = {};
    }

    if (!response.ok) {
        throw new Error(
            result.message ||
            result.error ||
            `Request failed. Status: ${response.status}`
        );
    }

    return result;
}


// ==========================================================
// 3. TOAST MESSAGE
// ==========================================================

function showToast(message, type = "success") {

    let toast = document.getElementById("app-toast");

    if (!toast) {

        toast = document.createElement("div");
        toast.id = "app-toast";

        toast.style.position = "fixed";
        toast.style.top = "20px";
        toast.style.right = "20px";
        toast.style.zIndex = "9999";
        toast.style.padding = "14px 20px";
        toast.style.borderRadius = "8px";
        toast.style.color = "white";
        toast.style.maxWidth = "350px";
        toast.style.boxShadow = "0 4px 12px rgba(0,0,0,0.2)";

        document.body.appendChild(toast);
    }

    toast.style.backgroundColor =
        type === "error" ? "#dc3545" : "#198754";

    toast.textContent = message;
    toast.style.display = "block";

    clearTimeout(toast.hideTimer);

    toast.hideTimer = setTimeout(() => {
        toast.style.display = "none";
    }, 3500);
}


// ==========================================================
// 4. HTML ESCAPE FUNCTION
// ==========================================================

function escapeHTML(value) {

    return String(value ?? "").replace(/[&<>"']/g, character => {

        const characters = {
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;"
        };

        return characters[character];
    });
}


// ==========================================================
// 5. NAVIGATION
// ==========================================================

function initializeNavigation() {

    const navigationLinks =
        document.querySelectorAll(".sidebar-nav .nav-link");

    navigationLinks.forEach(link => {

        link.addEventListener("click", event => {

            event.preventDefault();

            const pageName = link.dataset.page;

            if (!pageName) return;

            showPage(pageName);
        });
    });
}


function showPage(pageName) {

    document.querySelectorAll(".page-section").forEach(page => {
        page.classList.remove("active");
    });

    document.querySelectorAll(".sidebar-nav .nav-link").forEach(link => {
        link.classList.remove("active");
    });

    const selectedPage = document.getElementById(pageName);

    if (!selectedPage) {
        showToast("Page could not be found.", "error");
        return;
    }

    selectedPage.classList.add("active");

    const selectedLink =
        document.querySelector(
            `.sidebar-nav .nav-link[data-page="${pageName}"]`
        );

    if (selectedLink) {
        selectedLink.classList.add("active");
    }

    const heading = document.getElementById("page-heading");
    const breadcrumb = document.getElementById("breadcrumb");

    const pageTitles = {
        dashboard: "Dashboard",
        vehicles: "Vehicle Management",
        customers: "Customer Management",
        rentals: "Rental Transactions",
        returns: "Return Transactions",
        availability: "Vehicle Availability",
        ledger: "Transaction Ledger",
        reports: "Reports"
    };

    const title = pageTitles[pageName] || "Dashboard";

    if (heading) heading.textContent = title;
    if (breadcrumb) breadcrumb.textContent = title;

    if (pageName === "reports") {
        loadReports();
    }

    if (pageName === "returns") {
        loadReturnOptions();
    }

    if (pageName === "rentals") {
        loadRentalOptions();
    }

    if (pageName === "availability") {
        loadAvailability();
    }

    if (pageName === "ledger") {
        loadTransactions();
    }

    if (pageName === "vehicles") {
        loadVehicles();
    }

    if (pageName === "customers") {
        loadCustomers();
    }
}


// ==========================================================
// 6. FORM SHOW / HIDE
// MATCHES INLINE HTML BUTTONS
// ==========================================================

function openForm(formId) {

    const form = document.getElementById(formId);

    if (form) {
        form.classList.remove("hidden");
    }
}


function closeForm(formId) {

    const form = document.getElementById(formId);

    if (form) {
        form.classList.add("hidden");
    }
}


// ==========================================================
// 7. LOAD VEHICLES
// ==========================================================

async function loadVehicles(search = "") {

    try {

        const result = await apiRequest(
            `/api/vehicles?search=${encodeURIComponent(search)}`
        );

        vehicles = result.vehicles || [];

        renderVehicles();

        return vehicles;

    } catch (error) {

        showToast("Unable to load vehicles: " + error.message, "error");

        return [];
    }
}


// ==========================================================
// 8. DISPLAY VEHICLES
// FOUR COLUMNS AS IN HTML
// ==========================================================

function renderVehicles() {

    const table = document.getElementById("vehicle-table");

    if (!table) return;

    if (!vehicles.length) {

        table.innerHTML = `
            <tr>
                <td colspan="4">No vehicles found.</td>
            </tr>
        `;

        return;
    }

    table.innerHTML = vehicles.map(vehicle => `

        <tr>
            <td>${escapeHTML(vehicle.vehicle_id)}</td>
            <td>${escapeHTML(vehicle.registration_number)}</td>
            <td>${escapeHTML(vehicle.model)}</td>
            <td>${escapeHTML(vehicle.rental_price)}</td>
        </tr>

    `).join("");
}


// ==========================================================
// 9. ADD VEHICLE
// ==========================================================

async function handleAddVehicle(event) {

    event.preventDefault();

    const registrationNumber =
        document.getElementById("registration-number").value.trim();

    const model =
        document.getElementById("vehicle-model").value.trim();

    const rentalPrice =
        document.getElementById("rental-price").value.trim();

    if (!registrationNumber || !model || !rentalPrice) {
        showToast("Please fill in all vehicle details.", "error");
        return;
    }

    if (!Number.isFinite(Number(rentalPrice)) || Number(rentalPrice) < 0) {
        showToast("Enter a valid non-negative rental price.", "error");
        return;
    }

    try {

        await apiRequest("/api/vehicles", {
            method: "POST",
            body: JSON.stringify({
                registration_number: registrationNumber,
                model: model,
                rental_price: rentalPrice
            })
        });

        showToast("Vehicle added successfully.");

        document.getElementById("add-vehicle-form").reset();

        closeForm("vehicle-form");

        await refreshAllData();

    } catch (error) {

        showToast(error.message, "error");
    }
}


// ==========================================================
// 10. LOAD CUSTOMERS
// ==========================================================

async function loadCustomers(search = "") {

    try {

        const result = await apiRequest(
            `/api/customers?search=${encodeURIComponent(search)}`
        );

        customers = result.customers || [];

        renderCustomers();

        return customers;

    } catch (error) {

        showToast("Unable to load customers: " + error.message, "error");

        return [];
    }
}


// ==========================================================
// 11. DISPLAY CUSTOMERS
// THREE COLUMNS AS IN HTML
// ==========================================================

function renderCustomers() {

    const table = document.getElementById("customer-table");

    if (!table) return;

    if (!customers.length) {

        table.innerHTML = `
            <tr>
                <td colspan="3">No customers found.</td>
            </tr>
        `;

        return;
    }

    table.innerHTML = customers.map(customer => `

        <tr>
            <td>${escapeHTML(customer.customer_id)}</td>
            <td>${escapeHTML(customer.customer_name)}</td>
            <td>${escapeHTML(customer.phone_number)}</td>
        </tr>

    `).join("");
}


// ==========================================================
// 12. ADD CUSTOMER
// PHONE VALIDATION MATCHES FLASK
// ==========================================================

async function handleAddCustomer(event) {

    event.preventDefault();

    const name =
        document.getElementById("customer-name").value.trim();

    const phone =
        document.getElementById("customer-phone").value.trim();

    if (!name || !phone) {
        showToast("Please enter customer name and phone number.", "error");
        return;
    }

    if (!/^[0-9]{7,15}$/.test(phone)) {
        showToast(
            "Phone number must contain 7 to 15 digits.",
            "error"
        );
        return;
    }

    try {

        await apiRequest("/api/customers", {
            method: "POST",
            body: JSON.stringify({
                customer_name: name,
                phone_number: phone
            })
        });

        showToast("Customer added successfully.");

        document.getElementById("add-customer-form").reset();

        closeForm("customer-form");

        await refreshAllData();

    } catch (error) {

        showToast(error.message, "error");
    }
}


// ==========================================================
// 13. LOAD TRANSACTIONS
// ==========================================================

async function loadTransactions() {

    try {

        const result = await apiRequest("/api/transactions");

        transactions = result.transactions || [];

        renderTransactions();
        renderRecentTransactions();

        return transactions;

    } catch (error) {

        showToast("Unable to load transactions: " + error.message, "error");

        return [];
    }
}


// ==========================================================
// 14. DISPLAY TRANSACTION LEDGER
// ==========================================================

function renderTransactions() {

    const table = document.getElementById("ledger-table");

    if (!table) return;

    if (!transactions.length) {

        table.innerHTML = `
            <tr>
                <td colspan="7">No transactions found.</td>
            </tr>
        `;

        return;
    }

    table.innerHTML = transactions.map(transaction => `

        <tr>
            <td>${escapeHTML(transaction.transaction_id)}</td>
            <td>${escapeHTML(transaction.vehicle_id)}</td>
            <td>${escapeHTML(transaction.customer_id ?? "-")}</td>
            <td>${escapeHTML(transaction.transaction_type)}</td>
            <td>${escapeHTML(transaction.transaction_date)}</td>
            <td>${escapeHTML(transaction.related_transaction_id ?? "-")}</td>
            <td>${escapeHTML(transaction.description || "-")}</td>
        </tr>

    `).join("");
}


// ==========================================================
// 15. RECENT TRANSACTIONS
// ==========================================================

function renderRecentTransactions() {

    const table = document.getElementById("recent-transactions");

    if (!table) return;

    const recent = transactions.slice(0, 5);

    if (!recent.length) {

        table.innerHTML = `
            <tr>
                <td colspan="5">No recent transactions.</td>
            </tr>
        `;

        return;
    }

    table.innerHTML = recent.map(transaction => `

        <tr>
            <td>${escapeHTML(transaction.transaction_id)}</td>
            <td>${escapeHTML(transaction.vehicle_id)}</td>
            <td>${escapeHTML(transaction.customer_id ?? "-")}</td>
            <td>${escapeHTML(transaction.transaction_type)}</td>
            <td>${escapeHTML(transaction.transaction_date)}</td>
        </tr>

    `).join("");
}


// ==========================================================
// 16. LOAD VEHICLE AVAILABILITY
// ==========================================================

async function loadAvailability() {

    try {

        const result = await apiRequest("/api/availability");

        availability = result.vehicles || [];

        renderAvailability();

        return availability;

    } catch (error) {

        showToast(
            "Unable to load vehicle availability: " + error.message,
            "error"
        );

        return [];
    }
}


// ==========================================================
// 17. DISPLAY DETAILED VEHICLE AVAILABILITY
// EIGHT COLUMNS IN BOTH AVAILABILITY TABLES
// ==========================================================

function renderAvailability() {

    const tableIds = [
        "availability-table",
        "report-availability-table"
    ];

    tableIds.forEach(tableId => {

        const table = document.getElementById(tableId);

        if (!table) return;

        if (!availability.length) {

            table.innerHTML = `
                <tr>
                    <td colspan="8">No vehicle records found.</td>
                </tr>
            `;

            return;
        }

        table.innerHTML = availability.map(vehicle => {

            const status = String(
                vehicle.availability || "UNKNOWN"
            ).toUpperCase();

            const badgeClass =
                status === "AVAILABLE"
                    ? "bg-success"
                    : status === "RENTED"
                        ? "bg-danger"
                        : "bg-secondary";

            const rentalId =
                vehicle.rental_transaction_id ?? "-";

            const customerName =
                vehicle.customer_name ?? "-";

            const rentalDate =
                vehicle.rental_date
                    ? new Date(vehicle.rental_date).toLocaleDateString()
                    : "-";

            const daysRented =
                vehicle.days_rented !== null &&
                vehicle.days_rented !== undefined
                    ? vehicle.days_rented
                    : "-";

            return `

                <tr>
                    <td>${escapeHTML(vehicle.vehicle_id)}</td>

                    <td>${escapeHTML(vehicle.registration_number)}</td>

                    <td>${escapeHTML(vehicle.model)}</td>

                    <td>
                        <span class="badge ${badgeClass}">
                            ${escapeHTML(status)}
                        </span>
                    </td>

                    <td>${escapeHTML(rentalId)}</td>

                    <td>${escapeHTML(customerName)}</td>

                    <td>${escapeHTML(rentalDate)}</td>

                    <td>${escapeHTML(daysRented)}</td>
                </tr>

            `;

        }).join("");
    });
}


// ==========================================================
// 18. LOAD DASHBOARD
// READS THE NESTED SUMMARY RESPONSE FROM FLASK
// ==========================================================

async function loadDashboard() {

    try {

        const result = await apiRequest("/api/dashboard");

        const summary = result.summary || {};

        const totalVehicles =
            document.getElementById("total-vehicles");

        const availableVehicles =
            document.getElementById("available-vehicles");

        const activeRentals =
            document.getElementById("active-rentals");

        const totalCustomers =
            document.getElementById("total-customers");

        if (totalVehicles) {
            totalVehicles.textContent = summary.total_vehicles ?? 0;
        }

        if (availableVehicles) {
            availableVehicles.textContent = summary.available_vehicles ?? 0;
        }

        if (activeRentals) {
            activeRentals.textContent = summary.active_rentals ?? 0;
        }

        if (totalCustomers) {
            totalCustomers.textContent = summary.total_customers ?? 0;
        }

    } catch (error) {

        showToast("Unable to load dashboard: " + error.message, "error");
    }
}


// ==========================================================
// 19. LOAD RENTAL OPTIONS
// ONLY AVAILABLE VEHICLES CAN BE SELECTED
// ==========================================================

async function loadRentalOptions() {

    const vehicleDropdown =
        document.getElementById("rental-vehicle");

    const customerDropdown =
        document.getElementById("rental-customer");

    if (!vehicleDropdown || !customerDropdown) return;

    try {

        const results = await Promise.all([
            apiRequest("/api/vehicles"),
            apiRequest("/api/customers"),
            apiRequest("/api/availability")
        ]);

        vehicles = results[0].vehicles || [];
        customers = results[1].customers || [];
        availability = results[2].vehicles || [];

        const availableIds = new Set(
            availability
                .filter(vehicle =>
                    String(vehicle.availability).toUpperCase() === "AVAILABLE"
                )
                .map(vehicle => String(vehicle.vehicle_id))
        );

        const availableVehicles = vehicles.filter(vehicle =>
            availableIds.has(String(vehicle.vehicle_id))
        );

        vehicleDropdown.innerHTML = `
            <option value="">Select an available vehicle</option>
        `;

        availableVehicles.forEach(vehicle => {

            const option = document.createElement("option");

            option.value = vehicle.vehicle_id;

            option.textContent =
                `${vehicle.model} - ${vehicle.registration_number}`;

            vehicleDropdown.appendChild(option);
        });

        customerDropdown.innerHTML = `
            <option value="">Select a customer</option>
        `;

        customers.forEach(customer => {

            const option = document.createElement("option");

            option.value = customer.customer_id;

            option.textContent =
                `${customer.customer_name} - ${customer.phone_number}`;

            customerDropdown.appendChild(option);
        });

        if (!availableVehicles.length) {

            vehicleDropdown.innerHTML = `
                <option value="">No vehicles currently available</option>
            `;
        }

        if (!customers.length) {

            customerDropdown.innerHTML = `
                <option value="">No customers registered</option>
            `;
        }

    } catch (error) {

        showToast("Unable to load rental options: " + error.message, "error");
    }
}


// ==========================================================
// 20. CREATE RENTAL TRANSACTION
// ==========================================================

async function handleRental(event) {

    event.preventDefault();

    const vehicleId =
        document.getElementById("rental-vehicle").value;

    const customerId =
        document.getElementById("rental-customer").value;

    const rentalDate =
        document.getElementById("rental-date").value;

    const description =
        document.getElementById("rental-description").value.trim();

    if (!vehicleId || !customerId || !rentalDate) {

        showToast(
            "Please complete all required rental details.",
            "error"
        );

        return;
    }

    try {

        await apiRequest("/api/rentals", {
            method: "POST",
            body: JSON.stringify({
                vehicle_id: Number(vehicleId),
                customer_id: Number(customerId),
                transaction_date: rentalDate,
                description: description
            })
        });

        showToast("Rental transaction recorded successfully.");

        document.getElementById("rental-form").reset();

        await refreshAllData();

    } catch (error) {

        showToast(error.message, "error");
    }
}


// ==========================================================
// 21. IDENTIFY ACTIVE RENTALS
// ==========================================================

function getActiveRentals() {

    const returnedRentalIds = new Set();

    transactions.forEach(transaction => {

        if (
            String(transaction.transaction_type).toUpperCase() === "RETURN" &&
            transaction.related_transaction_id !== null &&
            transaction.related_transaction_id !== undefined
        ) {

            returnedRentalIds.add(
                String(transaction.related_transaction_id)
            );
        }
    });

    return transactions.filter(transaction => {

        return (
            String(transaction.transaction_type).toUpperCase() === "RENTAL" &&
            !returnedRentalIds.has(String(transaction.transaction_id))
        );
    });
}


// ==========================================================
// 22. LOAD RETURN OPTIONS
// SHOW ONLY ACTIVE RENTALS
// ==========================================================

async function loadReturnOptions() {

    const dropdown = document.getElementById("return-rental");

    if (!dropdown) return;

    try {

        const results = await Promise.all([
            apiRequest("/api/transactions"),
            apiRequest("/api/vehicles"),
            apiRequest("/api/customers")
        ]);

        transactions = results[0].transactions || [];
        vehicles = results[1].vehicles || [];
        customers = results[2].customers || [];

        const vehicleMap = new Map(
            vehicles.map(vehicle => [
                String(vehicle.vehicle_id),
                vehicle
            ])
        );

        const customerMap = new Map(
            customers.map(customer => [
                String(customer.customer_id),
                customer
            ])
        );

        const activeRentals = getActiveRentals();

        dropdown.innerHTML = `
            <option value="">Select an active rental</option>
        `;

        if (!activeRentals.length) {

            dropdown.innerHTML = `
                <option value="">No active rentals available</option>
            `;

            return;
        }

        activeRentals.forEach(rental => {

            const vehicle = vehicleMap.get(
                String(rental.vehicle_id)
            );

            const customer = customerMap.get(
                String(rental.customer_id)
            );

            const vehicleModel = vehicle
                ? vehicle.model
                : `Vehicle ${rental.vehicle_id}`;

            const registrationNumber = vehicle
                ? vehicle.registration_number
                : "Registration unavailable";

            const customerName = customer
                ? customer.customer_name
                : `Customer ${rental.customer_id}`;

            const option = document.createElement("option");

            option.value = rental.transaction_id;

            option.dataset.vehicle = rental.vehicle_id;
            option.dataset.customer = rental.customer_id;

            option.textContent =
                `Rental #${rental.transaction_id} - ` +
                `${vehicleModel} - ` +
                `${registrationNumber} - ` +
                `${customerName}`;

            dropdown.appendChild(option);
        });

    } catch (error) {

        dropdown.innerHTML = `
            <option value="">Unable to load active rentals</option>
        `;

        showToast(
            "Unable to load return options: " + error.message,
            "error"
        );
    }
}


// ==========================================================
// 23. SELECT RENTAL DETAILS FOR RETURN
// ==========================================================

function handleRentalSelection() {

    const dropdown = document.getElementById("return-rental");

    if (!dropdown) return;

    const selectedOption =
        dropdown.options[dropdown.selectedIndex];

    const vehicleField =
        document.getElementById("return-vehicle");

    const customerField =
        document.getElementById("return-customer");

    if (!selectedOption || !selectedOption.value) {

        if (vehicleField) vehicleField.value = "";
        if (customerField) customerField.value = "";

        return;
    }

    if (vehicleField) {
        vehicleField.value = selectedOption.dataset.vehicle || "";
    }

    if (customerField) {
        customerField.value = selectedOption.dataset.customer || "";
    }
}


// ==========================================================
// 24. CREATE RETURN TRANSACTION
// ==========================================================

async function handleReturn(event) {

    event.preventDefault();

    const dropdown = document.getElementById("return-rental");

    const rentalId = dropdown?.value;

    const returnDate =
        document.getElementById("return-date").value;

    const description =
        document.getElementById("return-description").value.trim();

    if (!rentalId || !returnDate) {

        showToast(
            "Please select an active rental and return date.",
            "error"
        );

        return;
    }

    try {

        await apiRequest("/api/returns", {
            method: "POST",
            body: JSON.stringify({
                vehicle_id: Number(
                    document.getElementById("return-vehicle").value
                ),
                customer_id: Number(
                    document.getElementById("return-customer").value
                ),
                related_transaction_id: Number(rentalId),
                transaction_date: returnDate,
                description: description
            })
        });

        showToast("Return transaction recorded successfully.");

        document.getElementById("return-form").reset();

        await refreshAllData();

        await loadReturnOptions();

    } catch (error) {

        showToast(error.message, "error");
    }
}


// ==========================================================
// 25. LOAD REPORTS
// USES FLASK REPORT SUMMARY API
// NO DATE-WISE BREAKDOWN
// ==========================================================

async function loadReports() {

    try {

        const results = await Promise.all([
            apiRequest("/api/reports"),
            apiRequest("/api/availability")
        ]);

        const reportSummary = results[0].reports || {};

        availability = results[1].vehicles || [];

        const rentals = reportSummary.total_rentals || 0;
        const returns = reportSummary.total_returns || 0;
        const availableCount = reportSummary.available_vehicles || 0;
        const rentedCount = reportSummary.rented_vehicles || 0;

        setText("report-rentals", rentals);
        setText("report-returns", returns);
        setText("report-available", availableCount);
        setText("report-rented", rentedCount);

        currentReport = {
            generatedAt: new Date().toLocaleString(),
            rentals: rentals,
            returns: returns,
            availableCount: availableCount,
            rentedCount: rentedCount,
            availability: availability
        };

        renderAvailability();

    } catch (error) {

        showToast("Unable to generate reports: " + error.message, "error");
    }
}


function setText(elementId, value) {

    const element = document.getElementById(elementId);

    if (element) {
        element.textContent = value;
    }
}


// ==========================================================
// 26. CSV REPORT HELPER
// ==========================================================

function csvSafeValue(value) {

    const text = String(value ?? "");

    // Prevent spreadsheet formula execution.
    const safeText = /^[\s]*[=+\-@]/.test(text)
        ? "'" + text
        : text;

    return `"${safeText.replace(/"/g, '""')}"`;
}


// ==========================================================
// 27. DOWNLOAD CSV REPORT
// INCLUDES DETAILED AVAILABILITY
// ==========================================================

function downloadReport() {

    if (!currentReport.availability) {

        showToast("Please wait for the report to load.", "error");

        return;
    }

    const rows = [
        ["TRANSACTION-BASED LEDGER AND BALANCE SYSTEM"],
        ["Generated At", currentReport.generatedAt],
        [],
        ["SUMMARY"],
        ["Total Rental Transactions", currentReport.rentals],
        ["Total Return Transactions", currentReport.returns],
        ["Available Vehicles", currentReport.availableCount],
        ["Rented Vehicles", currentReport.rentedCount],
        [],
        ["VEHICLE AVAILABILITY"],
        [
            "Vehicle ID",
            "Registration Number",
            "Model",
            "Current Status",
            "Active Rental ID",
            "Customer Name",
            "Rental Date",
            "Days Rented"
        ]
    ];

    currentReport.availability.forEach(vehicle => {

        rows.push([
            vehicle.vehicle_id,
            vehicle.registration_number,
            vehicle.model,
            vehicle.availability || "UNKNOWN",
            vehicle.rental_transaction_id ?? "-",
            vehicle.customer_name ?? "-",
            vehicle.rental_date ?? "-",
            vehicle.days_rented ?? "-"
        ]);
    });

    const csvContent = rows.map(row =>
        row.map(csvSafeValue).join(",")
    ).join("\n");

    const blob = new Blob(
        ["\uFEFF" + csvContent],
        { type: "text/csv;charset=utf-8;" }
    );

    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");

    link.href = url;
    link.download = "vehicle_ledger_report.csv";

    document.body.appendChild(link);

    link.click();

    link.remove();

    URL.revokeObjectURL(url);
}


// ==========================================================
// 28. PRINT REPORT
// INCLUDES DETAILED AVAILABILITY
// ==========================================================

function printReport() {

    if (!currentReport.availability) {

        showToast("Please wait for the report to load.", "error");

        return;
    }

    const vehicleRows = currentReport.availability.map(vehicle => `

        <tr>
            <td>${escapeHTML(vehicle.vehicle_id)}</td>

            <td>${escapeHTML(vehicle.registration_number)}</td>

            <td>${escapeHTML(vehicle.model)}</td>

            <td>${escapeHTML(vehicle.availability || "UNKNOWN")}</td>

            <td>${escapeHTML(vehicle.rental_transaction_id ?? "-")}</td>

            <td>${escapeHTML(vehicle.customer_name ?? "-")}</td>

            <td>${escapeHTML(
                vehicle.rental_date
                    ? new Date(vehicle.rental_date).toLocaleDateString()
                    : "-"
            )}</td>

            <td>${escapeHTML(vehicle.days_rented ?? "-")}</td>
        </tr>

    `).join("");

    const printWindow = window.open("", "_blank");

    if (!printWindow) {

        showToast(
            "Please allow pop-ups to print the report.",
            "error"
        );

        return;
    }

    printWindow.document.write(`

        <!DOCTYPE html>
        <html>

        <head>

            <title>Vehicle Ledger Report</title>

            <style>

                body {
                    font-family: Arial, sans-serif;
                    padding: 25px;
                }

                h1, h2 {
                    text-align: center;
                }

                table {
                    width: 100%;
                    border-collapse: collapse;
                    margin-top: 20px;
                    font-size: 12px;
                }

                th, td {
                    border: 1px solid #333;
                    padding: 8px;
                    text-align: left;
                }

                th {
                    background: #eeeeee;
                }

                .summary {
                    margin-top: 25px;
                    line-height: 2;
                }

                @media print {
                    body {
                        padding: 10px;
                    }
                }

            </style>

        </head>

        <body>

            <h1>Transaction-Based Ledger and Balance System</h1>

            <h2>Vehicle Rental and Return Report</h2>

            <p>
                Generated At: ${escapeHTML(currentReport.generatedAt)}
            </p>

            <div class="summary">

                <h3>Summary</h3>

                <p>
                    Total Rental Transactions:
                    ${currentReport.rentals}
                </p>

                <p>
                    Total Return Transactions:
                    ${currentReport.returns}
                </p>

                <p>
                    Available Vehicles:
                    ${currentReport.availableCount}
                </p>

                <p>
                    Rented Vehicles:
                    ${currentReport.rentedCount}
                </p>

            </div>

            <h3>Detailed Vehicle Availability</h3>

            <table>

                <thead>

                    <tr>
                        <th>Vehicle ID</th>
                        <th>Registration Number</th>
                        <th>Model</th>
                        <th>Current Status</th>
                        <th>Active Rental ID</th>
                        <th>Customer Name</th>
                        <th>Rental Date</th>
                        <th>Days Rented</th>
                    </tr>

                </thead>

                <tbody>
                    ${vehicleRows}
                </tbody>

            </table>

        </body>

        </html>

    `);

    printWindow.document.close();

    printWindow.focus();

    printWindow.print();
}


// ==========================================================
// 29. SEARCH VEHICLES
// ==========================================================

function initializeVehicleSearch() {

    const search = document.getElementById("vehicle-search");

    if (!search) return;

    search.addEventListener("input", () => {
        loadVehicles(search.value.trim());
    });
}


// ==========================================================
// 30. SEARCH CUSTOMERS
// ==========================================================

function initializeCustomerSearch() {

    const search = document.getElementById("customer-search");

    if (!search) return;

    search.addEventListener("input", () => {
        loadCustomers(search.value.trim());
    });
}


// ==========================================================
// 31. SEARCH TRANSACTION LEDGER
// ==========================================================

function initializeLedgerSearch() {

    const search = document.getElementById("ledger-search");

    if (!search) return;

    search.addEventListener("input", () => {

        const value = search.value.trim().toLowerCase();

        const filtered = transactions.filter(transaction => {

            return [
                transaction.transaction_id,
                transaction.vehicle_id,
                transaction.customer_id,
                transaction.transaction_type,
                transaction.transaction_date,
                transaction.related_transaction_id,
                transaction.description
            ].some(field =>
                String(field ?? "").toLowerCase().includes(value)
            );
        });

        const table = document.getElementById("ledger-table");

        if (!table) return;

        if (!filtered.length) {

            table.innerHTML = `
                <tr>
                    <td colspan="7">No matching transactions found.</td>
                </tr>
            `;

            return;
        }

        table.innerHTML = filtered.map(transaction => `

            <tr>
                <td>${escapeHTML(transaction.transaction_id)}</td>
                <td>${escapeHTML(transaction.vehicle_id)}</td>
                <td>${escapeHTML(transaction.customer_id ?? "-")}</td>
                <td>${escapeHTML(transaction.transaction_type)}</td>
                <td>${escapeHTML(transaction.transaction_date)}</td>
                <td>${escapeHTML(transaction.related_transaction_id ?? "-")}</td>
                <td>${escapeHTML(transaction.description || "-")}</td>
            </tr>

        `).join("");
    });
}


// ==========================================================
// 32. REFRESH ALL DATA
// ==========================================================

async function refreshAllData() {

    await Promise.all([
        loadVehicles(),
        loadCustomers(),
        loadTransactions(),
        loadAvailability(),
        loadDashboard()
    ]);

    await Promise.all([
        loadRentalOptions(),
        loadReturnOptions(),
        loadReports()
    ]);
}


// ==========================================================
// 33. INITIALIZE APPLICATION
// ==========================================================

document.addEventListener("DOMContentLoaded", async () => {

    initializeNavigation();

    initializeVehicleSearch();

    initializeCustomerSearch();

    initializeLedgerSearch();

    const vehicleForm = document.getElementById("add-vehicle-form");

    if (vehicleForm) {
        vehicleForm.addEventListener("submit", handleAddVehicle);
    }

    const customerForm = document.getElementById("add-customer-form");

    if (customerForm) {
        customerForm.addEventListener("submit", handleAddCustomer);
    }

    const rentalForm = document.getElementById("rental-form");

    if (rentalForm) {
        rentalForm.addEventListener("submit", handleRental);
    }

    const returnForm = document.getElementById("return-form");

    if (returnForm) {
        returnForm.addEventListener("submit", handleReturn);
    }

    const returnDropdown = document.getElementById("return-rental");

    if (returnDropdown) {
        returnDropdown.addEventListener(
            "change",
            handleRentalSelection
        );
    }

    const downloadButton = document.getElementById("download-report");

    if (downloadButton) {
        downloadButton.addEventListener("click", downloadReport);
    }

    const printButton = document.getElementById("print-report");

    if (printButton) {
        printButton.addEventListener("click", printReport);
    }

    const dateElement = document.getElementById("today-date");

    if (dateElement) {
        dateElement.textContent =
            new Date().toLocaleDateString();
    }

    await refreshAllData();

    showPage("dashboard");
});