//! FastAPI 응답 모델 (camelCase JSON).
//!
//! 백엔드 계약 전체를 그대로 옮겨 두므로, 화면에서 쓰지 않는 필드도 일부 있다.

#![allow(dead_code)]

use std::collections::HashMap;

use serde::Deserialize;

pub type Localized = HashMap<String, String>;

#[derive(Debug, Clone, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct IndustryCounts {
    pub allowed: i64,
    pub conditional: i64,
    pub restricted: i64,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct VisaSummary {
    pub code: String,
    pub category: String,
    pub names: Localized,
    pub summary: Localized,
    pub part_time_allowed: bool,
    pub part_time_requires_permit: bool,
    pub max_weekly_hours: Option<i64>,
    pub counts: IndustryCounts,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct Industry {
    pub code: String,
    pub names: Localized,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct IndustryRule {
    pub industry_code: String,
    pub industry_names: Localized,
    pub status: String,
    pub note: Option<Localized>,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SourceRef {
    pub title: String,
    pub url: String,
    pub checked_at: Option<String>,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct DataVersion {
    pub pack_version: String,
    pub effective_from: String,
    pub last_verified_at: String,
    pub review_due_at: Option<String>,
    pub disclaimer: Localized,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct VisaDetail {
    pub code: String,
    pub category: String,
    pub names: Localized,
    pub summary: Localized,
    pub part_time_allowed: bool,
    pub part_time_requires_permit: bool,
    pub max_weekly_hours: Option<i64>,
    #[allow(dead_code)]
    pub counts: IndustryCounts,
    pub industry_rules: Vec<IndustryRule>,
    pub conditions: Vec<Localized>,
    pub sources: Vec<SourceRef>,
    pub data_version: DataVersion,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct RuleCheckResult {
    pub decision: String,
    pub visa: VisaSummary,
    pub industry: Industry,
    pub employment_type: String,
    pub weekly_hours: Option<i64>,
    pub reasons: Vec<Localized>,
    pub required_actions: Vec<Localized>,
    pub data_version: DataVersion,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ReportAssessment {
    pub change_date: String,
    pub deadline: String,
    pub days_left: i64,
    pub status: String,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct Checkpoint {
    pub code: String,
    pub date: String,
    pub status: String,
    pub message: Localized,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct DeadlinePolicy {
    pub pack_version: String,
    pub extension_window_months_before: i64,
    pub closing_soon_days: i64,
    pub urgent_days: i64,
    pub employment_change_report_days: i64,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct DeadlineAssessment {
    pub today: String,
    pub expiry: String,
    pub days_remaining: i64,
    pub apply_from: String,
    pub apply_by: String,
    pub extension_status: String,
    pub days_until_apply_from: i64,
    pub report: Option<ReportAssessment>,
    pub checkpoints: Vec<Checkpoint>,
    pub policy: DeadlinePolicy,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SourceItem {
    pub id: String,
    #[allow(dead_code)]
    pub category: String,
    pub name: Localized,
    pub url: String,
    pub phone: Option<String>,
    pub description: Localized,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SourceCatalog {
    #[allow(dead_code)]
    pub schema_version: i64,
    #[allow(dead_code)]
    pub updated_at: String,
    pub items: Vec<SourceItem>,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ConsultationCreated {
    pub id: String,
    #[allow(dead_code)]
    pub status: String,
    #[allow(dead_code)]
    pub locale: String,
    #[allow(dead_code)]
    pub category: String,
    #[allow(dead_code)]
    pub created_at: String,
}
