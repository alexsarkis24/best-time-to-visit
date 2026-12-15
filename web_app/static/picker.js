// City picker: suggests places while the user types, so "Portland" can mean Oregon or Maine.
// Without JavaScript the form still works: typed names are matched on the server.

const form = document.getElementById("compare-form");
const input = document.getElementById("city");
const list = document.getElementById("suggestions");
const chosen = document.getElementById("chosen");
const maxPlaces = Number(form.dataset.max);

let timer;
let latestRequest = 0;

function closeList() {
    list.hidden = true;
    list.replaceChildren();
}

function showMessage(text) {
    const message = document.createElement("p");
    message.textContent = text;
    const item = document.createElement("li");
    item.append(message);
    list.replaceChildren(item);
    list.hidden = false;
}

function choose(place) {
    const alreadyChosen = chosen.querySelector(`input[value="${place.id}"]`);
    if (!alreadyChosen) {
        const chip = document.createElement("span");
        chip.className = "chip";

        const hidden = document.createElement("input");
        hidden.type = "hidden";
        hidden.name = "place";
        hidden.value = place.id;

        const remove = document.createElement("button");
        remove.type = "button";
        remove.textContent = "×";
        remove.setAttribute("aria-label", `Remove ${place.label}`);
        remove.addEventListener("click", () => {
            chip.remove();
            input.disabled = false;
            input.focus();
        });

        chip.append(place.label, hidden, remove);
        chosen.append(chip);
    }
    input.value = "";
    input.placeholder = "Add another city";
    input.disabled = chosen.children.length >= maxPlaces;
    closeList();
    input.focus();
}

function showPlaces(places) {
    if (!places.length) {
        showMessage("No matching places. Check the spelling.");
        return;
    }
    list.replaceChildren(...places.map(place => {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = place.label;
        button.addEventListener("click", () => choose(place));
        const item = document.createElement("li");
        item.append(button);
        return item;
    }));
    list.hidden = false;
}

async function suggest() {
    const query = input.value.trim();
    if (query.length < 2 || query.includes(",")) {
        closeList();
        return;
    }
    const request = ++latestRequest;
    try {
        const response = await fetch(`/api/places?q=${encodeURIComponent(query)}`);
        const data = await response.json();
        if (request !== latestRequest || input.value.trim() !== query) return; // a newer search replaced this one
        response.ok ? showPlaces(data.places) : showMessage(data.error);
    } catch {
        if (request === latestRequest) closeList();
    }
}

input.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(suggest, 250);
});

// Arrow keys move through the suggestions, Enter picks one and Escape closes the list.
document.getElementById("picker").addEventListener("keydown", event => {
    if (event.key === "Escape") closeList();
    if (event.key === "Enter" && event.target === input && !list.hidden) {
        const first = list.querySelector("button");
        if (first) {
            event.preventDefault();
            first.click();
        }
    }
    if (event.key !== "ArrowDown" && event.key !== "ArrowUp") return;
    const stops = [input, ...list.querySelectorAll("button")];
    const next = stops.indexOf(document.activeElement) + (event.key === "ArrowDown" ? 1 : -1);
    if (stops[next]) {
        event.preventDefault();
        stops[next].focus();
    }
});

document.addEventListener("click", event => {
    if (!event.target.closest("#picker")) closeList();
});
