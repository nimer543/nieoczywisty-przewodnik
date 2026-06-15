
let map;
let markers = [];
let bidFormHtml = '';
let crowdReportHtml = '';
let tempMarker = null;
let currentCategory = null;
let selectedAuctionId = null;

const API_URL = ""; 

// Stan autoryzacji
let currentUser = null;
let userToken = localStorage.getItem("token") || null;


window.addEventListener("DOMContentLoaded", () => {
    initMap();
    checkAuth();
    loadAuctions();
    
    const startInput = document.getElementById("add-start-date");
    const endInput = document.getElementById("add-end-date");
    const now = new Date();
    
    startInput.value = formatDateTimeLocal(now);
    
    const tomorrow = new Date();
    tomorrow.setDate(tomorrow.getDate() + 7); 
    endInput.value = formatDateTimeLocal(tomorrow);
});

function formatDateTimeLocal(date) {
    const tzoffset = date.getTimezoneOffset() * 60000;
    const localISOTime = (new Date(date - tzoffset)).toISOString().slice(0, 16);
    return localISOTime;
}

function toggleDateInputs() {
    const noLimit = document.getElementById("add-no-limit").checked;
    const startInput = document.getElementById("add-start-date");
    const endInput = document.getElementById("add-end-date");
    const dateRow = document.getElementById("date-inputs-row");
    
    if (noLimit) {
        startInput.disabled = true;
        endInput.disabled = true;
        startInput.required = false;
        endInput.required = false;
        dateRow.style.opacity = "0.5"; 
    } else {
        startInput.disabled = false;
        endInput.disabled = false;
        startInput.required = true;
        endInput.required = true;
        dateRow.style.opacity = "1";
    }
}

async function geocodeAddress() {
    const addressInput = document.getElementById("add-address");
    const address = addressInput.value.trim();
    const alertContainer = "add-alert-container";
    
    if (!address) {
        showAlert(alertContainer, "Proszę najpierw wpisać adres.", "error");
        return;
    }
    
    try {
        showAlert(alertContainer, "Szukanie adresu na mapie...", "success");
        
        const response = await fetch(`https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(address)}&format=json&limit=1`);
        if (!response.ok) throw new Error("Błąd sieci podczas szukania adresu");
        const results = await response.json();
        
        if (results.length === 0) {
            throw new Error("Nie znaleziono podanego adresu. Spróbuj doprecyzować wpis (np. dodać miasto).");
        }
        
        const lat = parseFloat(results[0].lat).toFixed(6);
        const lon = parseFloat(results[0].lon).toFixed(6);
        
        document.getElementById("add-latitude").value = lat;
        document.getElementById("add-longitude").value = lon;
        
        if (tempMarker) {
            map.removeLayer(tempMarker);
        }
        tempMarker = L.marker([lat, lon], {
            icon: L.divIcon({
                className: 'temp-marker',
                html: '📍',
                iconSize: [30, 30],
                iconAnchor: [15, 30]
            })
        }).addTo(map);
        
        map.setView([lat, lon], 14);
        
        showAlert(alertContainer, "Adres został znaleziony i oznaczony na mapie!", "success");
    } catch (error) {
        showAlert(alertContainer, error.message, "error");
    }
}

function initMap() {
    // Centrowanie mapy
    map = L.map('map').setView([52.2297, 21.0122], 6);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '© OpenStreetMap contributors'
    }).addTo(map);

    map.on('click', (e) => {
        const lat = e.latlng.lat.toFixed(6);
        const lng = e.latlng.lng.toFixed(6);
        
        
        document.getElementById("add-latitude").value = lat;
        document.getElementById("add-longitude").value = lng;
        
        
        if (tempMarker) {
            map.removeLayer(tempMarker);
        }
        tempMarker = L.marker([lat, lng], {
            icon: L.divIcon({
                className: 'temp-marker',
                html: '📍',
                iconSize: [30, 30],
                iconAnchor: [15, 30]
            })
        }).addTo(map);
        
        if (userToken) {
            showTab('add-tab');
            showAlert('add-alert-container', 'Lokalizacja została wybrana na mapie!', 'success');
        } else {
            showAlert('login-alert-container', 'Zaloguj się, aby móc dodać to miejsce na mapie.', 'error');
            showTab('auth-tab');
        }
    });
}


function clearMarkers() {
    markers.forEach(m => map.removeLayer(m));
    markers = [];
}

function displayAuctionsOnMap(auctions) {
    clearMarkers();
    
    const categoryEmojis = {
        'Spokój': '😌',
        'Lokalna kuchnia': '🍲',
        'Przygoda': '🧗',
        'Historia i Zabytki': '🏰'
    };

    auctions.forEach(a => {
        const emoji = categoryEmojis[a.category] || '📍';
        const marker = L.marker([a.latitude, a.longitude]).addTo(map);
        
        const price = `${a.starting_price} PLN`;
        
        const popupContent = `
            <strong>${a.title}</strong><br>
            Kategoria: ${emoji} ${a.category}<br>
            Cena wstępu: <strong>${price}</strong><br>
            Tłok: <span class="crowd-indicator crowd-${a.crowd_status}">${a.crowd_status}</span><br>
            <button onclick="selectAuction(${a.id})" class="btn-secondary" style="margin-top:8px; padding: 4px 8px; font-size:11px;">Zobacz szczegóły</button>
        `;
        
        marker.bindPopup(popupContent);
        markers.push(marker);
    });
}



async function loadAuctions() {
    let url = `${API_URL}/auctions?status_filter=active`;
    if (currentCategory) {
        url += `&category=${encodeURIComponent(currentCategory)}`;
    }
    
    const headers = {};
    if (userToken) {
        headers["Authorization"] = `Bearer ${userToken}`;
    }

    try {
        const response = await fetch(url, { headers });
        if (!response.ok) throw new Error("Błąd podczas pobierania danych");
        const auctions = await response.json();
        
        displayAuctionsOnMap(auctions);
        renderPublicList(auctions);
        
        
        loadMySubmissions();
    } catch (error) {
        console.error("loadAuctions error:", error);
    }
}

async function loadMySubmissions() {
    const card = document.getElementById("my-submissions-card");
    const listContainer = document.getElementById("my-submissions-list");
    
    if (!userToken) {
        card.style.display = "none";
        return;
    }
    
    card.style.display = "block";
    
    try {
        const response = await fetch(`${API_URL}/auctions?owner_filter=mine`, {
            headers: { "Authorization": `Bearer ${userToken}` }
        });
        
        if (!response.ok) throw new Error("Błąd podczas pobierania twoich zgłoszeń");
        const submissions = await response.json();
        
        if (submissions.length === 0) {
            listContainer.innerHTML = "<p>Brak własnych zgłoszeń.</p>";
            return;
        }
        
        const statusColors = {
            'pending': '#f1c40f', 
            'approved': '#2ecc71', 
            'rejected': '#e74c3c', 
            'requires_verification': '#e67e22' 
        };
        
        let html = '<table style="width:100%; font-size:13px; text-align:left; border-collapse: collapse;">';
        html += '<tr style="background:#eee;"><th style="padding:5px;">Nazwa</th><th style="padding:5px;">Status</th><th style="padding:5px;">Akcja</th></tr>';
        
        submissions.forEach(s => {
            const color = statusColors[s.verification_status] || '#7f8c8d';
            const statusBadge = `<span style="font-size:10px; padding:2px 5px; color:#fff; background-color:${color}; border-radius:3px; font-weight:bold;">${s.verification_status}</span>`;
            
            html += `<tr style="border-bottom: 1px solid #ddd;">
                <td style="padding:5px;"><strong>${s.title}</strong><br><small>${s.category}</small></td>
                <td style="padding:5px;">${statusBadge}</td>
                <td style="padding:5px;"><button onclick="selectAuction(${s.id})" class="btn-secondary" style="padding: 2px 6px; font-size: 11px;">Wybierz</button></td>
            </tr>`;
        });
        
        html += '</table>';
        listContainer.innerHTML = html;
    } catch (error) {
        console.error("loadMySubmissions error:", error);
        listContainer.innerHTML = `<p style="color:red; font-size:12px;">Błąd: ${error.message}</p>`;
    }
}

function renderPublicList(auctions) {
    const listContainer = document.getElementById("public-auctions-list");
    if (auctions.length === 0) {
        listContainer.innerHTML = "<p>Brak aktywnych miejsc w tej kategorii.</p>";
        return;
    }

    let html = '<table style="width:100%; font-size:13px; text-align:left; border-collapse: collapse;">';
    html += '<tr style="background:#eee;"><th style="padding:5px;">Nazwa</th><th style="padding:5px;">Cena</th><th style="padding:5px;">Akcja</th></tr>';
    
    auctions.forEach(a => {
        const price = `${a.starting_price} PLN`;
        html += `<tr style="border-bottom: 1px solid #ddd;">
            <td style="padding:5px;"><strong>${a.title}</strong><br><small>${a.category}</small></td>
            <td style="padding:5px;">${price}</td>
            <td style="padding:5px;"><button onclick="selectAuction(${a.id})" class="btn-secondary" style="padding: 2px 6px; font-size: 11px;">Wybierz</button></td>
        </tr>`;
    });
    html += '</table>';
    listContainer.innerHTML = html;
}


async function selectAuction(id) {
    selectedAuctionId = id;
    showTab('details-tab');
    
    const detailContent = document.getElementById("detail-content");
    const detailPlaceholder = document.getElementById("detail-placeholder");
    
    detailPlaceholder.innerHTML = "<p>Ładowanie szczegółów...</p>";
    detailPlaceholder.style.display = "block";
    detailContent.style.display = "none";
    
    const headers = {};
    if (userToken) {
        headers["Authorization"] = `Bearer ${userToken}`;
    }

    try {
        const response = await fetch(`${API_URL}/auctions/${id}`, { headers });
        if (!response.ok) throw new Error("Nie znaleziono aukcji");
        const a = await response.json();
        
        
        map.panTo([a.latitude, a.longitude]);
        
        renderDetailPanel(a);
        
        detailPlaceholder.style.display = "none";
        detailContent.style.display = "block";
    } catch (error) {
        detailPlaceholder.innerHTML = `<p style="color:red;">Błąd: ${error.message}</p>`;
    }
}

function renderDetailPanel(a) {
    const detailContent = document.getElementById("detail-content");
    const imageHtml = a.image_filename 
        ? `<img src="/uploads/${a.image_filename}" class="gem-img" alt="${a.title}">`
        : `<div style="background:#eee; height:120px; text-align:center; line-height:120px; color:#aaa; margin-bottom:15px; border-radius:6px;">Brak zdjęcia</div>`;
        
    const priceText = `Cena wstępu / bilet: <strong>${a.starting_price} PLN</strong>`;

    const statusBadge = `<span class="status-badge status-${a.verification_status}">${a.verification_status}</span>`;

    
    const startDateFormatted = new Date(a.start_date).toLocaleString('pl-PL');
    const endDate = new Date(a.end_date);
    const isNoLimit = endDate.getFullYear() > (new Date().getFullYear() + 50); 
    const endDateFormatted = isNoLimit ? "Brak limitu czasowego" : endDate.toLocaleString('pl-PL');

    if (userToken) {
        bidFormHtml = '';
        
        crowdReportHtml = `
            <div style="margin-top: 15px; background: #f8f9f9; padding: 10px; border-radius: 4px;">
                <strong style="font-size:12px; display:block; margin-bottom:6px;">Zgłoś aktualną frekwencję (tłok):</strong>
                <div style="display:flex; gap:5px;">
                    <button class="btn-secondary" style="background:#58d68d; font-size:11px; flex:1;" onclick="reportCrowd(${a.id}, 'Pusto')">🟢 Pusto</button>
                    <button class="btn-secondary" style="background:#5dade2; font-size:11px; flex:1;" onclick="reportCrowd(${a.id}, 'Normalnie')">🔵 Normalnie</button>
                    <button class="btn-secondary" style="background:#ec7063; font-size:11px; flex:1;" onclick="reportCrowd(${a.id}, 'Tłoczno')">🔴 Tłoczno</button>
                </div>
            </div>
        `;
    } else {
        bidFormHtml = `
            <div class="alert alert-error" style="margin-top: 15px;">
                <a href="#" onclick="showTab('auth-tab')">Zaloguj się</a>, aby móc dokonać rezerwacji miejsca i zgłaszać frekwencję.
            </div>
        `;
    }

    let deleteBtnHtml = "";
    if (currentUser && (currentUser.role === "admin" || currentUser.id === a.owner_id)) {
        deleteBtnHtml = `
            <div style="margin-top: 15px; border-top: 1px solid #eee; padding-top: 15px;">
                <button class="btn-secondary" style="background:#e74c3c; width:100%; font-weight: bold;" onclick="deleteAuction(${a.id})">❌ Usuń to miejsce / wydarzenie</button>
            </div>
        `;
    }

    detailContent.innerHTML = `
        ${statusBadge}
        <h3>${a.title}</h3>
        ${imageHtml}
        
        <p style="font-size: 13px; line-height: 1.4; color: #555;">${a.description}</p>
        
        <div style="font-size:12px; margin-bottom:12px;">
            <span>Nastrój: <strong>${a.category}</strong></span><br>
            <span>Wystawca: <strong>${a.owner_username}</strong></span><br>
            <span>Obłożenie: <span class="crowd-indicator crowd-${a.crowd_status}">${a.crowd_status}</span></span>
        </div>

        <div class="price-box">
            <span>${priceText}</span><br>
            <span style="font-size:11px; color:#666;">Data ważności: ${endDateFormatted}</span>
        </div>

        ${bidFormHtml}
        ${crowdReportHtml}
        ${deleteBtnHtml}
    `;
}

async function deleteAuction(id) {
    if (!confirm("Czy na pewno chcesz usunąć to miejsce/wydarzenie?")) {
        return;
    }
    
    try {
        const response = await fetch(`${API_URL}/auctions/${id}`, {
            method: "DELETE",
            headers: {
                "Authorization": `Bearer ${userToken}`
            }
        });
        
        if (!response.ok) {
            const data = await response.json();
            throw new Error(data.detail || "Błąd podczas usuwania");
        }
        
        alert("Miejsce/wydarzenie zostało pomyślnie usunięte!");
        showTab('details-tab');
        document.getElementById("detail-content").style.display = "none";
        document.getElementById("detail-placeholder").style.display = "block";
        document.getElementById("detail-placeholder").innerHTML = "<p>Wybierz pinezkę na mapie lub pozycję z listy...</p>";
        
        
        loadAuctions();
        if (currentUser && currentUser.role === "admin") {
            loadAdminAuctions();
        }
    } catch (error) {
        alert("Błąd: " + error.message);
    }
}


async function reportCrowd(auctionId, status) {
    try {
        const formData = new FormData();
        formData.append("crowd_status", status);
        
        const response = await fetch(`${API_URL}/auctions/${auctionId}/report-crowd`, {
            method: "POST",
            headers: {
                "Authorization": `Bearer ${userToken}`
            },
        });
        
        if (!response.ok) {
            const data = await response.json();
            throw new Error(data.detail || "Błąd podczas zgłaszania frekwencji");
        }
        
        alert(`Status obłożenia został zgłoszony jako: ${status}`);
        
        selectAuction(auctionId);
        loadAuctions();
    } catch (error) {
        alert("Błąd: " + error.message);
    }
}

async function submitNewAuction(event) {
    event.preventDefault();
    const alertContainer = "add-alert-container";
    
    const title = document.getElementById("add-title").value;
    const description = document.getElementById("add-description").value;
    const category = document.getElementById("add-category").value;
    const price = document.getElementById("add-price").value;
    const start = document.getElementById("add-start-date").value;
    const end = document.getElementById("add-end-date").value;
    let lat = document.getElementById("add-latitude").value;
    let lng = document.getElementById("add-longitude").value;
    const address = document.getElementById("add-address").value.trim();
    const fileInput = document.getElementById("add-file");

    
    if (!title.trim()) {
        showAlert(alertContainer, "Proszę podać nazwę doświadczenia/miejsca.", "error");
        return;
    }
    if (!description.trim()) {
        showAlert(alertContainer, "Proszę podać opis i dowód autentyczności (Hidden Gem).", "error");
        return;
    }
    if (!price || isNaN(parseFloat(price)) || parseFloat(price) < 0) {
        showAlert(alertContainer, "Proszę podać poprawną cenę wstępu (większą lub równą 0).", "error");
        return;
    }
    const noLimit = document.getElementById("add-no-limit").checked;
    if (!noLimit) {
        if (!start) {
            showAlert(alertContainer, "Proszę podać datę rozpoczęcia.", "error");
            return;
        }
        if (!end) {
            showAlert(alertContainer, "Proszę podać datę zakończenia.", "error");
            return;
        }
        if (new Date(start) > new Date(end)) {
            showAlert(alertContainer, "Data rozpoczęcia nie może być późniejsza niż data zakończenia.", "error");
            return;
        }
    }

    
    if ((!lat || !lng) && !address) {
        showAlert(alertContainer, "Proszę wybrać lokalizację na mapie lub podać adres.", "error");
        return;
    }

    if ((!lat || !lng) && address) {
        showAlert(alertContainer, "Trwa automatyczne ustalanie lokalizacji dla podanego adresu...", "success");
        try {
            const geocodeResp = await fetch(`https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(address)}&format=json&limit=1`);
            if (!geocodeResp.ok) throw new Error("Błąd sieci podczas ustalania adresu.");
            const results = await geocodeResp.json();
            if (results.length === 0) {
                showAlert(alertContainer, "Nie znaleziono podanego adresu. Proszę go poprawić lub kliknąć punkt na mapie.", "error");
                return;
            }
            lat = parseFloat(results[0].lat).toFixed(6);
            lng = parseFloat(results[0].lon).toFixed(6);
            document.getElementById("add-latitude").value = lat;
            document.getElementById("add-longitude").value = lng;
        } catch (err) {
            showAlert(alertContainer, "Nie udało się ustalić lokalizacji dla podanego adresu. Proszę kliknąć punkt na mapie.", "error");
            return;
        }
    }

    if (!fileInput.files || fileInput.files.length === 0) {
        showAlert(alertContainer, "Proszę dodać zdjęcie miejsca. Zdjęcie jest wymagane.", "error");
        return;
    }

    
    const formData = new FormData();
    formData.append("title", title);
    formData.append("description", description);
    formData.append("category", category);
    formData.append("starting_price", price);
    
    if (!noLimit) {
        formData.append("start_date", start);
        formData.append("end_date", end);
    }
    
    formData.append("latitude", lat);
    formData.append("longitude", lng);
    if (address) {
        formData.append("address", address);
    }
    
    if (fileInput.files[0]) {
        formData.append("file", fileInput.files[0]);
    }

    try {
        const response = await fetch(`${API_URL}/auctions`, {
            method: "POST",
            headers: {
                "Authorization": `Bearer ${userToken}`
            },
            body: formData
        });
        
        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || "Błąd podczas dodawania zgłoszenia");
        }

        showAlert(alertContainer, "Miejsce dodane i wysłane do moderacji przez administratora!", "success");
        document.getElementById("add-auction-form").reset();
        document.getElementById("file-name-display").textContent = "Brak wybranego pliku";
        if (tempMarker) {
            map.removeLayer(tempMarker);
            tempMarker = null;
        }

        loadAuctions();
        
        setTimeout(() => {
            selectAuction(data.id);
        }, 1500);
    } catch (error) {
        showAlert(alertContainer, error.message, "error");
    }
}



async function checkAuth() {
    const authInfo = document.getElementById("auth-info");
    const addTabBtn = document.getElementById("add-tab-btn");
    const adminTabBtn = document.getElementById("admin-tab-btn");

    if (!userToken) {
        currentUser = null;
        authInfo.innerHTML = `
            <span>Brak zalogowanego użytkownika</span>
            <button onclick="showTab('auth-tab')" class="btn-secondary" style="background:#34495e;">Zaloguj się</button>
        `;
        addTabBtn.style.display = "none";
        adminTabBtn.style.display = "none";
        return;
    }

    try {
        
        const response = await fetch(`${API_URL}/users`, {
            headers: { "Authorization": `Bearer ${userToken}` }
        });
        
        if (!response.ok) {
            throw new Error("Expired session");
        }

        const payload = JSON.parse(atob(userToken.split('.')[1]));
        const username = payload.sub;
        
        const users = await response.json();
        const matched = users.find(u => u.username === username);
        currentUser = matched;
        
        authInfo.innerHTML = `
            <span>Witaj, <strong>👤 ${username}</strong> (${matched.role})</span>
            <button onclick="logout()">Wyloguj</button>
        `;
        
        addTabBtn.style.display = "inline-block";
        
        
        if (matched.role === "admin") {
            adminTabBtn.style.display = "inline-block";
            loadAdminAuctions();
        } else {
            adminTabBtn.style.display = "none";
        }
    } catch (e) {
        console.error("Auth check failed, logging out:", e);
        logout();
    }
}


async function submitLogin(e) {
    e.preventDefault();
    const userField = document.getElementById("login-username").value;
    const passField = document.getElementById("login-password").value;
    const alertContainer = "login-alert-container";

    if (!userField.trim()) {
        showAlert(alertContainer, "Proszę wpisać nazwę użytkownika.", "error");
        return;
    }
    if (!passField.trim()) {
        showAlert(alertContainer, "Proszę wpisać hasło.", "error");
        return;
    }

    const body = new URLSearchParams();
    body.append("username", userField);
    body.append("password", passField);

    try {
        const response = await fetch(`${API_URL}/token`, {
            method: "POST",
            headers: { "Content-Type": "application/x-www-form-urlencoded" },
            body: body
        });
        
        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || "Niepoprawne dane logowania");
        }

        userToken = data.access_token;
        localStorage.setItem("token", userToken);
        
        showAlert(alertContainer, "Zalogowano pomyślnie!", "success");
        document.getElementById("login-form").reset();
        
        setTimeout(() => {
            checkAuth();
            loadAuctions();
            showTab('details-tab');
        }, 1000);
    } catch (error) {
        showAlert(alertContainer, error.message, "error");
    }
}


async function submitRegister(e) {
    e.preventDefault();
    const user = document.getElementById("reg-username").value;
    const email = document.getElementById("reg-email").value;
    const pass = document.getElementById("reg-password").value;
    const alertContainer = "register-alert-container";

    if (!user.trim()) {
        showAlert(alertContainer, "Proszę wpisać nazwę użytkownika.", "error");
        return;
    }
    if (!email.trim()) {
        showAlert(alertContainer, "Proszę wpisać adres e-mail.", "error");
        return;
    }
    if (!email.includes("@")) {
        showAlert(alertContainer, "Proszę wpisać poprawny adres e-mail (np. nazwa@domena.pl).", "error");
        return;
    }
    if (!pass.trim()) {
        showAlert(alertContainer, "Proszę wpisać hasło.", "error");
        return;
    }
    if (pass.length < 5) {
        showAlert(alertContainer, "Hasło musi mieć co najmniej 5 znaków.", "error");
        return;
    }

    try {
        const response = await fetch(`${API_URL}/register`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username: user, email, password: pass })
        });
        
        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || "Błąd podczas rejestracji");
        }

        showAlert(alertContainer, "Konto zostało utworzone! Przełączanie na logowanie...", "success");
        document.getElementById("register-form").reset();
        
        setTimeout(() => {
            toggleAuthMode(true);
        }, 1500);
    } catch (error) {
        showAlert(alertContainer, error.message, "error");
    }
}

function logout() {
    localStorage.removeItem("token");
    userToken = null;
    currentUser = null;
    checkAuth();
    loadAuctions();
    showTab('details-tab');
    selectedAuctionId = null;
    document.getElementById("detail-content").style.display = "none";
    document.getElementById("detail-placeholder").style.display = "block";
    document.getElementById("detail-placeholder").innerHTML = "<p>Wybierz pinezkę na mapie lub pozycję z listy aktywnych miejsc, aby zobaczyć szczegóły.</p>";
}



async function loadAdminAuctions() {
    const listContainer = document.getElementById("admin-moderation-list");
    
    try {
        const response = await fetch(`${API_URL}/admin/auctions`, {
            headers: { "Authorization": `Bearer ${userToken}` }
        });
        
        if (!response.ok) throw new Error("Błąd podczas pobierania listy moderacji");
        const auctions = await response.json();
        
        const pendingItems = auctions.filter(a => a.verification_status === "pending" || a.verification_status === "requires_verification");
        
        if (pendingItems.length === 0) {
            listContainer.innerHTML = "<p>Brak zgłoszeń oczekujących na weryfikację.</p>";
            return;
        }

        let html = "";
        pendingItems.forEach(a => {
            const imagePreview = a.image_filename 
                ? `<img src="/uploads/${a.image_filename}" style="width:80px; height:60px; object-fit:cover; border-radius:4px; margin-right:10px;">`
                : `<div style="width:80px; height:60px; background:#ddd; line-height:60px; text-align:center; font-size:10px; border-radius:4px; margin-right:10px; display:inline-block; color:#aaa;">Brak zdjęcia</div>`;
            
            
            const startDateStr = new Date(a.start_date).toLocaleDateString('pl-PL');
            const endDate = new Date(a.end_date);
            const isNoLimit = endDate.getFullYear() > (new Date().getFullYear() + 50);
            const endDateStr = isNoLimit ? "Brak limitu" : endDate.toLocaleDateString('pl-PL');

            const locationText = a.address ? `Adres: <strong>${a.address}</strong>` : `Współrzędne: <strong>${a.latitude}, ${a.longitude}</strong>`;

            html += `
                <div class="moderation-item" style="border:1px solid #ddd; padding:12px; margin-bottom:10px; border-radius:6px; background:#fff; display:block;">
                    <div style="display:flex; justify-content:space-between; align-items:start; gap:10px; margin-bottom:10px;">
                        <div style="display:flex; align-items:start;">
                            ${imagePreview}
                            <div>
                                <strong style="font-size:14px; color:#2c3e50;">${a.title}</strong> 
                                <span style="font-size:11px; padding:2px 6px; background:#e1f5fe; border-radius:4px; margin-left:5px; color:#0288d1; font-weight:bold;">${a.category}</span>
                                <span class="status-badge status-${a.verification_status}" style="margin-left:5px; font-size:10px; padding:2px 5px;">${a.verification_status}</span>
                                <br>
                                <span style="font-size:11px; color:#7f8c8d; display:block; margin-top:4px;">Dodał: <strong>${a.owner_username}</strong></span>
                            </div>
                        </div>
                        <div class="admin-actions" style="display:flex; gap:5px; flex-shrink:0;">
                            <button class="btn-approve" style="padding:4px 8px; font-size:11px;" onclick="moderateAuction(${a.id}, 'approved')">Zatwierdź</button>
                            <button class="btn-reject" style="padding:4px 8px; font-size:11px; background:#e74c3c;" onclick="moderateAuction(${a.id}, 'rejected')">Odrzuć</button>
                        </div>
                    </div>
                    
                    <div style="font-size:12px; color:#555; background:#f8f9fa; padding:8px; border-radius:4px; margin-bottom:8px; border-left:3px solid #3498db; line-height:1.4;">
                        <strong>Opis:</strong> ${a.description}
                    </div>
                    
                    <div style="font-size:11px; color:#7f8c8d; display:flex; gap:15px; flex-wrap:wrap; background:#fcfcfc; padding:4px 8px; border-radius:4px;">
                        <span>📍 ${locationText}</span>
                        <span>💰 Bilet: <strong>${a.starting_price} PLN</strong></span>
                        <span>📅 Okres: <strong>${startDateStr} - ${endDateStr}</strong></span>
                    </div>
                </div>
            `;
        });
        listContainer.innerHTML = html;
    } catch (error) {
        listContainer.innerHTML = `<p style="color:red;">Błąd ładowania: ${error.message}</p>`;
    }
}

async function moderateAuction(auctionId, status) {
    const alertContainer = "admin-alert-container";
    try {
        const response = await fetch(`${API_URL}/admin/auctions/${auctionId}/moderate`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${userToken}`
            },
            body: JSON.stringify({ verification_status: status })
        });
        
        if (!response.ok) {
            const data = await response.json();
            throw new Error(data.detail || "Błąd moderacji");
        }
        
        showAlert(alertContainer, `Zgłoszenie zostało pomyślnie zmoderowane jako: ${status}`, "success");
        loadAdminAuctions();
        loadAuctions();
    } catch (error) {
        showAlert(alertContainer, error.message, "error");
    }
}

async function triggerAgingVerification() {
    const alertContainer = "admin-alert-container";
    try {
        const response = await fetch(`${API_URL}/admin/auctions/aging?simulate=True`, {
            headers: {
                "Authorization": `Bearer ${userToken}`
            }
        });
        
        if (!response.ok) throw new Error("Błąd podczas symulacji starzenia");
        const agedAuctions = await response.json();
        
        if (agedAuctions.length === 0) {
            showAlert(alertContainer, "Brak miejsc zakwalifikowanych jako przedawnione (ostatnio zmienionych > 1 min temu).", "success");
        } else {
            showAlert(alertContainer, `Pomyślnie zweryfikowano bazę. Znaleziono ${agedAuctions.length} miejsc wymagających ponownej weryfikacji.`, "success");
            loadAdminAuctions();
            loadAuctions();
        }
    } catch (error) {
        showAlert(alertContainer, error.message, "error");
    }
}



function showTab(tabId) {
    document.querySelectorAll(".tab-content").forEach(el => el.style.display = "none");
    document.querySelectorAll(".tab-btn").forEach(el => el.classList.remove("active"));
    document.getElementById(tabId).style.display = "block";
    document.getElementById(`${tabId}-btn`).classList.add("active");
}

function toggleAuthMode(showLogin) {
    if (showLogin) {
        document.getElementById("login-card").style.display = "block";
        document.getElementById("register-card").style.display = "none";
    } else {
        document.getElementById("login-card").style.display = "none";
        document.getElementById("register-card").style.display = "block";
    }
}

function filterCategory(category) {
    currentCategory = category;
    
    document.querySelectorAll("#category-filters button").forEach(btn => {
        btn.classList.remove("active");
    });
    
    const event = window.event;
    if (event && event.target) {
        event.target.classList.add("active");
    }
    
    loadAuctions();
}

function showAlert(containerId, message, type) {
    const container = document.getElementById(containerId);
    if (!container) return;
    
    container.innerHTML = `<div class="alert alert-${type}">${message}</div>`;
    
    setTimeout(() => {
        container.innerHTML = "";
    }, 4000);
}

function updateSelectedFileName() {
    const fileInput = document.getElementById("add-file");
    const display = document.getElementById("file-name-display");
    if (fileInput && display) {
        if (fileInput.files && fileInput.files.length > 0) {
            display.textContent = fileInput.files[0].name;
        } else {
            display.textContent = "Brak wybranego pliku";
        }
    }
}

