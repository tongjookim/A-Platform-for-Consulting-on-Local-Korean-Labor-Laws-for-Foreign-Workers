//! 화면 표시용 뷰 모델. 템플릿은 이 구조체들만 참조한다.

use askama::Template;

use crate::format;
use crate::i18n::{Language, LOCALES};
use crate::models::{
    DeadlineAssessment, Industry, Localized, RuleCheckResult, SourceItem, VisaDetail, VisaSummary,
};

pub struct LangLink {
    pub label: &'static str,
    pub href: String,
    pub active: bool,
}

pub struct Base {
    pub lang: Language,
    pub active: &'static str,
    pub languages: Vec<LangLink>,
}

impl Base {
    pub fn new(lang: Language, active: &'static str, switch_base: &str) -> Self {
        let languages = LOCALES
            .iter()
            .map(|(code, label)| LangLink {
                label,
                href: format!("/{code}{switch_base}"),
                active: *code == lang.code,
            })
            .collect();

        Self {
            lang,
            active,
            languages,
        }
    }

    pub fn t(&self, key: &str) -> String {
        self.lang.t(key)
    }

    pub fn tf(&self, key: &str, vars: &[(&str, &str)]) -> String {
        self.lang.tf(key, vars)
    }

    pub fn pick(&self, map: &Localized) -> String {
        map.get(self.lang.code)
            .or_else(|| map.get("en"))
            .or_else(|| map.get("ko"))
            .or_else(|| map.values().next())
            .cloned()
            .unwrap_or_default()
    }

    pub fn format_date(&self, iso: &str) -> String {
        format::format_date(iso, self.lang.code)
    }

    pub fn href(&self, path: &str) -> String {
        format!("/{}{}", self.lang.code, path)
    }
}

pub struct ModuleCard {
    pub index: usize,
    pub title: String,
    pub description: String,
}

#[derive(Template)]
#[template(path = "home.html")]
pub struct HomePage {
    pub base: Base,
    pub modules: Vec<ModuleCard>,
}

pub struct VisaCard {
    pub code: String,
    pub category: String,
    pub name: String,
    pub summary: String,
    pub part_time: String,
    pub counts: String,
    pub href: String,
}

impl VisaCard {
    pub fn new(base: &Base, visa: &VisaSummary) -> Self {
        let allowed = visa.counts.allowed.to_string();
        let conditional = visa.counts.conditional.to_string();
        let restricted = visa.counts.restricted.to_string();
        let counts = base.tf(
            "visa.counts",
            &[
                ("allowed", allowed.as_str()),
                ("conditional", conditional.as_str()),
                ("restricted", restricted.as_str()),
            ],
        );

        Self {
            code: visa.code.clone(),
            category: visa.category.clone(),
            name: base.pick(&visa.names),
            summary: base.pick(&visa.summary),
            part_time: if visa.part_time_allowed {
                base.t("visa.partTimeAllowed")
            } else {
                base.t("visa.partTimeNotAllowed")
            },
            counts,
            href: base.href(&format!("/visa/{}", visa.code)),
        }
    }
}

#[derive(Template)]
#[template(path = "visa_list.html")]
pub struct VisaListPage {
    pub base: Base,
    pub cards: Vec<VisaCard>,
}

pub struct IndustryRow {
    pub code: String,
    pub name: String,
    pub status_class: &'static str,
    pub status_label: String,
    pub note: String,
}

pub struct SourceView {
    pub name: String,
    pub description: String,
    pub url: String,
    pub phone: String,
}

impl SourceView {
    pub fn new(base: &Base, source: &SourceItem) -> Self {
        Self {
            name: base.pick(&source.name),
            description: base.pick(&source.description),
            url: source.url.clone(),
            phone: source.phone.clone().unwrap_or_default(),
        }
    }
}

pub struct SourceRefView {
    pub title: String,
    pub url: String,
    pub checked: String,
}

pub struct VisaDetailView {
    pub code: String,
    pub category: String,
    pub name: String,
    pub summary: String,
    pub part_time: String,
    pub permit_note: String,
    pub max_hours: String,
    pub pack_version: String,
    pub last_verified: String,
    pub conditions: Vec<String>,
    pub rows: Vec<IndustryRow>,
    pub sources: Vec<SourceRefView>,
    pub disclaimer: String,
    pub check_href: String,
}

impl VisaDetailView {
    pub fn new(base: &Base, visa: &VisaDetail) -> Self {
        let rows = visa
            .industry_rules
            .iter()
            .map(|rule| IndustryRow {
                code: rule.industry_code.clone(),
                name: base.pick(&rule.industry_names),
                status_class: badge_class(&rule.status),
                status_label: base.t(&format!("visa.{}", rule.status)),
                note: rule
                    .note
                    .as_ref()
                    .map(|note| base.pick(note))
                    .unwrap_or_else(|| "—".to_string()),
            })
            .collect();

        let conditions = visa
            .conditions
            .iter()
            .map(|condition| base.pick(condition))
            .collect();

        let sources = visa
            .sources
            .iter()
            .map(|source| SourceRefView {
                title: source.title.clone(),
                url: source.url.clone(),
                checked: source
                    .checked_at
                    .as_deref()
                    .map(|date| base.format_date(date))
                    .unwrap_or_default(),
            })
            .collect();

        Self {
            code: visa.code.clone(),
            category: visa.category.clone(),
            name: base.pick(&visa.names),
            summary: base.pick(&visa.summary),
            part_time: if visa.part_time_allowed {
                base.t("visa.partTimeAllowed")
            } else {
                base.t("visa.partTimeNotAllowed")
            },
            permit_note: if visa.part_time_allowed && visa.part_time_requires_permit {
                base.t("visa.partTimePermit")
            } else {
                String::new()
            },
            max_hours: visa
                .max_weekly_hours
                .map(|hours| format!("{hours}h"))
                .unwrap_or_else(|| "—".to_string()),
            pack_version: visa.data_version.pack_version.clone(),
            last_verified: base.format_date(&visa.data_version.last_verified_at),
            conditions,
            rows,
            sources,
            disclaimer: base.pick(&visa.data_version.disclaimer),
            check_href: base.href(&format!("/check?visa={}", visa.code)),
        }
    }
}

#[derive(Template)]
#[template(path = "visa_detail.html")]
pub struct VisaDetailPage {
    pub base: Base,
    pub visa: VisaDetailView,
}

pub struct OptionItem {
    pub code: String,
    pub label: String,
    pub selected: bool,
}

impl OptionItem {
    pub fn from_visa(base: &Base, visa: &VisaSummary) -> Self {
        Self {
            code: visa.code.clone(),
            label: format!("{} · {}", visa.code, base.pick(&visa.names)),
            selected: false,
        }
    }

    pub fn from_industry(base: &Base, industry: &Industry) -> Self {
        Self {
            code: industry.code.clone(),
            label: base.pick(&industry.names),
            selected: false,
        }
    }

    pub fn mark(&mut self, code: &str) {
        self.selected = self.code == code;
    }
}

pub struct CheckResultView {
    pub decision_class: &'static str,
    pub decision_label: String,
    pub visa_code: String,
    pub industry_name: String,
    pub reasons: Vec<String>,
    pub actions: Vec<String>,
    pub pack_version: String,
    pub last_verified: String,
    pub disclaimer: String,
}

impl CheckResultView {
    pub fn new(base: &Base, result: &RuleCheckResult) -> Self {
        Self {
            decision_class: badge_class(&result.decision),
            decision_label: base.t(&format!("check.decision.{}", result.decision)),
            visa_code: result.visa.code.clone(),
            industry_name: base.pick(&result.industry.names),
            reasons: result
                .reasons
                .iter()
                .map(|reason| base.pick(reason))
                .collect(),
            actions: result
                .required_actions
                .iter()
                .map(|action| base.pick(action))
                .collect(),
            pack_version: result.data_version.pack_version.clone(),
            last_verified: base.format_date(&result.data_version.last_verified_at),
            disclaimer: base.pick(&result.data_version.disclaimer),
        }
    }
}

#[derive(Template)]
#[template(path = "check.html")]
pub struct CheckPage {
    pub base: Base,
    pub visas: Vec<OptionItem>,
    pub industries: Vec<OptionItem>,
    pub is_full_time: bool,
    pub is_part_time: bool,
    pub weekly_hours: String,
    pub results: Vec<CheckResultView>,
    pub errors: Vec<String>,
    pub api_errors: Vec<String>,
    pub has_data: bool,
}

pub struct ReportView {
    pub deadline: String,
    pub days_left: i64,
    pub status_label: String,
    pub status_class: &'static str,
}

pub struct CheckpointView {
    pub date: String,
    pub message: String,
    pub class: String,
}

pub struct DeadlineView {
    pub today: String,
    pub days_remaining: i64,
    pub apply_from: String,
    pub apply_by: String,
    pub status_label: String,
    pub status_class: &'static str,
    pub reports: Vec<ReportView>,
    pub checkpoints: Vec<CheckpointView>,
    pub disclaimer: String,
}

impl DeadlineView {
    pub fn new(base: &Base, assessment: &DeadlineAssessment) -> Self {
        let reports = assessment
            .report
            .as_ref()
            .map(|report| ReportView {
                deadline: base.format_date(&report.deadline),
                days_left: report.days_left,
                status_label: base.t(&format!("deadlines.reportStatus.{}", report.status)),
                status_class: report_class(&report.status),
            })
            .into_iter()
            .collect();

        let checkpoints = assessment
            .checkpoints
            .iter()
            .map(|checkpoint| CheckpointView {
                date: base.format_date(&checkpoint.date),
                message: base.pick(&checkpoint.message),
                class: format!("cp-{}", checkpoint.status),
            })
            .collect();

        Self {
            today: base.format_date(&assessment.today),
            days_remaining: assessment.days_remaining,
            apply_from: base.format_date(&assessment.apply_from),
            apply_by: base.format_date(&assessment.apply_by),
            status_label: base.t(&format!(
                "deadlines.status.{}",
                camel_case(&assessment.extension_status)
            )),
            status_class: extension_class(&assessment.extension_status),
            reports,
            checkpoints,
            disclaimer: base.t("common.disclaimer"),
        }
    }
}

#[derive(Template)]
#[template(path = "deadlines.html")]
pub struct DeadlinesPage {
    pub base: Base,
    pub expiry: String,
    pub change_date: String,
    pub results: Vec<DeadlineView>,
    pub errors: Vec<String>,
}

#[derive(Template)]
#[template(path = "consult.html")]
pub struct ConsultPage {
    pub base: Base,
    pub visas: Vec<OptionItem>,
    pub categories: Vec<OptionItem>,
    pub message: String,
    pub contact: String,
    pub consent: bool,
    pub created_ids: Vec<String>,
    pub errors: Vec<String>,
    pub sources: Vec<SourceView>,
    pub source_error: String,
}

#[derive(Template)]
#[template(path = "error.html")]
pub struct ErrorPage {
    pub base: Base,
    pub heading: String,
    pub message: String,
    pub hint: String,
}

pub fn badge_class(status: &str) -> &'static str {
    match status {
        "allowed" => "badge badge-ok",
        "conditional" => "badge badge-warn",
        "restricted" => "badge badge-bad",
        _ => "badge badge-muted",
    }
}

fn extension_class(status: &str) -> &'static str {
    match status {
        "open" => "badge badge-ok",
        "closing_soon" => "badge badge-warn",
        "urgent" => "badge badge-bad",
        "expired" => "badge badge-bad is-strong",
        _ => "badge badge-muted",
    }
}

fn report_class(status: &str) -> &'static str {
    match status {
        "open" => "badge badge-ok",
        "urgent" => "badge badge-warn",
        "overdue" => "badge badge-bad",
        _ => "badge badge-muted",
    }
}

fn camel_case(value: &str) -> String {
    let mut result = String::with_capacity(value.len());
    let mut uppercase_next = false;
    for ch in value.chars() {
        if ch == '_' {
            uppercase_next = true;
        } else if uppercase_next {
            result.extend(ch.to_uppercase());
            uppercase_next = false;
        } else {
            result.push(ch);
        }
    }
    result
}
