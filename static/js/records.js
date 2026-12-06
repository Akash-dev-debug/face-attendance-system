const dateFilter = document.getElementById("date-filter");
const searchFilter = document.getElementById("search-filter");

const recordsBody = document.getElementById("records-body");
const recordsEmpty = document.getElementById("records-empty");

const loginButton = document.getElementById("admin-login-btn");
const passwordInput = document.getElementById("admin-password");
const loginMessage = document.getElementById("admin-login-message");

let isAdmin = false;


// ---------- RESPONSE HANDLING ----------

async function readResponse(response) {
    const text = await response.text();

    try {
        return text ? JSON.parse(text) : {};
    } catch (error) {
        throw new Error(
            `Server returned an invalid response (${response.status}).`
        );
    }
}


// ---------- ADMIN STATUS ----------

async function checkAdminStatus() {

    try {
        const response = await fetch("/admin/status", {
            method: "GET",
            credentials: "same-origin",
            cache: "no-store"
        });

        const data = await readResponse(response);

        isAdmin = Boolean(data.is_admin);

        document.getElementById("admin-logged-out").style.display =
            isAdmin ? "none" : "block";

        document.getElementById("admin-logged-in").style.display =
            isAdmin ? "block" : "none";

        if (isAdmin) {

            await loadRecords();

        } else {

            recordsBody.innerHTML = "";

            recordsEmpty.textContent =
                "Log in as admin to view attendance records.";

            recordsEmpty.style.display = "block";
        }

    } catch (error) {

        console.error("Admin status error:", error);

        isAdmin = false;

        recordsBody.innerHTML = "";

        recordsEmpty.textContent =
            "Unable to verify admin access. Refresh and try again.";

        recordsEmpty.style.display = "block";
    }
}


// ---------- ADMIN LOGIN ----------

loginButton.addEventListener("click", async () => {

    const password = passwordInput.value;

    loginMessage.textContent = "";

    if (!password) {
        loginMessage.textContent = "Enter your admin password.";
        return;
    }

    loginButton.disabled = true;
    loginButton.textContent = "Logging in...";

    try {

        const response = await fetch("/admin/login", {
            method: "POST",
            credentials: "same-origin",
            headers: {
                "Content-Type": "application/json",
                "Accept": "application/json"
            },
            body: JSON.stringify({
                password: password
            })
        });

        const data = await readResponse(response);

        if (response.ok && data.success) {

            window.location.reload();
            return;
        }

        loginMessage.textContent =
            data.message || "Login failed. Please try again.";

    } catch (error) {

        console.error("Admin login error:", error);

        loginMessage.textContent =
            error.message || "Unable to contact the server.";
    }

    loginButton.disabled = false;
    loginButton.textContent = "Log in as admin";
});


// ---------- ADMIN LOGOUT ----------

document.getElementById("admin-logout-btn")
    .addEventListener("click", async () => {

        try {

            await fetch("/admin/logout", {
                method: "POST",
                credentials: "same-origin"
            });

            window.location.reload();

        } catch (error) {

            console.error("Logout error:", error);
        }
    });


// ---------- CLEAR ALL ----------

document.getElementById("clear-all-btn")
    .addEventListener("click", async () => {

        if (!isAdmin) {
            showToast("Admin login required.", "warning");
            return;
        }

        const confirmed = confirm(
            "This deletes EVERY registered person and EVERY attendance record permanently. Continue?"
        );

        if (!confirmed) return;

        try {

            const response = await fetch("/api/clear_all", {
                method: "POST",
                credentials: "same-origin"
            });

            const data = await readResponse(response);

            if (response.ok && data.success) {

                showToast("All data cleared.", "success");

                setTimeout(() => {
                    window.location.reload();
                }, 800);

            } else {

                showToast(
                    data.message || "Failed to clear data.",
                    "error"
                );
            }

        } catch (error) {

            console.error("Clear data error:", error);

            showToast("Unable to clear data.", "error");
        }
    });


// ---------- LOAD ATTENDANCE RECORDS ----------

async function loadRecords() {

    if (!isAdmin) return;

    const params = new URLSearchParams();

    if (dateFilter.value) {
        params.append("date", dateFilter.value);
    }

    if (searchFilter.value) {
        params.append("search", searchFilter.value);
    }

    try {

        const response = await fetch(
            `/api/records?${params.toString()}`,
            {
                credentials: "same-origin",
                cache: "no-store"
            }
        );

        if (response.status === 403) {

            isAdmin = false;
            await checkAdminStatus();
            return;
        }

        const records = await readResponse(response);

        if (!response.ok) {
            throw new Error("Unable to load attendance records.");
        }

        recordsBody.innerHTML = "";

        if (!records.length) {

            recordsEmpty.style.display = "block";
            recordsEmpty.textContent =
                "No records match your filters.";

            return;
        }

        recordsEmpty.style.display = "none";

        for (const record of records) {

            const row = document.createElement("tr");

            const values = [
                record.name,
                record.reg_no,
                record.department || "—",
                record.date,
                record.time,
                record.confidence
                    ? Number(record.confidence).toFixed(1)
                    : "—"
            ];

            values.forEach(value => {

                const cell = document.createElement("td");
                cell.textContent = value;

                row.appendChild(cell);
            });

            recordsBody.appendChild(row);
        }

    } catch (error) {

        console.error("Records loading error:", error);

        recordsEmpty.textContent =
            "Unable to load attendance records.";

        recordsEmpty.style.display = "block";
    }
}


// ---------- FILTERS ----------

dateFilter.addEventListener("change", loadRecords);

searchFilter.addEventListener("input", loadRecords);


document.getElementById("clear-filters-btn")
    .addEventListener("click", () => {

        dateFilter.value = "";
        searchFilter.value = "";

        loadRecords();
    });


// ---------- CSV EXPORT ----------

document.getElementById("export-btn")
    .addEventListener("click", () => {

        if (!isAdmin) {

            showToast(
                "Admin login required to export.",
                "warning"
            );

            return;
        }

        const params = new URLSearchParams();

        if (dateFilter.value) {
            params.append("date", dateFilter.value);
        }

        if (searchFilter.value) {
            params.append("search", searchFilter.value);
        }

        window.location.href =
            `/api/export?${params.toString()}`;
    });


// ---------- DELETE REGISTERED PERSON ----------

document.querySelectorAll(".delete-user-btn")
    .forEach(button => {

        button.addEventListener("click", async () => {

            if (!isAdmin) {

                showToast(
                    "Admin login required.",
                    "warning"
                );

                return;
            }

            const confirmed = confirm(
                "Remove this person and their attendance history?"
            );

            if (!confirmed) return;

            try {

                const response = await fetch(
                    `/api/users/${button.dataset.id}`,
                    {
                        method: "DELETE",
                        credentials: "same-origin"
                    }
                );

                const data = await readResponse(response);

                if (response.ok && data.success) {

                    window.location.reload();

                } else {

                    showToast(
                        data.message || "Unable to remove person.",
                        "error"
                    );
                }

            } catch (error) {

                console.error("Delete user error:", error);

                showToast(
                    "Unable to remove person.",
                    "error"
                );
            }
        });
    });


// ---------- INITIALIZATION ----------

checkAdminStatus();