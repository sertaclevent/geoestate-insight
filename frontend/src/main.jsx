import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./styles.css";

class AppErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, info) {
    // Keep a console trace for debugging while showing a visible UI message.
    // eslint-disable-next-line no-console
    console.error("App render error:", error, info);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div
          style={{
            minHeight: "100vh",
            padding: "24px",
            fontFamily: "Segoe UI, sans-serif",
            background: "#f7f8fb",
            color: "#1d2330"
          }}
        >
          <h1>Frontend Error</h1>
          <p>
            Uygulama render asamasinda hata verdi. Mesaj:
            {" "}
            <strong>{this.state.error?.message || "Unknown error"}</strong>
          </p>
          <p>Tarayici console kaydini da kontrol et.</p>
        </div>
      );
    }

    return this.props.children;
  }
}

ReactDOM.createRoot(document.getElementById("root")).render(
  <AppErrorBoundary>
    <App />
  </AppErrorBoundary>
);
