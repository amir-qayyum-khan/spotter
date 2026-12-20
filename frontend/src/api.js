// Dev goes through the Vite proxy. Production is served by Django on the
// same origin, so the browser calls Django paths directly.
export const API_BASE = import.meta.env.DEV ? "/api" : "";
