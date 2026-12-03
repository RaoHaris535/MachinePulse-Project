window.MACHINEPULSE_CONFIG = {
  defaultApiUrl: ["localhost", "127.0.0.1"].includes(window.location.hostname)
    ? "http://localhost:8000"
    : "https://machinepulse-api.onrender.com"
};
