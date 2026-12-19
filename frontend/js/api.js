// Address of the backend. Change this when the backend is hosted elsewhere.
const API_BASE = "http://127.0.0.1:8000";

// Call the backend and return the parsed JSON.
// Throws an Error with a readable message if the request fails.
async function api(path, options = {}) {
  let response;
  try {
    response = await fetch(API_BASE + path, options);
  } catch (error) {
    throw new Error("Cannot reach the backend. Is uvicorn running?");
  }
  if (response.status === 204) return null; // success with no body
  let body = null;
  try {
    body = await response.json();
  } catch (error) {
    // the response had no JSON body
  }
  if (!response.ok) {
    const detail = body && body.detail;
    throw new Error(
      typeof detail === "string"
        ? detail
        : detail
        ? JSON.stringify(detail)
        : `Request failed (${response.status})`
    );
  }
  return body;
}

// Send a JSON body with POST / PATCH.
function sendJson(method, path, data) {
  return api(path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}

// Build a page element. Text is always added as plain text, never parsed
// as HTML, so notice text or model output cannot inject scripts into the page.
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key === "class") node.className = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (value !== null && value !== undefined && value !== false)
      node.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return node;
}


