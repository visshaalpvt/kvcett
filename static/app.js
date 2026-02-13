
document.addEventListener("DOMContentLoaded", () => {
    fetchStatus();
    fetchEmployees();
    setInterval(fetchEmployees, 30000); // refresh every 30s
});

async function fetchStatus() {
    try {
        const res = await fetch("/api/status");
        if (res.ok) {
            document.getElementById("status-indicator").innerText = "Online";
            document.getElementById("status-indicator").classList.add("low-risk");
        }
    } catch (e) {
        document.getElementById("status-indicator").innerText = "Offline";
        document.getElementById("status-indicator").classList.add("high-risk");
    }
}

async function fetchEmployees() {
    try {
        const res = await fetch("/api/employees");
        const data = await res.json();

        const tableBody = document.getElementById("employee-list");
        tableBody.innerHTML = "";

        let highCount = 0;
        let modCount = 0;
        let lowCount = 0;

        data.forEach(emp => {
            const row = document.createElement("tr");

            let riskClass = "low";
            if (emp.risk_score > 66) { riskClass = "high"; highCount++; }
            else if (emp.risk_score > 40) { riskClass = "moderate"; modCount++; }
            else { lowCount++; }

            row.innerHTML = `
                <td>${emp.user_id}</td>
                <td>${emp.last_checkin}</td>
                <td>${emp.risk_score.toFixed(1)}</td>
                <td><span class="risk-badge badge-${riskClass}">${riskClass.toUpperCase()}</span></td>
                <td><button onclick="viewDetails('${emp.user_id}')">Analyze</button></td>
            `;
            tableBody.appendChild(row);
        });

        document.getElementById("stat-high").innerText = highCount;
        document.getElementById("stat-mod").innerText = modCount;
        document.getElementById("stat-low").innerText = lowCount;

    } catch (e) {
        console.error("Failed to fetch employees", e);
    }
}

async function triggerScan() {
    const btn = document.getElementById("scan-btn");
    btn.innerText = "Scanning...";
    btn.disabled = true;

    try {
        const res = await fetch("/api/scan");
        const stats = await res.json();
        alert(`Scan Complete! Scanned ${stats.total_scanned} employees.`);
        fetchEmployees();
    } catch (e) {
        alert("Scan failed.");
    } finally {
        btn.innerText = "Run Organization Scan";
        btn.disabled = false;
    }
}

async function viewDetails(userId) {
    try {
        const res = await fetch(`/api/employee/${userId}`);
        const report = await res.json();

        const rootCause = report.root_causes && report.root_causes[0] ? report.root_causes[0] : { label: "Unknown", recommendation: "Monitor closely." };
        const prob = report.forecast ? (report.forecast.collapse_probability * 100).toFixed(1) : "0.0";

        let msg = `RISK ANALYSIS FOR ${userId}\n` +
            `---------------------------\n` +
            `Score: ${report.risk_score} (${report.risk_class})\n` +
            `Root Cause: ${rootCause.label}\n` +
            `Collapse Probability: ${prob}%\n\n` +
            `Recommendation:\n${rootCause.recommendation}`;

        alert(msg);
    } catch (e) {
        alert("Could not load details: " + e.message);
    }
}
