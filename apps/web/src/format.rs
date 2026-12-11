//! 날짜 계산/표시 유틸리티.

use chrono::{Datelike, Local, NaiveDate};

pub fn plus_months_iso(months: i32) -> String {
    add_months(Local::now().date_naive(), months)
        .format("%Y-%m-%d")
        .to_string()
}

pub fn parse_date(iso: &str) -> Option<NaiveDate> {
    NaiveDate::parse_from_str(iso, "%Y-%m-%d").ok()
}

pub fn add_months(date: NaiveDate, months: i32) -> NaiveDate {
    let total = date.year() * 12 + date.month0() as i32 + months;
    let year = total.div_euclid(12);
    let month = total.rem_euclid(12) as u32 + 1;
    let day = date.day().min(days_in_month(year, month));
    NaiveDate::from_ymd_opt(year, month, day).unwrap_or(date)
}

fn days_in_month(year: i32, month: u32) -> u32 {
    let (next_year, next_month) = if month == 12 {
        (year + 1, 1)
    } else {
        (year, month + 1)
    };
    NaiveDate::from_ymd_opt(next_year, next_month, 1)
        .and_then(|date| date.pred_opt())
        .map(|date| date.day())
        .unwrap_or(28)
}

/// 로케일별 사람이 읽기 쉬운 날짜 표기.
pub fn format_date(iso: &str, locale: &str) -> String {
    let Some(date) = parse_date(iso) else {
        return iso.to_string();
    };
    let (year, month, day) = (date.year(), date.month(), date.day());

    match locale {
        "ko" => format!("{year}년 {month}월 {day}일"),
        "zh" => format!("{year}年{month}月{day}日"),
        "vi" | "id" | "tl" => format!("{day}/{month}/{year}"),
        "th" => format!("{day}/{month}/{year}"),
        "uz" => format!("{day}.{month}.{year}"),
        "km" => format!("{day}/{month}/{year}"),
        "ne" => format!("{year}/{month}/{day}"),
        _ => date.format("%b %-d, %Y").to_string(),
    }
}
