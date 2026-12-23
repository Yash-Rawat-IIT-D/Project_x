const map = document.querySelector("#map")
const status = document.querySelector("#status")
const layers = document.querySelector("#layers")
const groups = new Map(
  [...map.querySelectorAll("g[data-mode]")].map(group => [group.dataset.mode, group])
)
groups.set("nodes", map.querySelector("#nodes"))

function svgElement(name, attributes) {
  const element = document.createElementNS("http://www.w3.org/2000/svg", name)
  for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, value)
  return element
}

async function request(path) {
  const response = await fetch(path)
  if (!response.ok) throw new Error(`Could not load ${path} (HTTP ${response.status}).`)
  return response
}

function enableMapNavigation([left, top, fullWidth, fullHeight]) {
  const zoomIn = document.querySelector("#zoom-in")
  const zoomOut = document.querySelector("#zoom-out")
  const zoomLevel = document.querySelector("#zoom-level")
  const reset = document.querySelector("#reset-view")
  const minZoom = 0.35
  const maxZoom = 12
  const pointers = new Map()
  let zoom = 1
  let x = left
  let y = top

  function applyView() {
    const width = fullWidth / zoom
    const height = fullHeight / zoom
    map.setAttribute("viewBox", [x, y, width, height].join(" "))
    zoomLevel.textContent = `${Math.round(zoom * 100)}%`
    zoomOut.disabled = zoom === minZoom
    zoomIn.disabled = zoom === maxZoom
  }

  function zoomBetween(factor, from, to = from) {
    const inverse = map.getScreenCTM().inverse()
    const anchor = from.matrixTransform(inverse)
    const target = to.matrixTransform(inverse)
    const nextZoom = Math.max(minZoom, Math.min(maxZoom, zoom * factor))
    x = anchor.x - (target.x - x) * zoom / nextZoom
    y = anchor.y - (target.y - y) * zoom / nextZoom
    zoom = nextZoom
    applyView()
  }

  function zoomAroundCenter(factor) {
    const bounds = map.getBoundingClientRect()
    zoomBetween(factor, new DOMPoint(bounds.left + bounds.width / 2, bounds.top + bounds.height / 2))
  }

  function resetView() {
    zoom = 1
    x = left
    y = top
    applyView()
  }

  function gesture() {
    const [first, second] = pointers.values()
    if (!second) return { center: first, distance: 1 }
    return {
      center: new DOMPoint((first.x + second.x) / 2, (first.y + second.y) / 2),
      distance: Math.max(1, Math.hypot(first.x - second.x, first.y - second.y))
    }
  }

  map.addEventListener("pointerdown", event => {
    if (event.button !== 0 || pointers.size >= 2) return
    pointers.set(event.pointerId, new DOMPoint(event.clientX, event.clientY))
    map.setPointerCapture(event.pointerId)
    map.setAttribute("data-dragging", "")
  })
  map.addEventListener("pointermove", event => {
    if (!pointers.has(event.pointerId)) return
    const previous = gesture()
    pointers.set(event.pointerId, new DOMPoint(event.clientX, event.clientY))
    const current = gesture()
    zoomBetween(current.distance / previous.distance, previous.center, current.center)
  })
  for (const type of ["pointerup", "pointercancel", "lostpointercapture"]) {
    map.addEventListener(type, event => {
      pointers.delete(event.pointerId)
      if (!pointers.size) map.removeAttribute("data-dragging")
    })
  }
  map.addEventListener("wheel", event => {
    if (event.deltaY === 0) return
    event.preventDefault()
    const units = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? map.clientHeight : 1
    const exponent = Math.max(-1, Math.min(1, -event.deltaY * units * 0.002))
    zoomBetween(Math.exp(exponent), new DOMPoint(event.clientX, event.clientY))
  }, { passive: false })
  map.addEventListener("keydown", event => {
    const panStep = fullWidth / zoom * 0.08
    switch (event.key) {
      case "+": case "=": zoomAroundCenter(1.25); break
      case "-": zoomAroundCenter(0.8); break
      case "0": case "Home": resetView(); break
      case "ArrowLeft": x -= panStep; break
      case "ArrowRight": x += panStep; break
      case "ArrowUp": y -= panStep; break
      case "ArrowDown": y += panStep; break
      default: return
    }
    event.preventDefault()
    applyView()
  })
  zoomIn.addEventListener("click", () => zoomAroundCenter(1.25))
  zoomOut.addEventListener("click", () => zoomAroundCenter(0.8))
  reset.addEventListener("click", resetView)
  applyView()
  document.querySelector("#viewer-tools").hidden = false
}

function enableStationHover(stations) {
  let active = null
  const highlighted = new Set()

  function highlight(station) {
    if (station === active) return
    active = station
    for (const element of highlighted) element.classList.remove("is-connected")
    highlighted.clear()

    if (station) {
      highlighted.add(station.sign)
      for (const { path, neighbor } of station.links) {
        if (path.parentElement.hasAttribute("data-hidden")) continue
        highlighted.add(path)
        highlighted.add(neighbor.sign)
      }
      for (const element of highlighted) element.classList.add("is-connected")
    }
    map.classList.toggle("is-hovering", Boolean(station))
  }

  function clear() {
    highlight(null)
  }

  map.addEventListener("pointerover", event => {
    if (event.pointerType === "touch" || event.buttons || map.hasAttribute("data-dragging")) return
    const sign = event.target.closest("[data-station]")
    highlight(sign ? stations.get(Number(sign.dataset.station)) : null)
  })
  map.addEventListener("pointerleave", clear)
  map.addEventListener("pointerdown", clear)
  map.addEventListener("pointercancel", clear)
  layers.addEventListener("change", clear)
  window.addEventListener("blur", clear)
}

function stationSign({ id, x, y, r }, modes) {
  const sign = svgElement("g", { id: `station-${id}`, transform: `translate(${x} ${y})` })
  sign.dataset.station = id
  const base = svgElement("use", { href: "#station-base", transform: `scale(${r})` })
  const upper = svgElement("path", { d: `M ${-r} 0 A ${r} ${r} 0 0 1 ${r} 0 Z` })
  const lower = svgElement("path", { d: `M ${-r} 0 A ${r} ${r} 0 0 0 ${r} 0 Z` })
  if (modes.has("bus")) upper.classList.add("bus-stop")
  if (modes.has("underground")) lower.classList.add("underground-stop")
  const width = 2.2 * r
  const height = 1.12 * r
  const panel = svgElement("rect", {
    x: -width / 2, y: -height / 2, width, height, rx: 0.08 * r
  })
  const number = svgElement("text", { "font-size": 0.95 * r, dy: "0.35em" })
  number.textContent = id
  const plate = svgElement("g", { transform: "scale(0.9)" })
  const shadow = panel.cloneNode()
  shadow.setAttribute("class", "plate-shadow")
  shadow.setAttribute("transform", `translate(${0.035 * r} ${0.11 * r})`)
  plate.append(shadow, panel, number)
  sign.append(base, upper, lower, svgElement("circle", { r }), plate)
  return sign
}

async function loadMap() {
  const [data, svgText] = await Promise.all([
    request("data/map.json").then(response => response.json()),
    request("public/assets/art/map-paths.svg").then(response => response.text())
  ])
  const geometry = new DOMParser().parseFromString(svgText, "image/svg+xml")
  const paths = new Map([...geometry.querySelectorAll("path")].map(path => [
    path.id, path.getAttribute("d")
  ]))
  const sourceViewBox = geometry.documentElement.getAttribute("viewBox")
  if (!sourceViewBox ||
      sourceViewBox.split(/\s+/).map(Number).join(" ") !== data.viewBox.join(" ") ||
      paths.size !== data.edges.length) {
    throw new Error("Map data and curves are out of sync. Regenerate both with scripts/export_map.py.")
  }

  const fragments = new Map([...groups.keys()].map(key => [key, document.createDocumentFragment()]))
  const stations = new Map(data.nodes.map(node => [node.id, { modes: new Set(), links: [] }]))
  for (const edge of data.edges) {
    const id = `${edge.mode}-${edge.from}-${edge.to}`
    const d = paths.get(id)
    if (!d) throw new Error(`Missing curve for ${id}. Regenerate the map.`)
    const path = svgElement("path", { id, d })
    fragments.get(edge.mode).append(path)
    // Each undirected connection has one curve shared by both endpoints.
    const from = stations.get(edge.from)
    const to = stations.get(edge.to)
    from.modes.add(edge.mode)
    to.modes.add(edge.mode)
    from.links.push({ path, neighbor: to })
    to.links.push({ path, neighbor: from })
  }
  for (const node of data.nodes) {
    const station = stations.get(node.id)
    station.sign = stationSign(node, station.modes)
    fragments.get("nodes").append(station.sign)
  }

  map.setAttribute("viewBox", data.viewBox.join(" "))
  for (const [key, group] of groups) group.replaceChildren(fragments.get(key))
  layers.addEventListener("change", event => {
    const input = event.target
    groups.get(input.value).toggleAttribute("data-hidden", !input.checked)
  })
  for (const input of layers.querySelectorAll("input")) {
    groups.get(input.value).toggleAttribute("data-hidden", !input.checked)
  }
  map.removeAttribute("hidden")
  enableMapNavigation(data.viewBox)
  enableStationHover(stations)
  layers.disabled = false
  status.textContent = `${data.nodes.length} nodes · ${data.edges.length} connections`
}

if (location.protocol === "file:") {
  status.textContent = "From the project root, run python -m http.server --bind 127.0.0.1 0 and open the local URL it prints."
} else {
  loadMap().catch(error => { status.textContent = error.message })
}
