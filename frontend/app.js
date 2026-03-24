const form = document.getElementById("recommendForm");
const statusEl = document.getElementById("status");
const flightsTable = document.getElementById("flightsTable");
const hotelsTable = document.getElementById("hotelsTable");
const weatherInfo = document.getElementById("weatherInfo");
const demoBtn = document.getElementById("demoBtn");
const apiUrlInput = document.getElementById("apiUrl");

if (apiUrlInput && window.location.hostname !== "127.0.0.1" && window.location.hostname !== "localhost") {
  apiUrlInput.value = window.location.origin;
}

function setStatus(message, isError = false) {
  statusEl.textContent = message;
  statusEl.classList.toggle("error", isError);
}

function asMoney(value) {
  if (value === undefined || value === null || Number.isNaN(Number(value))) {
    return "-";
  }
  return `$${Number(value).toFixed(2)}`;
}

function buildFlightsRows(flights) {
  if (!Array.isArray(flights) || flights.length === 0) {
    return '<tr><td colspan="5" class="placeholder">No flights returned.</td></tr>';
  }

  return flights
    .map((flight) => {
      const route = [flight.origin, flight.destination, flight.target_location]
        .filter(Boolean)
        .join(" -> ");

      return `
        <tr>
          <td>${flight.travel_code ?? "-"}</td>
          <td>${route || "-"}</td>
          <td>${flight.flight_type ?? flight.status ?? "-"}</td>
          <td>${asMoney(flight.estimated_price ?? flight.price)}</td>
          <td>${flight.score ?? "-"}</td>
        </tr>
      `;
    })
    .join("");
}

function buildHotelRows(hotels) {
  if (!Array.isArray(hotels) || hotels.length === 0) {
    return '<tr><td colspan="5" class="placeholder">No hotels returned.</td></tr>';
  }

  return hotels
    .map(
      (hotel) => `
      <tr>
        <td>${hotel.travel_code ?? "-"}</td>
        <td>${hotel.hotel_name ?? "-"}</td>
        <td>${hotel.location ?? "-"}</td>
        <td>${asMoney(hotel.estimated_total ?? hotel.price)}</td>
        <td>${hotel.score ?? "-"}</td>
      </tr>
    `,
    )
    .join("");
}

function renderWeather(weather) {
  if (!weather || typeof weather !== "object") {
    weatherInfo.textContent = "Weather data unavailable.";
    return;
  }

  weatherInfo.innerHTML = `
    <strong>${weather.city ?? "Unknown City"}</strong>
    <span>${weather.description ?? "No description"}</span>
    <span>Temp: ${weather.temperature ?? "-"} C</span>
    <span>Humidity: ${weather.humidity ?? "-"}%</span>
    <span>Rain: ${weather.rain ?? "-"} mm</span>
  `;
}

function renderResponse(payload) {
  flightsTable.innerHTML = buildFlightsRows(payload.recommended_flights || []);
  hotelsTable.innerHTML = buildHotelRows(payload.recommended_hotels || []);
  renderWeather(payload.weather_info || {});
}

async function fetchRecommendations() {
  const apiUrl = document.getElementById("apiUrl").value.trim().replace(/\/$/, "");
  const payload = {
    user_id: Number(document.getElementById("userId").value),
    budget: Number(document.getElementById("budget").value),
    location: document.getElementById("location").value.trim(),
    days: Number(document.getElementById("days").value),
  };

  setStatus("Requesting recommendations...");

  const response = await fetch(`${apiUrl}/recommend`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(`API error ${response.status}: ${text}`);
  }

  const data = await response.json();
  renderResponse(data);
  setStatus("Recommendation request completed.");
}

function loadDemoData() {
  const demo = {
    recommended_flights: [
      {
        travel_code: 120,
        origin: "Brasilia",
        destination: "Sao Paulo",
        flight_type: "premium",
        estimated_price: 820.0,
        score: 1.913,
      },
      {
        travel_code: 188,
        origin: "Recife",
        destination: "Sao Paulo",
        flight_type: "economic",
        estimated_price: 640.0,
        score: 1.841,
      },
    ],
    recommended_hotels: [
      {
        travel_code: 120,
        hotel_name: "Hotel AF",
        location: "Sao Paulo (SP)",
        estimated_total: 417.3,
        score: 1.913,
      },
      {
        travel_code: 188,
        hotel_name: "Hotel Central Paulista",
        location: "Sao Paulo (SP)",
        estimated_total: 510.0,
        score: 1.841,
      },
    ],
    weather_info: {
      city: "Sao Paulo",
      description: "partly cloudy",
      temperature: 26.2,
      humidity: 63,
      rain: 0.0,
    },
  };

  renderResponse(demo);
  setStatus("Demo data loaded (offline mode).");
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await fetchRecommendations();
  } catch (error) {
    setStatus(error.message || "Failed to get recommendations.", true);
  }
});

demoBtn.addEventListener("click", loadDemoData);
