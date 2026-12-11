//! FastAPI 백엔드 클라이언트.

use std::time::Duration;

use percent_encoding::{utf8_percent_encode, NON_ALPHANUMERIC};
use serde::{de::DeserializeOwned, Deserialize, Serialize};

use crate::models::{
    ConsultationCreated, DeadlineAssessment, Industry, RuleCheckResult, SourceCatalog, VisaDetail,
    VisaSummary,
};

#[derive(Debug, Clone)]
pub struct ApiError {
    pub message: String,
    pub status: Option<u16>,
}

impl ApiError {
    pub fn network() -> Self {
        Self {
            message: "NETWORK_ERROR".to_string(),
            status: None,
        }
    }

    pub fn is_network(&self) -> bool {
        self.status.is_none()
    }

    pub fn is_not_found(&self) -> bool {
        self.status == Some(404)
    }
}

#[derive(Clone)]
pub struct ApiClient {
    base: String,
    http: reqwest::Client,
}

impl ApiClient {
    pub fn new(base: impl Into<String>) -> Self {
        let http = reqwest::Client::builder()
            .timeout(Duration::from_secs(10))
            .build()
            .expect("HTTP 클라이언트 생성 실패");
        Self {
            base: base.into().trim_end_matches('/').to_string(),
            http,
        }
    }

    async fn get<T: DeserializeOwned>(&self, path: &str) -> Result<T, ApiError> {
        let url = format!("{}/api/v1{}", self.base, path);
        let response = self
            .http
            .get(url)
            .send()
            .await
            .map_err(|_| ApiError::network())?;
        decode(response).await
    }

    async fn post<T: DeserializeOwned, B: Serialize>(
        &self,
        path: &str,
        body: &B,
    ) -> Result<T, ApiError> {
        let url = format!("{}/api/v1{}", self.base, path);
        let response = self
            .http
            .post(url)
            .json(body)
            .send()
            .await
            .map_err(|_| ApiError::network())?;
        decode(response).await
    }

    pub async fn list_visas(&self) -> Result<Vec<VisaSummary>, ApiError> {
        self.get("/rules/visas").await
    }

    pub async fn get_visa(&self, code: &str) -> Result<VisaDetail, ApiError> {
        let encoded = utf8_percent_encode(code, NON_ALPHANUMERIC).to_string();
        self.get(&format!("/rules/visas/{encoded}")).await
    }

    pub async fn list_industries(&self) -> Result<Vec<Industry>, ApiError> {
        self.get("/rules/catalog/industries").await
    }

    pub async fn list_sources(&self) -> Result<SourceCatalog, ApiError> {
        self.get("/meta/sources").await
    }

    pub async fn check_rule(
        &self,
        visa_code: &str,
        industry_code: &str,
        employment_type: &str,
        weekly_hours: Option<i64>,
    ) -> Result<RuleCheckResult, ApiError> {
        let body = RuleCheckRequest {
            visa_code,
            industry_code,
            employment_type,
            weekly_hours,
        };
        self.post("/rules/check", &body).await
    }

    pub async fn assess_deadlines(
        &self,
        visa_expiry_date: &str,
        employment_change_date: Option<&str>,
    ) -> Result<DeadlineAssessment, ApiError> {
        let body = DeadlineRequest {
            visa_expiry_date,
            employment_change_date,
        };
        self.post("/deadlines/assess", &body).await
    }

    pub async fn create_consultation(
        &self,
        locale: &str,
        category: &str,
        message: &str,
        contact: Option<&str>,
        visa_code: Option<&str>,
    ) -> Result<ConsultationCreated, ApiError> {
        let body = ConsultationRequest {
            locale,
            visa_code,
            category,
            message,
            contact,
            consent_given: true,
        };
        self.post("/consultations", &body).await
    }
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
struct RuleCheckRequest<'a> {
    visa_code: &'a str,
    industry_code: &'a str,
    employment_type: &'a str,
    weekly_hours: Option<i64>,
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
struct DeadlineRequest<'a> {
    visa_expiry_date: &'a str,
    employment_change_date: Option<&'a str>,
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
struct ConsultationRequest<'a> {
    locale: &'a str,
    visa_code: Option<&'a str>,
    category: &'a str,
    message: &'a str,
    contact: Option<&'a str>,
    consent_given: bool,
}

async fn decode<T: DeserializeOwned>(response: reqwest::Response) -> Result<T, ApiError> {
    let status = response.status();
    let text = response.text().await.map_err(|_| ApiError::network())?;

    if !status.is_success() {
        let message = extract_detail(&text).unwrap_or_else(|| format!("HTTP {}", status.as_u16()));
        return Err(ApiError {
            message,
            status: Some(status.as_u16()),
        });
    }

    serde_json::from_str(&text).map_err(|err| ApiError {
        message: format!("응답 형식이 올바르지 않습니다: {err}"),
        status: Some(status.as_u16()),
    })
}

#[derive(Deserialize)]
struct DetailBody {
    detail: Option<serde_json::Value>,
}

fn extract_detail(text: &str) -> Option<String> {
    let body: DetailBody = serde_json::from_str(text).ok()?;
    let detail = body.detail?;
    match detail {
        serde_json::Value::String(value) => Some(value),
        other => Some(other.to_string()),
    }
}
