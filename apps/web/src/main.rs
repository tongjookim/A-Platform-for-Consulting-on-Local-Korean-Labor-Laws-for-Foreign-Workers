mod api;
mod format;
mod handlers;
mod i18n;
mod models;
mod views;

use std::sync::Arc;

use axum::http::header;
use axum::response::{IntoResponse, Redirect};
use axum::routing::get;
use axum::Router;
use tracing_subscriber::EnvFilter;

use crate::api::ApiClient;
use crate::handlers::AppState;
use crate::i18n::I18n;

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    tracing_subscriber::fmt()
        .with_env_filter(
            EnvFilter::try_from_default_env().unwrap_or_else(|_| EnvFilter::new("info")),
        )
        .init();

    let api_base =
        std::env::var("API_BASE_URL").unwrap_or_else(|_| "http://127.0.0.1:8000".to_string());
    let port: u16 = std::env::var("WEB_PORT")
        .ok()
        .and_then(|value| value.parse().ok())
        .unwrap_or(3000);
    let host = std::env::var("WEB_BIND").unwrap_or_else(|_| "127.0.0.1".to_string());

    let state = AppState {
        api: ApiClient::new(api_base.clone()),
        i18n: Arc::new(I18n::load()),
    };

    let app = Router::new()
        .route("/", get(|| async { Redirect::temporary("/ko") }))
        .route("/favicon.ico", get(favicon))
        .route("/static/style.css", get(style_css))
        .route("/static/app.js", get(app_js))
        .route("/{locale}", get(handlers::home))
        .route("/{locale}/", get(handlers::home))
        .route("/{locale}/visa", get(handlers::visa_list))
        .route("/{locale}/visa/{code}", get(handlers::visa_detail))
        .route(
            "/{locale}/check",
            get(handlers::check_page).post(handlers::check_submit),
        )
        .route(
            "/{locale}/deadlines",
            get(handlers::deadlines_page).post(handlers::deadlines_submit),
        )
        .route(
            "/{locale}/consult",
            get(handlers::consult_page).post(handlers::consult_submit),
        )
        .fallback(handlers::fallback)
        .with_state(state);

    let address = format!("{host}:{port}");
    let listener = tokio::net::TcpListener::bind(&address).await?;
    tracing::info!("웹 서버 http://{address} (API: {api_base})");
    axum::serve(listener, app)
        .with_graceful_shutdown(shutdown_signal())
        .await?;

    Ok(())
}

async fn shutdown_signal() {
    let _ = tokio::signal::ctrl_c().await;
    tracing::info!("종료 신호를 받았습니다.");
}

async fn favicon() -> impl IntoResponse {
    ([(header::CACHE_CONTROL, "public, max-age=86400")], "")
}

async fn style_css() -> impl IntoResponse {
    (
        [(header::CONTENT_TYPE, "text/css; charset=utf-8")],
        include_str!("../static/style.css"),
    )
}

async fn app_js() -> impl IntoResponse {
    (
        [(header::CONTENT_TYPE, "application/javascript; charset=utf-8")],
        include_str!("../static/app.js"),
    )
}
