const BLOCKS = 20;
const STATUS = { ok: "Good", soon: "Service soon", due: "Service now" };
const $ = (id) => document.getElementById(id);

let partBeingServiced = null;

function element(tag, text = "", className = "") {
  const node = document.createElement(tag);
  node.textContent = text; // never innerHTML: names are typed in by people
  node.className = className;
  return node;
}

// Errors are a list of messages, a single message, or FastAPI's own field checks.
function messagesFrom(detail) {
  if (Array.isArray(detail)) return detail.map((item) => (typeof item === "string" ? item : `${item.loc.at(-1)}: ${item.msg}`));
  return [detail || "Something went wrong. Try again."];
}

async function api(path, options) {
  const response = await fetch(path, options);
  const body = await response.json().catch(() => null);
  if (!response.ok) throw Object.assign(new Error("Request failed"), { messages: messagesFrom(body?.detail) });
  return body;
}

const postJson = (path, body) =>
  api(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

function drawTread(target, part) {
  const used = part ? part.hours_since_service / part.service_hours : 0;
  const worn = Math.min(BLOCKS, Math.round(used * BLOCKS));
  target.replaceChildren(...Array.from({ length: BLOCKS }, (_, i) => element("i", "", i < worn ? "worn" : "")));
}

function partRow(part) {
  const row = element("li", "", part.status);
  const name = element("div", "", "name");
  name.append(element("strong", part.part), element("small", part.bike));
  const tread = element("div", "", "tread");
  tread.setAttribute("aria-hidden", "true");
  drawTread(tread, part);
  const state = element("div", "", "state");
  state.append(element("strong", STATUS[part.status]), element("small", `${part.hours_since_service} of ${part.service_hours} hours`));
  const button = element("button", "Mark serviced", part.status === "due" ? "dark" : "plain");
  button.setAttribute("aria-label", `Mark ${part.part} on ${part.bike} serviced`);
  button.onclick = () => {
    partBeingServiced = part;
    $("service-title").textContent = `Mark ${part.part} serviced`;
    open("service");
  };
  row.append(name, tread, state, button);
  return row;
}

async function refresh() {
  try {
    const [parts, bikes] = await Promise.all([api("/parts/status"), api("/bikes")]);
    const worst = parts[0]; // the API sorts by wear
    if (!worst) {
      $("headline").textContent = "No parts yet";
      $("summary").textContent = "Add a part to start keeping track of its hours.";
    } else if (worst.status === "ok") {
      $("headline").textContent = "Nothing needs service yet";
      $("summary").textContent = `${worst.part} on ${worst.bike} is next, at ${worst.hours_since_service} of ${worst.service_hours} hours.`;
    } else {
      $("headline").textContent = `${worst.part}: ${STATUS[worst.status].toLowerCase()}`;
      $("summary").textContent = `${worst.hours_since_service} hours of riding on ${worst.bike}. Service is due every ${worst.service_hours} hours.`;
    }
    drawTread($("hero"), worst);
    $("parts").replaceChildren(...parts.map(partRow));
    $("all-parts").hidden = !worst;
    $("bikes").replaceChildren(...bikes.map((bike) => Object.assign(element("option"), { value: bike.name })));
  } catch {
    $("headline").textContent = "Couldn't load your parts";
    $("summary").textContent = "Check that the app is still running, then refresh the page.";
  }
}

function today() {
  const now = new Date();
  now.setMinutes(now.getMinutes() - now.getTimezoneOffset()); // local date, not UTC
  return now.toISOString().slice(0, 10);
}

function open(id) {
  const dialog = $(id);
  dialog.querySelector("form").reset();
  dialog.querySelector(".problem").hidden = true;
  for (const input of dialog.querySelectorAll("input[type=date]")) input.value = today();
  dialog.showModal();
}

function showProblem(dialog, title, messages) {
  const list = element("ul");
  list.append(...messages.map((message) => element("li", message)));
  const box = dialog.querySelector(".problem");
  box.replaceChildren(element("strong", title), list);
  box.hidden = false;
}

// Sends a dialog's form, then closes it and reloads the list, or shows what went wrong.
function onSubmit(id, problemTitle, send) {
  const dialog = $(id);
  const submit = dialog.querySelector(".dark");
  dialog.querySelector("form").onsubmit = async (event) => {
    event.preventDefault();
    submit.disabled = true;
    try {
      $("notice").textContent = await send(new FormData(event.target));
      dialog.close();
      await refresh();
    } catch (error) {
      showProblem(dialog, problemTitle, error.messages ?? ["The app didn't answer. Check that it's still running."]);
    } finally {
      submit.disabled = false;
    }
  };
}

onSubmit("upload", "Nothing was saved. Fix this and upload again.", async (form) => {
  const body = await form.get("file").text();
  const result = await api("/rides/import", { method: "POST", headers: { "Content-Type": "text/csv" }, body });
  return `Rides added: ${result.added}. Already saved: ${result.already_there}.`;
});

onSubmit("part", "The part wasn't added.", async (form) => {
  const bikeName = form.get("bike").trim();
  const bikes = await api("/bikes");
  const bike = bikes.find((each) => each.name === bikeName) ?? (await postJson("/bikes", { name: bikeName }));
  const part = await postJson(`/bikes/${bike.id}/parts`, {
    name: form.get("name"),
    installed_on: form.get("installed_on"),
    service_hours: Number(form.get("service_hours")),
  });
  return `${part.name} added to ${bike.name}.`;
});

onSubmit("service", "This wasn't saved.", async (form) => {
  await postJson(`/parts/${partBeingServiced.part_id}/services`, { serviced_on: form.get("serviced_on") });
  return `${partBeingServiced.part} marked serviced.`;
});

$("open-upload").onclick = () => open("upload");
$("open-part").onclick = () => open("part");
for (const button of document.querySelectorAll("[data-close]")) button.onclick = () => button.closest("dialog").close();
refresh();
