
const DATASET_ID = 1;
let map;
let allPoints = [];
let selectedIndices = new Set();
let selectionOrder = [];
let routePolyline = null;
let convergenceChart = null;
const apiBase = "";

document.addEventListener("DOMContentLoaded", () => {
    initMap();
    loadPoints();
    setupSelectionControls();
    setupRunsTable();
});

function initMap() {
    map = L.map("map").setView([54.32, 48.4], 12);
    
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        attribution: "&copy; OpenStreetMap contributors",
    }).addTo(map);
}

async function loadPoints() {
    const selectedCountEl = document.getElementById("selectedCount");
    const selectedListEl = document.getElementById("selectedList");
    
    try {
        const res = await fetch(`${apiBase}/datasets/${DATASET_ID}/points`);
        
        if (!res.ok) {
            throw new Error(`HTTP ${res.status}`);
        }
        
        const data = await res.json();
        allPoints = [];
        selectedIndices = new Set();
        selectionOrder = [];
        selectedListEl.innerHTML = "";
        
        const latlngs = [];
        
        data.forEach((p) => {
            const lat = p.y;
            const lng = p.x;
            
            const marker = L.circleMarker([lat, lng], {
                radius: 5,
                color: "#9ca3af",
                fillColor: "#9ca3af",
                fillOpacity: 0.9,
                weight: 1,
            }).addTo(map);
            
            const pointObj = {
                index: p.index,
                x: p.x,
                y: p.y,
                name: p.name || `Аптека ${p.index + 1}`,
                marker,
                selected: false,
            };
            
            marker.on("click", () => {
                togglePointSelection(pointObj);
            });
            
            allPoints.push(pointObj);
            latlngs.push([lat, lng]);
        });
        
        if (latlngs.length > 0) {
            map.fitBounds(L.latLngBounds(latlngs), { padding: [20, 20] });
        }
        
        allPoints.forEach(updateMarkerStyle);
        selectedCountEl.textContent = "0";
        
    } catch (err) {
        console.error("Ошибка загрузки точек:", err);
        selectedCountEl.textContent = "—";
    }
}

function togglePointSelection(pointObj) {
    const selectedCountEl = document.getElementById("selectedCount");
    pointObj.selected = !pointObj.selected;
    
    if (pointObj.selected) {
        if (!selectedIndices.has(pointObj.index)) {
            selectedIndices.add(pointObj.index);
            selectionOrder.push(pointObj.index);
        }
    } else {
        if (selectedIndices.has(pointObj.index)) {
            selectedIndices.delete(pointObj.index);
            selectionOrder = selectionOrder.filter((idx) => idx !== pointObj.index);
        }
    }
    
    allPoints.forEach(updateMarkerStyle);
    updateSelectedList();
    selectedCountEl.textContent = selectedIndices.size;
}

function updateMarkerStyle(pointObj) {
    const isSelected = pointObj.selected;
    const color = isSelected ? "#f97316" : "#9ca3af";
    
    pointObj.marker.setStyle({
        color,
        fillColor: color,
    });
    
    if (isSelected) {
        const order = selectionOrder.indexOf(pointObj.index);
        const label = order >= 0 ? String(order + 1) : "";
        
        if (label) {
            pointObj.marker
                .bindTooltip(label, {
                    permanent: true,
                    direction: "center",
                    className: "marker-label",
                })
                .openTooltip();
        }
    } else {
        pointObj.marker.unbindTooltip();
    }
}

function updateSelectedList() {
    const selectedListEl = document.getElementById("selectedList");
    selectedListEl.innerHTML = "";
    
    selectionOrder.forEach((idx, i) => {
        const point = allPoints.find((p) => p.index === idx);
        if (!point) return;
        
        const li = document.createElement("li");
        li.className = "selected-item";
        li.innerHTML = `
            <span class="selected-badge">${i + 1}</span>
            <span class="selected-name">${point.name}</span>
        `;
        
        selectedListEl.appendChild(li);
    });
}

function setupSelectionControls() {
    const runBtn = document.getElementById("runGAButton");
    const runStatus = document.getElementById("runStatus");
    const resetSelectionBtn = document.getElementById("resetSelection");
    const selectedCountEl = document.getElementById("selectedCount");
    
    runBtn.addEventListener("click", async () => {
        const selected = Array.from(selectedIndices).sort((a, b) => a - b);
        
        if (selected.length < 2) {
            runStatus.textContent = "Нужно выбрать минимум две точки на карте.";
            runStatus.className = "status error";
            return;
        }
        
        runStatus.textContent = "Выполняется расчёт...";
        runStatus.className = "status";
        
        try {
            const res = await fetch(`${apiBase}/run-ga`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({
                    dataset_id: DATASET_ID,
                    selected_point_indices: selected,
                }),
            });
            
            if (!res.ok) {
                const errData = await res.json().catch(() => ({}));
                const msg = errData.detail || `Ошибка запуска ГА: HTTP ${res.status}`;
                runStatus.textContent = msg;
                runStatus.className = "status error";
                return;
            }
            
            const data = await res.json();
            
            runStatus.textContent = `Расчёт выполнен успешно (ga_run_id = ${data.ga_run_id}).`;
            runStatus.className = "status success";
            
            updateConvergenceChart(data.best_lengths);
            updateCurrentRunInfo(data.ga_run_id, data.best_length);
            await loadRunDetail(data.ga_run_id);
            await refreshRunsTable();
            
        } catch (err) {
            console.error(err);
            runStatus.textContent = "Ошибка соединения с сервером.";
            runStatus.className = "status error";
        }
    });
    
    resetSelectionBtn.addEventListener("click", () => {
        allPoints.forEach((p) => {
            p.selected = false;
            selectedIndices.delete(p.index);
            p.marker.unbindTooltip();
            updateMarkerStyle(p);
        });
        
        selectionOrder = [];
        updateSelectedList();
        selectedCountEl.textContent = "0";
        
        if (routePolyline) {
            map.removeLayer(routePolyline);
            routePolyline = null;
        }
        
        updateCurrentRunInfo("—", NaN);
        
        if (convergenceChart) {
            convergenceChart.destroy();
            convergenceChart = null;
        }
    });
}

function setupRunsTable() {
    const refreshBtn = document.getElementById("refreshRunsButton");
    refreshBtn.addEventListener("click", () => {
        refreshRunsTable();
    });
    
    refreshRunsTable();
}

async function refreshRunsTable() {
    const runsStatus = document.getElementById("runsStatus");
    const tbody = document.querySelector("#runsTable tbody");
    
    runsStatus.textContent = "Загрузка...";
    runsStatus.className = "status";
    
    try {
        const res = await fetch(`${apiBase}/ga-runs`);
        
        if (!res.ok) {
            throw new Error(`HTTP ${res.status}`);
        }
        
        const runs = await res.json();
        tbody.innerHTML = "";
        
        runs.forEach((run) => {
            const tr = document.createElement("tr");
            tr.dataset.id = run.id;
            
            tr.innerHTML = `
                <td>${run.id}</td>
                <td>${run.dataset_id}</td>
                <td>${run.best_length.toFixed(3)}</td>
                <td>${run.population_size}</td>
                <td>${run.generations}</td>
                <td>${run.created_at}</td>
            `;
            
            tr.addEventListener("click", async () => {
                document
                    .querySelectorAll("#runsTable tbody tr")
                    .forEach((row) => row.classList.remove("active"));
                    
                tr.classList.add("active");
                await loadRunDetail(run.id);
            });
            
            tbody.appendChild(tr);
        });
        
        runsStatus.textContent = runs.length ? "" : "Запусков пока нет. Выполните первый расчёт.";
        runsStatus.className = "status";
        
    } catch (err) {
        console.error(err);
        runsStatus.textContent = "Ошибка загрузки истории запусков.";
        runsStatus.className = "status error";
    }
}

async function loadRunDetail(gaRunId) {
    try {
        const res = await fetch(`${apiBase}/ga-runs/${gaRunId}`);
        
        if (!res.ok) {
            throw new Error(`HTTP ${res.status}`);
        }
        
        const data = await res.json();
        
        if (data.best_lengths && data.best_lengths.length > 0) {
            updateConvergenceChart(data.best_lengths);
            updateCurrentRunInfo(data.ga_run_id, data.best_length);
        }
        
        const latlngs = data.steps.map((s) => [s.y, s.x]);
        
        if (routePolyline) {
            map.removeLayer(routePolyline);
        }
        
        if (latlngs.length > 0) {
            routePolyline = L.polyline(latlngs, {
                color: "#2563eb",
                weight: 3,
            }).addTo(map);
            
            map.fitBounds(routePolyline.getBounds(), { padding: [20, 20] });
        }
        
    } catch (err) {
        console.error("Ошибка загрузки деталей маршрута:", err);
    }
}

function updateCurrentRunInfo(gaRunId, bestLength) {
    const runText = document.getElementById("currentRunText");
    const bestText = document.getElementById("currentBestText");
    
    if (gaRunId === "—" || Number.isNaN(bestLength)) {
        runText.textContent = "Текущий запуск: —";
        bestText.textContent = "Лучшая длина маршрута: —";
        return;
    }
    
    runText.textContent = `Текущий запуск: ${gaRunId}`;
    bestText.textContent = `Лучшая длина маршрута: ${bestLength.toFixed(3)}`;
}

function updateConvergenceChart(bestLengths) {
    const ctx = document.getElementById("convergenceChart").getContext("2d");
    const labels = bestLengths.map((_, i) => i + 1);
    
    if (convergenceChart) {
        convergenceChart.destroy();
    }
    
    convergenceChart = new Chart(ctx, {
        type: "line",
        data: {
            labels,
            datasets: [
                {
                    label: "Лучшая длина",
                    data: bestLengths,
                },
            ],
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    display: true,
                },
            },
            scales: {
                x: {
                    title: {
                        display: true,
                        text: "Поколение",
                    },
                },
                y: {
                    title: {
                        display: true,
                        text: "Лучшая длина маршрута",
                    },
                },
            },
        },
    });
}