const firstYear = document.querySelector("#first-year");
const finalsRows = document.querySelectorAll(".finals-table tbody tr");

for (let year = 2000; year <= 2025; year++) {
  firstYear.add(new Option(year, year));
}

function updateFinals() {
  const since = Number(firstYear.value);
  let trips = 0;
  let titles = 0;
  for (const row of finalsRows) {
    let rowTrips = 0;
    for (const entry of row.querySelectorAll("[data-year]")) {
      entry.hidden = Number(entry.dataset.year) < since;
      if (entry.hidden) continue;
      rowTrips++;
      if (entry.matches("strong")) titles++;
    }
    row.cells[1].textContent = rowTrips;
    row.querySelector(".no-finals").hidden = rowTrips > 0;
    trips += rowTrips;
  }
  const period = since === 2025 ? "In 2025" : `From ${since} through 2025`;
  const appearances = trips === 1 ? "1 trip" : `${trips} trips`;
  const championships = titles === 1 ? "1 title" : `${titles} titles`;
  document.querySelector("#finals-summary").textContent =
    `${period}, the Mavericks, Rangers and Stars made ${appearances} to a final and won ${championships}. The Cowboys made 0 trips.`;
}

firstYear.addEventListener("change", updateFinals);
document.querySelector(".finals-controls").hidden = false;
updateFinals();
