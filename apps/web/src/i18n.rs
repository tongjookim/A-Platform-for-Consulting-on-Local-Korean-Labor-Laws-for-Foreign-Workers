//! 로케일 메시지 카탈로그.
//!
//! 영어 메시지를 기본값으로 두고 로케일별 부분 번역을 재귀 병합한다.
//! 모든 메시지는 바이너리에 포함되므로 실행 시 파일 의존성이 없다.

use std::collections::HashMap;
use std::sync::Arc;

use serde_json::Value;

pub const LOCALES: [(&str, &str); 10] = [
    ("ko", "한국어"),
    ("en", "English"),
    ("zh", "中文"),
    ("vi", "Tiếng Việt"),
    ("th", "ไทย"),
    ("tl", "Tagalog"),
    ("id", "Bahasa Indonesia"),
    ("uz", "O‘zbekcha"),
    ("km", "ខ្មែរ"),
    ("ne", "नेपाली"),
];

pub const DEFAULT_LOCALE: &str = "ko";

const MESSAGE_FILES: [(&str, &str); 10] = [
    ("ko", include_str!("../messages/ko.json")),
    ("en", include_str!("../messages/en.json")),
    ("zh", include_str!("../messages/zh.json")),
    ("vi", include_str!("../messages/vi.json")),
    ("th", include_str!("../messages/th.json")),
    ("tl", include_str!("../messages/tl.json")),
    ("id", include_str!("../messages/id.json")),
    ("uz", include_str!("../messages/uz.json")),
    ("km", include_str!("../messages/km.json")),
    ("ne", include_str!("../messages/ne.json")),
];

pub struct I18n {
    en: Value,
    merged: HashMap<&'static str, Arc<Value>>,
}

impl I18n {
    pub fn load() -> Self {
        let mut raw: HashMap<&'static str, Value> = HashMap::new();
        for (code, text) in MESSAGE_FILES {
            let value: Value = serde_json::from_str(text)
                .unwrap_or_else(|err| panic!("메시지 파일 파싱 실패 ({code}): {err}"));
            raw.insert(code, value);
        }

        let en = raw
            .get("en")
            .cloned()
            .expect("영어 기본 메시지가 필요합니다");

        let mut merged: HashMap<&'static str, Arc<Value>> = HashMap::new();
        for (code, _) in LOCALES {
            let localized = raw
                .get(code)
                .cloned()
                .unwrap_or_else(|| Value::Object(Default::default()));
            merged.insert(code, Arc::new(merge_values(en.clone(), &localized)));
        }

        Self { en, merged }
    }

    pub fn language(&self, code: &str) -> Language {
        let code = resolve_locale(code);
        let messages = self
            .merged
            .get(code)
            .cloned()
            .unwrap_or_else(|| Arc::new(self.en.clone()));
        Language { code, messages }
    }
}

#[derive(Clone)]
pub struct Language {
    pub code: &'static str,
    messages: Arc<Value>,
}

impl Language {
    /// 점 표기 키로 메시지를 찾는다. 없으면 키 자체를 반환한다.
    pub fn t(&self, key: &str) -> String {
        let mut current = self.messages.as_ref();
        for part in key.split('.') {
            match current.get(part) {
                Some(next) => current = next,
                None => return key.to_string(),
            }
        }
        match current {
            Value::String(text) => text.clone(),
            Value::Null => key.to_string(),
            other => other.to_string(),
        }
    }

    /// `{name}` 형태의 자리표시자를 치환한다.
    pub fn tf(&self, key: &str, vars: &[(&str, &str)]) -> String {
        let mut text = self.t(key);
        for (name, value) in vars {
            text = text.replace(&format!("{{{name}}}"), value);
        }
        text
    }
}

fn merge_values(base: Value, override_value: &Value) -> Value {
    match (base, override_value) {
        (Value::Object(mut base_map), Value::Object(override_map)) => {
            for (key, value) in override_map {
                let merged = match base_map.remove(key) {
                    Some(existing) => merge_values(existing, value),
                    None => value.clone(),
                };
                base_map.insert(key.clone(), merged);
            }
            Value::Object(base_map)
        }
        (_, value) => value.clone(),
    }
}

pub fn resolve_locale(raw: &str) -> &'static str {
    let lowered = raw.to_ascii_lowercase();
    LOCALES
        .iter()
        .find(|(code, _)| *code == lowered)
        .map(|(code, _)| *code)
        .unwrap_or(DEFAULT_LOCALE)
}
