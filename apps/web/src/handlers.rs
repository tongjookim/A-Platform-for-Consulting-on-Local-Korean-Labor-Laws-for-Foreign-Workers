//! HTTP 핸들러 (SSR). 폼은 서버에서 검증하고 같은 페이지를 다시 렌더링한다.

use std::collections::HashMap;
use std::sync::Arc;

use askama::Template;
use axum::extract::{Form, Path, Query, State};
use axum::http::{StatusCode, Uri};
use axum::response::{Html, IntoResponse, Response};
use serde::Deserialize;

use crate::api::{ApiClient, ApiError};
use crate::format;
use crate::i18n::{self, I18n};
use crate::models::VisaSummary;
use crate::views::{
    Base, CheckPage, CheckResultView, ConsultPage, DeadlineView, DeadlinesPage, ErrorPage, HomePage,
    ModuleCard, OptionItem, SourceView, VisaCard, VisaDetailPage, VisaDetailView, VisaListPage,
};

#[derive(Clone)]
pub struct AppState {
    pub api: ApiClient,
    pub i18n: Arc<I18n>,
}

const CONSULT_CATEGORIES: [&str; 6] = ["visa", "wage", "contract", "dismissal", "workplace", "other"];
const MODULE_KEYS: [(&str, &str); 4] = [
    ("home.m1Title", "home.m1Desc"),
    ("home.m2Title", "home.m2Desc"),
    ("home.m3Title", "home.m3Desc"),
    ("home.m4Title", "home.m4Desc"),
];

fn render<T: Template>(template: T) -> Response {
    match template.render() {
        Ok(html) => Html(html).into_response(),
        Err(err) => {
            tracing::error!("템플릿 렌더링 실패: {err}");
            (
                StatusCode::INTERNAL_SERVER_ERROR,
                "템플릿을 렌더링할 수 없습니다.",
            )
                .into_response()
        }
    }
}

fn with_status(mut response: Response, status: StatusCode) -> Response {
    *response.status_mut() = status;
    response
}

fn base_for(state: &AppState, raw_locale: &str, active: &'static str, path: &str) -> Base {
    let locale = i18n::resolve_locale(raw_locale);
    Base::new(state.i18n.language(locale), active, path)
}

fn api_message(base: &Base, error: &ApiError) -> String {
    if error.is_network() {
        base.t("common.apiError")
    } else {
        error.message.clone()
    }
}

fn error_page(base: Base, error: &ApiError) -> Response {
    let heading = base.t("common.errorTitle");
    let message = api_message(&base, error);
    let hint = if error.is_network() {
        error.message.clone()
    } else {
        String::new()
    };
    render(ErrorPage {
        base,
        heading,
        message,
        hint,
    })
}

fn not_found_page(base: Base, hint: String) -> Response {
    let heading = base.t("common.notFound");
    let message = base.t("common.notFound");
    with_status(
        render(ErrorPage {
            base,
            heading,
            message,
            hint,
        }),
        StatusCode::NOT_FOUND,
    )
}

pub async fn home(State(state): State<AppState>, Path(locale): Path<String>) -> Response {
    let base = base_for(&state, &locale, "home", "");
    let modules = MODULE_KEYS
        .iter()
        .enumerate()
        .map(|(index, (title, description))| ModuleCard {
            index: index + 1,
            title: base.t(title),
            description: base.t(description),
        })
        .collect();
    render(HomePage { base, modules })
}

pub async fn visa_list(State(state): State<AppState>, Path(locale): Path<String>) -> Response {
    let base = base_for(&state, &locale, "visa", "/visa");
    match state.api.list_visas().await {
        Ok(visas) => {
            let cards = visas.iter().map(|visa| VisaCard::new(&base, visa)).collect();
            render(VisaListPage { base, cards })
        }
        Err(error) => error_page(base, &error),
    }
}

pub async fn visa_detail(
    State(state): State<AppState>,
    Path((locale, code)): Path<(String, String)>,
) -> Response {
    let base = base_for(&state, &locale, "visa", &format!("/visa/{code}"));
    match state.api.get_visa(&code).await {
        Ok(visa) => {
            let view = VisaDetailView::new(&base, &visa);
            render(VisaDetailPage { base, visa: view })
        }
        Err(error) if error.is_not_found() => {
            not_found_page(base, format!("visa/:code = {code}"))
        }
        Err(error) => error_page(base, &error),
    }
}

fn visa_options(base: &Base, visas: &[VisaSummary]) -> Vec<OptionItem> {
    visas
        .iter()
        .map(|visa| OptionItem::from_visa(base, visa))
        .collect()
}

pub async fn check_page(
    State(state): State<AppState>,
    Path(locale): Path<String>,
    Query(query): Query<HashMap<String, String>>,
) -> Response {
    let base = base_for(&state, &locale, "check", "/check");
    let (visas_result, industries_result) =
        tokio::join!(state.api.list_visas(), state.api.list_industries());

    let mut api_errors = Vec::new();
    let visas = match visas_result {
        Ok(visas) => visas,
        Err(error) => {
            api_errors.push(api_message(&base, &error));
            Vec::new()
        }
    };
    let industries = match industries_result {
        Ok(industries) => industries,
        Err(error) => {
            api_errors.push(api_message(&base, &error));
            Vec::new()
        }
    };

    let mut visa_options = visa_options(&base, &visas);
    let mut industry_options: Vec<OptionItem> = industries
        .iter()
        .map(|industry| OptionItem::from_industry(&base, industry))
        .collect();

    let selected_visa = query
        .get("visa")
        .filter(|code| visa_options.iter().any(|item| &item.code == *code))
        .cloned()
        .or_else(|| visa_options.first().map(|item| item.code.clone()))
        .unwrap_or_default();

    let selected_industry = industry_options
        .first()
        .map(|item| item.code.clone())
        .unwrap_or_default();

    for item in &mut visa_options {
        item.mark(&selected_visa);
    }
    for item in &mut industry_options {
        item.mark(&selected_industry);
    }

    render(CheckPage {
        base,
        visas: visa_options,
        industries: industry_options,
        is_full_time: true,
        is_part_time: false,
        weekly_hours: "20".to_string(),
        results: Vec::new(),
        errors: Vec::new(),
        api_errors,
        has_data: !visas.is_empty() && !industries.is_empty(),
    })
}

#[derive(Debug, Deserialize)]
pub struct CheckForm {
    #[serde(default)]
    pub visa_code: String,
    #[serde(default)]
    pub industry_code: String,
    #[serde(default = "default_employment")]
    pub employment_type: String,
    #[serde(default)]
    pub weekly_hours: String,
}

fn default_employment() -> String {
    "full_time".to_string()
}

pub async fn check_submit(
    State(state): State<AppState>,
    Path(locale): Path<String>,
    Form(form): Form<CheckForm>,
) -> Response {
    let base = base_for(&state, &locale, "check", "/check");
    let (visas_result, industries_result) =
        tokio::join!(state.api.list_visas(), state.api.list_industries());

    let mut api_errors = Vec::new();
    let visas = match visas_result {
        Ok(visas) => visas,
        Err(error) => {
            api_errors.push(api_message(&base, &error));
            Vec::new()
        }
    };
    let industries = match industries_result {
        Ok(industries) => industries,
        Err(error) => {
            api_errors.push(api_message(&base, &error));
            Vec::new()
        }
    };

    let mut visa_options = visa_options(&base, &visas);
    let mut industry_options: Vec<OptionItem> = industries
        .iter()
        .map(|industry| OptionItem::from_industry(&base, industry))
        .collect();
    let has_data = !visa_options.is_empty() && !industry_options.is_empty();

    let mut errors = Vec::new();
    let mut results = Vec::new();

    let employment_type = if form.employment_type == "part_time" {
        "part_time"
    } else {
        "full_time"
    };

    let weekly_hours = if employment_type == "part_time" {
        match form.weekly_hours.trim().parse::<i64>() {
            Ok(hours) if (1..=80).contains(&hours) => Some(hours),
            _ => {
                errors.push(base.t("common.formError"));
                None
            }
        }
    } else {
        None
    };

    if form.visa_code.trim().is_empty() || form.industry_code.trim().is_empty() {
        errors.push(base.t("common.formError"));
    }

    if errors.is_empty() && has_data {
        match state
            .api
            .check_rule(
                form.visa_code.trim(),
                form.industry_code.trim(),
                employment_type,
                weekly_hours,
            )
            .await
        {
            Ok(result) => results.push(CheckResultView::new(&base, &result)),
            Err(error) => errors.push(api_message(&base, &error)),
        }
    }

    let selected_visa = if visa_options.iter().any(|item| item.code == form.visa_code) {
        form.visa_code.clone()
    } else {
        visa_options
            .first()
            .map(|item| item.code.clone())
            .unwrap_or_default()
    };
    let selected_industry = if industry_options
        .iter()
        .any(|item| item.code == form.industry_code)
    {
        form.industry_code.clone()
    } else {
        industry_options
            .first()
            .map(|item| item.code.clone())
            .unwrap_or_default()
    };

    for item in &mut visa_options {
        item.mark(&selected_visa);
    }
    for item in &mut industry_options {
        item.mark(&selected_industry);
    }

    render(CheckPage {
        base,
        visas: visa_options,
        industries: industry_options,
        is_full_time: employment_type == "full_time",
        is_part_time: employment_type == "part_time",
        weekly_hours: form.weekly_hours,
        results,
        errors,
        api_errors,
        has_data,
    })
}

pub async fn deadlines_page(State(state): State<AppState>, Path(locale): Path<String>) -> Response {
    let base = base_for(&state, &locale, "deadlines", "/deadlines");
    render(DeadlinesPage {
        base,
        expiry: format::plus_months_iso(6),
        change_date: String::new(),
        results: Vec::new(),
        errors: Vec::new(),
    })
}

#[derive(Debug, Deserialize)]
pub struct DeadlineForm {
    #[serde(default)]
    pub expiry: String,
    #[serde(default)]
    pub change_date: String,
}

pub async fn deadlines_submit(
    State(state): State<AppState>,
    Path(locale): Path<String>,
    Form(form): Form<DeadlineForm>,
) -> Response {
    let base = base_for(&state, &locale, "deadlines", "/deadlines");
    let mut errors = Vec::new();
    let mut results = Vec::new();

    let expiry = form.expiry.trim();
    let change_date = form.change_date.trim();

    let expiry_valid = format::parse_date(expiry).is_some();
    let change_valid = change_date.is_empty()
        || format::parse_date(change_date).map(|date| date <= chrono::Local::now().date_naive())
            == Some(true);

    if !expiry_valid || !change_valid {
        errors.push(base.t("deadlines.invalid"));
    }

    if errors.is_empty() {
        let change = if change_date.is_empty() {
            None
        } else {
            Some(change_date)
        };
        match state.api.assess_deadlines(expiry, change).await {
            Ok(assessment) => results.push(DeadlineView::new(&base, &assessment)),
            Err(error) => errors.push(api_message(&base, &error)),
        }
    }

    render(DeadlinesPage {
        base,
        expiry: form.expiry,
        change_date: form.change_date,
        results,
        errors,
    })
}

pub async fn consult_page(State(state): State<AppState>, Path(locale): Path<String>) -> Response {
    let base = base_for(&state, &locale, "consult", "/consult");
    let (sources_result, visas_result) =
        tokio::join!(state.api.list_sources(), state.api.list_visas());
    render_consult(base, sources_result, visas_result.ok(), ConsultState::default())
}

#[derive(Default)]
struct ConsultState {
    category: String,
    visa: String,
    message: String,
    contact: String,
    consent: bool,
    created_ids: Vec<String>,
    errors: Vec<String>,
}

fn render_consult(
    base: Base,
    sources_result: Result<crate::models::SourceCatalog, ApiError>,
    visas: Option<Vec<VisaSummary>>,
    state: ConsultState,
) -> Response {
    let source_error = match &sources_result {
        Ok(_) => String::new(),
        Err(error) => api_message(&base, error),
    };
    let sources = sources_result
        .ok()
        .map(|catalog| {
            catalog
                .items
                .iter()
                .map(|item| SourceView::new(&base, item))
                .collect()
        })
        .unwrap_or_default();
    let visas = visas.unwrap_or_default();
    let mut visa_options = visa_options(&base, &visas);

    let mut categories: Vec<OptionItem> = CONSULT_CATEGORIES
        .iter()
        .map(|key| OptionItem {
            code: (*key).to_string(),
            label: base.t(&format!("consult.categories.{key}")),
            selected: false,
        })
        .collect();

    let selected_category = if categories
        .iter()
        .any(|item| item.code == state.category)
    {
        state.category.clone()
    } else {
        "wage".to_string()
    };

    for item in &mut categories {
        item.mark(&selected_category);
    }
    for item in &mut visa_options {
        item.mark(&state.visa);
    }

    render(ConsultPage {
        base,
        visas: visa_options,
        categories,
        message: state.message,
        contact: state.contact,
        consent: state.consent,
        created_ids: state.created_ids,
        errors: state.errors,
        sources,
        source_error,
    })
}

#[derive(Debug, Deserialize)]
pub struct ConsultForm {
    #[serde(default)]
    pub category: String,
    #[serde(default)]
    pub visa_code: String,
    #[serde(default)]
    pub message: String,
    #[serde(default)]
    pub contact: String,
    #[serde(default)]
    pub consent: Option<String>,
}

pub async fn consult_submit(
    State(state): State<AppState>,
    Path(locale): Path<String>,
    Form(form): Form<ConsultForm>,
) -> Response {
    let base = base_for(&state, &locale, "consult", "/consult");

    let mut errors = Vec::new();
    let mut created_ids = Vec::new();

    let category = if CONSULT_CATEGORIES.contains(&form.category.as_str()) {
        form.category.clone()
    } else {
        "other".to_string()
    };
    let message = form.message.trim().to_string();
    let contact = form.contact.trim().to_string();
    let consent = form.consent.as_deref() == Some("on") || form.consent.as_deref() == Some("true");

    let message_len = message.chars().count();
    if message_len < 10 || message_len > 2000 {
        errors.push(base.t("common.formError"));
    }
    if contact.chars().count() > 100 {
        errors.push(base.t("common.formError"));
    }
    if !consent {
        errors.push(base.t("common.formError"));
    }

    if errors.is_empty() {
        let visa_code = if form.visa_code.trim().is_empty() {
            None
        } else {
            Some(form.visa_code.trim())
        };
        let contact_value = if contact.is_empty() {
            None
        } else {
            Some(contact.as_str())
        };
        match state
            .api
            .create_consultation(&base.lang.code, &category, &message, contact_value, visa_code)
            .await
        {
            Ok(created) => {
                created_ids.push(created.id);
            }
            Err(error) => errors.push(api_message(&base, &error)),
        }
    }

    let (sources_result, visas_result) =
        tokio::join!(state.api.list_sources(), state.api.list_visas());
    let succeeded = !created_ids.is_empty();

    render_consult(
        base,
        sources_result,
        visas_result.ok(),
        ConsultState {
            category,
            visa: form.visa_code,
            message: if succeeded {
                String::new()
            } else {
                form.message
            },
            contact: if succeeded {
                String::new()
            } else {
                form.contact
            },
            consent: false,
            created_ids,
            errors,
        },
    )
}

pub async fn fallback(State(state): State<AppState>, uri: Uri) -> Response {
    let base = Base::new(state.i18n.language("ko"), "", "");
    let heading = base.t("common.notFound");
    let message = base.t("common.notFound");
    let hint = uri.path().to_string();
    with_status(
        render(ErrorPage {
            base,
            heading,
            message,
            hint,
        }),
        StatusCode::NOT_FOUND,
    )
}
